"""Fase 12.2 — auditoria individual dos 24 agentes a partir dos SINAIS EXPORTADOS da VPS (sinais.jsonl, esquema 1.1).

Cada agente é avaliado pela SUA responsabilidade (não viram todos votantes):
  - influência (leave-one-out): refaz a decisão do conselho por regras (cópia fiel de Pipeline.decide no modo
    rules_fallback + travas) sem o relatório do agente, mantendo as dependências: o que o agente alimenta
    (sinal do TREND, objeções, bloqueio do SENTINEL) some junto com ele; EXECUTOR e AUDITOR dependem da decisão
    e não a alimentam, então a influência deles na decisão é zero por construção (eles são avaliados por
    execução e auditoria, não por voto).
  - qualidade (só com amostra): acerto de direção em 24 h dos sinais BUY/SELL resolvidos; mínimo 30 resolvidos.
  - evita prejuízo: objeções levantadas em reuniões cujo retorno de 24 h foi negativo (e o custo de oportunidade
    quando foi positivo); só conta onde a objeção podia mudar algo (TREND BUY sem posição).
  - repete informação: sinal e justificativa constantes, ou sinal idêntico ao de outro agente em ≥ 95% das reuniões.
  - custo: custo de IA atribuível (modo ia) — agentes de regras custam zero.
  - memória sem uso: grava memória a cada reunião (Pipeline.record) mas nenhuma decisão a lê (só os conselheiros
    de IA leem a própria memória pelo gateway).
  - fonte indisponível: ≥ 50% das reuniões sem contribuição válida.
Agentes desconectados ou sem amostra recebem "sem amostra suficiente" — nunca um desempenho atribuído.
Uso: python -m research.fase12.auditoria_agentes --sinais sinais.jsonl --saida pasta
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fase11"))
from carteiras import decisao_por_regras  # noqa: E402

AMOSTRA_MINIMA = 30
CONSELHO_IA = {"SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS"}
POS_DECISAO = {"EXECUTOR", "AUDITOR"}                     # consomem a decisão; não a alimentam


def reunioes(linhas: list[dict]) -> dict[str, list[dict]]:
    por = defaultdict(list)
    for l in linhas:
        por[l["meeting_id"]].append(l)
    return dict(sorted(por.items(), key=lambda kv: kv[1][0]["ts_utc"]))


def _relatorios(ls: list[dict], sem: str | None = None) -> dict:
    return {l["agente"]: {"status": l["status"], "signal": l["sinal"], "objections": l["vetos_do_agente"],
                          "summary": l["justificativa"]} for l in ls if l["agente"] != sem}


def _com_posicao(ls) -> bool:
    return ls[0]["decisao_conselho"] in ("HOLD", "CLOSE")


def auditar(linhas: list[dict]) -> dict:
    rs = reunioes(linhas)
    agentes = sorted({l["agente"] for l in linhas} | CONSELHO_IA | POS_DECISAO)
    fiel = sum(decisao_por_regras(_relatorios(ls), _com_posicao(ls))[0] == ls[0]["decisao_conselho"] for ls in rs.values())
    out = {}
    sinais_por_reuniao = {mid: {l["agente"]: l["sinal"] for l in ls} for mid, ls in rs.items()}
    for a in agentes:
        mine = [l for l in linhas if l["agente"] == a]
        ok = [l for l in mine if l["status"] == "ok"]
        muda = potencial = 0
        for mid, ls in rs.items():
            base = decisao_por_regras(_relatorios(ls), _com_posicao(ls))[0]
            muda += decisao_por_regras(_relatorios(ls, sem=a), _com_posicao(ls))[0] != base
            # Contrafactual: se o TREND tivesse dito BUY sem posição, a ausência deste agente mudaria a decisão?
            if a != "TREND":
                hip = _relatorios(ls)
                if "TREND" in hip:
                    hip["TREND"] = {**hip["TREND"], "status": "ok", "signal": "BUY"}
                    sem = {k: v for k, v in hip.items() if k != a}
                    potencial += decisao_por_regras(hip, False)[0] != decisao_por_regras(sem, False)[0]
        dirigidos = [l for l in ok if l["sinal"] in ("BUY", "SELL") and l["acerto_direcao_24h"] is not None]
        acertos = sum(bool(l["acerto_direcao_24h"]) for l in dirigidos)
        evitou = perdeu = 0.0
        for l in ok:
            if not l["vetos_do_agente"] or l["retorno_24h_pct"] is None:
                continue
            trend = sinais_por_reuniao[l["meeting_id"]].get("TREND")
            if trend == "BUY" and l["decisao_conselho"] == "WAIT":
                if l["retorno_24h_pct"] < 0:
                    evitou += -l["retorno_24h_pct"]
                else:
                    perdeu += l["retorno_24h_pct"]
        resumos, sinais = Counter(l["justificativa"] for l in ok), Counter(l["sinal"] for l in ok)
        igual_a = None
        for b in agentes:
            if b == a:
                continue
            pares = [(s.get(a), s.get(b)) for s in sinais_por_reuniao.values() if s.get(a) and s.get(b)]
            if (len(pares) >= 10 and sum(x == y for x, y in pares) / len(pares) >= 0.95
                    and {x for x, _ in pares} & {"BUY", "SELL"}):
                igual_a = b
                break
        custo = sum(float(l["custo_ia_reuniao_usd"] or 0) for l in mine) if a in CONSELHO_IA else 0.0
        indisponivel = len(mine) > 0 and (len(mine) - len(ok)) * 2 >= len(mine)
        out[a] = {
            "reunioes": len(mine), "validas": len(ok),
            "influencia_loo": {"decisoes_alteradas": muda, "reunioes": len(rs), "taxa": round(muda / len(rs), 4) if rs else None,
                               "potencial_se_trend_buy": potencial,
                               "nota": "consome a decisão; avaliado por execução/auditoria" if a in POS_DECISAO else None},
            "qualidade": ({"sinais_resolvidos": len(dirigidos), "acerto_24h": round(acertos / len(dirigidos), 4)}
                          if len(dirigidos) >= AMOSTRA_MINIMA else
                          {"situacao": f"sem amostra suficiente ({len(dirigidos)} de {AMOSTRA_MINIMA} sinais resolvidos)"}),
            "evita_prejuizo": {"queda_evitada_pct": round(evitou, 4), "alta_perdida_pct": round(perdeu, 4)},
            "repete_informacao": {"resumos_distintos": len(resumos), "sinais": dict(sinais), "sinal_igual_a": igual_a,
                                  "constante": len(ok) >= 10 and len(resumos) <= 2},
            "custo_ia_usd": round(custo, 6),
            "memoria_sem_uso": a not in CONSELHO_IA and len(ok) > 0,
            "fonte_indisponivel": indisponivel or (a in CONSELHO_IA and not ok),
            "motivo_indisponivel": next((l["justificativa"] for l in mine if l["status"] != "ok"), None),
        }
    return {"reunioes": len(rs), "linhas": len(linhas), "regra_reproduz_decisao_gravada": f"{fiel}/{len(rs)}",
            "amostra_minima": AMOSTRA_MINIMA, "agentes": out}


def markdown(r: dict) -> str:
    L = [f"# Auditoria individual dos agentes — {r['reunioes']} reuniões, {r['linhas']} relatórios", "",
         f"A regra reproduz a decisão gravada em {r['regra_reproduz_decisao_gravada']} reuniões (requisito do leave-one-out).", "",
         "| Agente | Válidas | Influência LOO | LOO se TREND dissesse BUY | Qualidade | Queda evitada / alta perdida (soma %) | Resumos distintos | Igual a | Custo IA | Memória sem uso | Fonte indisponível |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for a, v in r["agentes"].items():
        q = v["qualidade"]
        L.append(f"| {a} | {v['validas']}/{v['reunioes']} | {v['influencia_loo']['decisoes_alteradas']}/{v['influencia_loo']['reunioes']} | "
                 f"{v['influencia_loo']['potencial_se_trend_buy']}/{v['influencia_loo']['reunioes']} | {q.get('acerto_24h', q.get('situacao'))} | {v['evita_prejuizo']['queda_evitada_pct']} / {v['evita_prejuizo']['alta_perdida_pct']} | "
                 f"{v['repete_informacao']['resumos_distintos']} | {v['repete_informacao']['sinal_igual_a'] or '—'} | {v['custo_ia_usd']} | "
                 f"{'sim' if v['memoria_sem_uso'] else 'não'} | {'sim' if v['fonte_indisponivel'] else 'não'} |")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sinais", type=Path, required=True)
    ap.add_argument("--saida", type=Path, required=True)
    a = ap.parse_args(argv)
    linhas = [json.loads(x) for x in a.sinais.read_text("utf-8").splitlines() if x.strip()]
    r = auditar(linhas)
    a.saida.mkdir(parents=True, exist_ok=True)
    (a.saida / "auditoria_agentes.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    (a.saida / "auditoria_agentes.md").write_text(markdown(r), encoding="utf-8")
    print(markdown(r))


if __name__ == "__main__":
    main()
