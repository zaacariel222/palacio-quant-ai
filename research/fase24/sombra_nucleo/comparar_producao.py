"""Fase 24-K: compara a sombra (núcleo e 24 agentes corrigidos, só com regras) com a produção, hora a hora.

Entradas, ambas somente leitura:
- registro.jsonl da sombra;
- reunioes.csv: reuniões da produção exportadas da trilha de auditoria (infra/reunioes.sql);
- fills.csv: execuções simuladas da produção.

Cada divergência recebe uma causa:
- implementacao: o núcleo e os 24 agentes corrigidos decidiram diferente. São as mesmas regras, então é DEFEITO;
- falha_sombra / falha_producao: um dos lados falhou ou não registrou a hora;
- carteira_diferente: a produção e a sombra já estavam em posições diferentes; é consequência de uma divergência
  anterior, não uma causa nova;
- ia: a produção decidiu com a IA (chamada ou veto) e a regra pura decidiria outra coisa;
- falha_ia_producao: a produção ficou em WAIT por falha técnica da IA;
- regras_24j: a produção nem chamou a IA, e a regra corrigida (portão, objeções consultivas) agiria diferente.

Uso: python comparar_producao.py REGISTRO.jsonl REUNIOES.csv FILLS.csv SAIDA.json
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

csv.field_size_limit(10**8)
H = 3_600_000
INICIO = "2026-12-18T00:00"        # janela oficial de 30 dias: velas de 18/12/2026 00:00 UTC a 17/01/2027


def _hora(iso: str) -> int:
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return int(d.replace(minute=0, second=0, microsecond=0).timestamp() * 1000) - H   # vela analisada


def ler_producao(arq: Path) -> dict:
    out = {}
    for r in csv.DictReader(arq.open(encoding="utf-8")):
        m = json.loads(r["payload"])
        t = _hora(m["at"])
        relatorios = m.get("reports") or []
        out[(t, m["symbol"])] = {
            "acao": m["decision"]["action"], "custo_ia": float(m.get("ai_cost_usd") or 0),
            "tipo_wait": m.get("tipo_wait"), "posicionado": bool(m.get("has_position")),
            "ms": m.get("duration_ms"), "risco_aprovou": m.get("risk_approved"),
            "ia_usada": any(x.get("mode") == "ia" and x.get("status", "ok") == "ok" for x in relatorios
                            if x.get("agent") in ("MAGNUS", "CHALLENGER", "STRATEGIST", "SUPERVISOR")),
            "ordem": bool(m.get("fill"))}
    return out


def classificar(sombra: dict, prod: dict | None) -> str | None:
    a, b = sombra["pipeline24j"], sombra["nucleo"]
    if a.get("acao") is None or b.get("acao") is None:
        return "falha_sombra"
    if a["acao"] != b["acao"]:
        return "implementacao"
    if prod is None:
        return "falha_producao"
    if prod["acao"] == a["acao"]:
        return None
    if prod["posicionado"] != sombra["posicionado"]:
        return "carteira_diferente"
    if prod["tipo_wait"] == "falha_tecnica":
        return "falha_ia_producao"
    if prod["custo_ia"] > 0 or prod["ia_usada"]:
        return "ia"
    return "regras_24j"


def comparar(registro: Path, reunioes: Path, fills: Path) -> dict:
    linhas = [json.loads(x) for x in registro.read_text(encoding="utf-8").splitlines() if x.strip()]
    pre = [x for x in linhas if x["tipo"] == "ciclo" and x["vela"] < INICIO]          # ciclos de instalação
    ciclos = [x for x in linhas if x["tipo"] == "ciclo" and x["vela"] >= INICIO]
    falhas = [x for x in linhas if x["tipo"] == "falha"]
    prod = ler_producao(reunioes)
    divergencias, causas = [], Counter()
    ms = defaultdict(list)
    for c in ciclos:
        for s in c["lados"]["nucleo"]["ativos"]:
            sombra = {k: c["lados"][k]["ativos"][s] for k in ("pipeline24j", "nucleo")}
            sombra["posicionado"] = s in c["lados"]["pipeline24j"]["posicoes"]
            p = prod.get((c["t"], s))
            for k in ("pipeline24j", "nucleo"):
                ms[k].append(sombra[k].get("ms") or 0)
            if p and p.get("ms") is not None:
                ms["producao"].append(p["ms"])
            causa = classificar(sombra, p)
            if causa:
                causas[causa] += 1
                divergencias.append({"vela": c["vela"], "ativo": s, "causa": causa,
                                     "producao": p and p["acao"], "pipeline24j": sombra["pipeline24j"].get("acao"),
                                     "nucleo": sombra["nucleo"].get("acao")})
    ult = ciclos[-1] if ciclos else None
    fills_p = list(csv.DictReader(fills.open(encoding="utf-8"))) if fills.exists() else []
    return {
        "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "janela_inicio": INICIO, "ciclos_de_instalacao_ignorados": len(pre), "ciclos_sombra": len(ciclos), "falhas_sombra": len(falhas),
        "motivos_falhas": dict(Counter(f["motivo"] for f in falhas)),
        "primeira_vela": ciclos[0]["vela"] if ciclos else None, "ultima_vela": ult and ult["vela"],
        "horas_perdidas_pela_sombra": sum(c.get("lacunas", 0) for c in ciclos),
        "horas_sem_reuniao_na_producao": sum(1 for c in ciclos for s in c["lados"]["nucleo"]["ativos"] if (c["t"], s) not in prod),
        "decisoes_comparadas": sum(len(c["lados"]["nucleo"]["ativos"]) for c in ciclos),
        "divergencias_por_causa": dict(causas),
        "defeitos_de_implementacao": causas.get("implementacao", 0),
        "exemplos": divergencias[-40:],
        "exposicao_pct_atual": ult and {k: ult["lados"][k]["exposicao_pct"] for k in ult["lados"]},
        "exposicao_pct_maxima": {k: max((c["lados"][k]["exposicao_pct"] or 0) for c in ciclos) for k in ("pipeline24j", "nucleo")} if ciclos else None,
        "patrimonio": ult and {k: ult["lados"][k]["patrimonio"] for k in ult["lados"]},
        "ordens": ult and {**{k: ult["lados"][k]["ordens_acumuladas"] for k in ult["lados"]}, "producao": len(fills_p)},
        "custos_usdt": ult and {**{k: round(ult["lados"][k]["taxas_acumuladas"] + ult["lados"][k]["deslize_acumulado"], 2)
                                   for k in ult["lados"]},
                                "producao": round(sum(float(f["fee"]) + float(f.get("slippage") or 0) for f in fills_p), 2)},
        "custo_ia_usd": {"producao": round(sum(p["custo_ia"] for p in prod.values()), 4), "pipeline24j": 0.0, "nucleo": 0.0},
        "latencia_ms_mediana": {k: (statistics.median(v) if v else None) for k, v in ms.items()},
        "latencia_ms_p95": {k: (sorted(v)[int(len(v) * 0.95) - 1] if len(v) >= 20 else None) for k, v in ms.items()},
        "parado": ult and {k: ult["lados"][k]["parado"] for k in ult["lados"]},
        "reconciliacao": ult and {k: ult["lados"][k]["reconciliacao"] for k in ult["lados"]},
        "trilhas_integras": ult and {k: ult["lados"][k]["trilha_integra"] for k in ult["lados"]},
        "aviso": "A sombra roda sem IA. Divergências 'ia' vêm só da produção. Nada aqui promove estratégia.",
    }


if __name__ == "__main__":
    r = comparar(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
    Path(sys.argv[4]).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in r.items() if k != "exemplos"}, ensure_ascii=False))
    sys.exit(1 if r["defeitos_de_implementacao"] else 0)
