"""Fase 09 — métricas individuais dos 24 agentes sobre as reuniões REAIS gravadas (prospectivo, sem reaproveitar histórico).

Para cada agente: disponibilidade (status), sinais emitidos, acerto direcional em 1 h e 4 h (BUY acerta se o preço sobe,
SELL acerta se cai; WAIT não é avaliado), acerto por regime de mercado e contribuição para a decisão.
Redundância: concordância entre pares de agentes que emitem sinal direcional (mesmo sinal na mesma reunião).
Amostra pequena: cada número vem com o n; menos de 30 avaliações = "indicativo".
Uso: python -m research.fase09.metricas_agentes reunioes.jsonl candles.csv SAIDA.json
     (reunioes.jsonl: payload da tabela audit, evento 'meeting'; candles.csv: symbol,open_time,close de 1 h)
"""
from __future__ import annotations

import csv
import itertools
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

H = 3_600_000
MINIMO = 30


def carregar(reunioes: str, candles: str):
    ms = [json.loads(x) for x in Path(reunioes).read_text("utf-8").splitlines() if x.strip().startswith("{")]
    precos = defaultdict(dict)
    with open(candles, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            precos[r["symbol"]][int(r["open_time"])] = float(r["close"])
    return ms, precos


def regime(precos: dict[int, float], t: int) -> str | None:
    """Alta se o fechamento está acima da média dos 100 candles anteriores; senão baixa."""
    janela = [precos.get(t - i * H) for i in range(1, 101)]
    if None in janela or t not in precos:
        return None
    return "alta" if precos[t] > sum(janela) / 100 else "baixa"


def avaliar(ms: list[dict], precos) -> dict:
    agentes = defaultdict(lambda: {"status": Counter(), "sinais": Counter(), "aval": defaultdict(lambda: [0, 0]),
                                   "regime": defaultdict(lambda: [0, 0])})
    direcional = defaultdict(dict)  # reunião -> agente -> +1/-1
    decisoes = Counter()
    tipos_wait = Counter()
    for m in ms:
        t = m["decision"]["created_at"] if "created_at" in m["decision"] else m["at"]
        t_ms = int(datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp() * 1000)
        base = (t_ms // H - 1) * H          # último candle fechado antes da reunião
        p = precos.get(m["symbol"], {})
        decisoes[m["decision"]["action"]] += 1
        tipos_wait[m.get("tipo_wait") or ("(anterior à Fase 09)" if m["decision"]["action"] == "WAIT" else "—")] += 1
        reg = regime(p, base)
        for r in m["reports"]:
            a = agentes[r["agent"]]
            a["status"][r["status"]] += 1
            if r["status"] != "ok":
                continue
            s = r.get("signal") or "WAIT"
            a["sinais"][s] += 1
            if s not in ("BUY", "SELL"):
                continue
            direcional[m["id"]][r["agent"]] = 1 if s == "BUY" else -1
            for h in (1, 4):
                fut = p.get(base + h * H)
                if fut is None or base not in p:
                    continue
                ok = (fut > p[base]) == (s == "BUY")
                a["aval"][f"{h}h"][0] += ok
                a["aval"][f"{h}h"][1] += 1
                if h == 1 and reg:
                    a["regime"][reg][0] += ok
                    a["regime"][reg][1] += 1
    fmt = lambda c, n: {"acerto_pct": round(100 * c / n, 1) if n else None, "n": n,
                        "confianca": "indicativo" if n < MINIMO else "amostra mínima atingida"}
    out = {}
    for nome, a in sorted(agentes.items()):
        total = sum(a["status"].values())
        out[nome] = {"reunioes": total, "disponibilidade_pct": round(100 * a["status"]["ok"] / total, 1),
                     "status": dict(a["status"]), "sinais": dict(a["sinais"]),
                     "acerto_direcional": {h: fmt(*a["aval"][h]) for h in ("1h", "4h")},
                     "acerto_por_regime_1h": {g: fmt(*a["regime"][g]) for g in ("alta", "baixa")}}
    pares = []
    nomes = sorted({a for d in direcional.values() for a in d})
    for x, y in itertools.combinations(nomes, 2):
        comuns = [d for d in direcional.values() if x in d and y in d]
        if len(comuns) >= 5:
            iguais = sum(d[x] == d[y] for d in comuns)
            pares.append({"par": f"{x} × {y}", "reunioes_em_comum": len(comuns),
                          "concordancia_pct": round(100 * iguais / len(comuns), 1)})
    pares.sort(key=lambda p: -p["concordancia_pct"])
    return {"reunioes": len(ms), "decisoes": dict(decisoes), "tipos_de_wait": dict(tipos_wait),
            "agentes": out, "redundancia": {"pares_concordancia_maior_90pct": [p for p in pares if p["concordancia_pct"] >= 90],
                                            "todos_os_pares": pares},
            "regras": "acerto direcional: BUY acerta se o fechamento 1 h/4 h depois é maior; SELL se é menor. "
                      "WAIT não é avaliado. Menos de 30 avaliações: indicativo."}


if __name__ == "__main__":
    ms, precos = carregar(sys.argv[1], sys.argv[2])
    r = avaliar(ms, precos)
    Path(sys.argv[3]).write_text(json.dumps(r, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps({k: r[k] for k in ("reunioes", "decisoes", "tipos_de_wait")}, ensure_ascii=False))
    for n, a in r["agentes"].items():
        print(f"{n:11s} disp {a['disponibilidade_pct']:5.1f}%  sinais {a['sinais']}  1h {a['acerto_direcional']['1h']}")
    print("redundantes (>=90%):", r["redundancia"]["pares_concordancia_maior_90pct"][:8])
