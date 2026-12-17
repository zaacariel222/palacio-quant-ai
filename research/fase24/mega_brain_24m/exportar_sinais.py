"""Fase 24-M: exportação LOCAL, sanitizada e somente leitura dos sinais históricos dos agentes.

    python exportar_sinais.py REUNIOES_RICAS.json EQUITY.json PREDICOES.json PASTA_SAIDA_LOCAL [COBERTURA.json]

Entradas = consultas SELECT já feitas no banco da produção (nada é escrito lá).
Saídas:
  PASTA_SAIDA_LOCAL/sinais_registrados.csv   uma linha por (reunião, agente); NÃO vai para o GitHub
  COBERTURA.json                             só contagens agregadas (pode ir para o repositório)
Sanitização: sem texto livre dos resumos, sem chaves, sem identificadores de conta; a reunião é identificada por um
hash curto de (ciclo, ativo). Origem de cada dado: REGISTRADO (lido da produção), RECONSTRUIDO (replay offline com
candles públicos, ver registrar_agentes.py) ou SINTETICO (nunca usado como evidência).
Campos pedidos que a produção NÃO guarda por agente: confiança (o esquema AgentReport não tem esse campo) e custo por
agente por reunião (só o custo total da reunião e o histórico agregado de ai_calls).
"""
import csv
import hashlib
import json
import sys
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path


def lj(p):
    return json.loads(Path(p).read_bytes().decode("utf-8"))


def main(reunioes_p, equity_p, pred_p, saida: Path, cobertura_p: Path | None):
    reunioes, equity, pred = lj(reunioes_p), lj(equity_p), lj(pred_p)
    saida.mkdir(parents=True, exist_ok=True)
    eq_t = [e["at"] for e in equity]
    eq_v = [e["equity"] for e in equity]
    # resultado posterior observado: só o que a produção resolveu (predictions: apenas o agente TREND)
    posterior = {}
    for p in pred["predictions"]:
        if p["correct"] is not None:
            posterior[(p["agent"], p["symbol"], p["created_ms"] // 3_600_000)] = (p["correct"], p["return_pct"])
    linhas, por_agente = [], defaultdict(Counter)
    for m in reunioes:
        rid = hashlib.sha256(f'{m["cycle"]}|{m["symbol"]}'.encode()).hexdigest()[:12]
        i = bisect_right(eq_t, m["at"]) - 1
        eq = eq_v[i] if i >= 0 and (m["at"] >= eq_t[i]) else None
        hora = int(__import__("datetime").datetime.fromisoformat(m["at"]).timestamp() * 1000) // 3_600_000
        vers = (m.get("versoes") or {}).get("agentes", {})
        for r in m["reports"] or []:
            a = r["agent"]
            post = posterior.get((a, m["symbol"], hora))
            linhas.append({
                "reuniao": rid, "ts_utc": m["at"], "ativo": m["symbol"], "agente": a, "versao_agente": vers.get(a, ""),
                "versao_codigo": (m.get("versoes") or {}).get("codigo", ""), "modo": r["mode"], "status": r["status"],
                "sinal": r["signal"], "confianca": "NAO_REGISTRADA", "n_objecoes": r["n_objecoes"],
                "n_incertezas": r["n_incertezas"], "n_evidencias": r["n_evidencias"],
                "decisao_consolidada": m["acao"], "tipo_wait": m["tipo_wait"], "tem_posicao": m["has_position"],
                "patrimonio_usdt": eq if eq is not None else "", "risco_aprovado": m["risk_approved"],
                "risco_motivos": len(m["risk_reasons"] or []), "custo_ia_reuniao_usd": m["ai_cost_usd"],
                "duracao_reuniao_ms": m["duration_ms"],
                "resultado_posterior_acertou": "" if post is None else post[0],
                "resultado_posterior_retorno_pct": "" if post is None else round(post[1], 4),
                "origem": "REGISTRADO"})
            c = por_agente[a]
            c["linhas"] += 1
            c["status_ok"] += r["status"] == "ok"
            c["status_erro"] += r["status"] == "erro"
            c["modo_ia"] += r["mode"] == "ia"
            c["sinal_direcional"] += r["signal"] in ("BUY", "SELL")
            c["com_resultado_posterior"] += post is not None
            c["com_versao"] += bool(vers.get(a))
    with (saida / "sinais_registrados.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    cob = {
        "gerado_de": "SELECT somente leitura no banco da produção (audit.meeting, audit.equity, predictions, fills)",
        "reunioes": len(reunioes), "periodo_utc": [reunioes[0]["at"], reunioes[-1]["at"]],
        "linhas_agente_reuniao": len(linhas), "ordens_executadas_no_periodo": pred["fills"],
        "campos": {
            "agente, reuniao, timestamp, ativo, sinal, status, modo": "REGISTRADO",
            "versao_agente (hash) e versao_codigo": "REGISTRADO",
            "decisao_consolidada, tipo_wait": "REGISTRADO",
            "estado_da_carteira (patrimonio por ciclo, tem_posicao)": "REGISTRADO",
            "intervencao_do_risco (aprovado, motivos)": "REGISTRADO (risco só atua quando há proposta; em 100% das reuniões a decisão foi WAIT)",
            "custo_computacional": "REGISTRADO por reunião (ai_cost_usd) e por agente só em agregado (ai_calls)",
            "resultado_posterior": "REGISTRADO apenas para TREND (tabela predictions); demais agentes não têm alvo verificável gravado",
            "confianca": "NÃO REGISTRADA (AgentReport não possui campo de confiança)",
        },
        "por_agente": {a: dict(c) for a, c in sorted(por_agente.items())},
        "decisoes": dict(Counter(m["acao"] for m in reunioes)),
        "reconstruido_offline": "REGISTRO_AGENTES.json: 5.232 instantes (BTC/ETH, a cada 6 h) com candles públicos; "
                                "agentes de cálculo apenas; origem RECONSTRUIDO",
        "sintetico": "nenhum dado sintético entra nas conclusões; cenários sintéticos servem só a testes de robustez",
    }
    if cobertura_p:
        cobertura_p.write_text(json.dumps(cob, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: cob[k] for k in ("reunioes", "periodo_utc", "linhas_agente_reuniao", "decisoes")}, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4]), Path(sys.argv[5]) if len(sys.argv) > 5 else None)
