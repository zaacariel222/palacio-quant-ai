"""Fase 06.1 — ficha individual dos 24 agentes, montada SOMENTE a partir dos arquivos de resultado.

Uso: python research/fase061/fichas_agentes.py <pasta research/results do site>
Saída: research/fase061/results/fichas_agentes.json (formato FichaAgente de contratos.py, com mais campos).
Sem nota arbitrária: poder preditivo = teste com Holm; contribuição = diferença de resultado líquido na ablação
(com p de Holm); o ranking ordena pela contribuição medida e diz se ela é estatisticamente distinguível de zero.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fase06"))
import validate as v  # noqa: E402

# especialidade e dados de cada agente (src/lib/agents/registry.ts)
REG = {
    "atlas": ("ATLAS", "Scanner de mercado", "candles, ATR, média de volume"), "news": ("ORACLE", "Notícias", "fonte de notícias"),
    "social": ("PULSE", "Sentimento", "redes sociais"), "whale": ("LEVIATHAN", "On-chain", "dados on-chain"),
    "macro": ("MACRO", "Macroeconomia", "dados econômicos"), "vision": ("VISION", "Padrões de candles", "candles"),
    "trend": ("TREND", "Tendência", "EMA 20/50/200"), "volume": ("VOLUME", "Volume", "OBV, VWAP"),
    "flow": ("FLOW", "Fluxo/livro de ofertas", "livro de ofertas público"), "levels": ("LEVELS", "Suportes e resistências", "máximas/mínimas, Fibonacci"),
    "quantum": ("EINSTEIN", "Estatística e regime", "ADX, volatilidade realizada"), "chronos": ("CHRONOS", "Backtesting", "motor de backtest"),
    "monte-carlo": ("MULTIVERSE", "Monte Carlo", "reamostragem de retornos"), "prediction": ("NEURAL", "Modelos preditivos", "modelos de ML"),
    "guardian": ("GUARDIAN", "Risco da carteira", "posições, patrimônio"), "capital": ("CAPITAL", "Dimensionamento", "limites de risco"),
    "shield": ("SHIELD", "Stop/take", "monitor de preços"), "sentinel": ("SENTINEL", "Integridade operacional", "conexão, candles"),
    "supervisor": ("SUPERVISOR", "Supervisão", "relatórios"), "challenger": ("CHALLENGER", "Contestação", "relatórios"),
    "director": ("STRATEGIST", "Consolidação", "relatórios validados, custos"), "ceo": ("MAGNUS", "Decisão", "parecer do diretor"),
    "executor": ("EXECUTOR", "Execução no simulador", "simulador interno"), "auditor": ("AUDITOR", "Auditoria", "trilha de auditoria"),
}
PENDING = {"news": "alta", "macro": "alta", "whale": "media", "social": "baixa", "prediction": "baixa"}
ERRORS = {
    "atlas": ["sinal fixo em 0 e dados não lidos por decide(): não influencia decisões (por construção)"],
    "flow": ["sem livro de ofertas histórico: no replay fica sempre sem dados; influência real não medida"],
    "capital": ["arredondava o valor permitido para cima e travava as compras (corrigido em 4743880)"],
    "chronos": ["efeito sugerido no desenvolvimento não se repetiu no período independente (p de Holm 0,93)"],
    "sentinel": ["HALT de 498 h na auditoria; não bloqueou nenhum encerramento de posição"],
}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    fe = Path(sys.argv[1])
    H = json.loads((fe / "holdout_fase06.json").read_text("utf-8"))
    lat = json.loads((fe / "latencia_agentes.json").read_text("utf-8"))
    reg = json.loads((fe / "agentes_por_regime_holdout.json").read_text("utf-8"))
    pred, tests = {}, []
    for sym, a in H["ativos"].items():
        for t in a["poder_preditivo_dos_agentes"]["testes"]:
            tests.append((sym, t))
    for (sym, t), p in zip(tests, v.holm([t["p_unilateral"] for _, t in tests])):
        pred.setdefault(t["agente"], {})[sym] = {"retorno_24h_seguindo_sinal_pct": t["retorno_24h_medio_seguindo_sinal_pct"], "p_holm": p}
    contrib = {}
    for sym, a in H["ativos"].items():
        full = a["variantes"]["completo"]["resultado_liquido"]
        cmp_ = {c["id"]: c for c in a["comparacoes_pareadas"]}
        for k, x in a["variantes"].items():
            if k.startswith("sem_") and k != "sem_objecao_pendentes":
                ag = k[4:]
                contrib.setdefault(ag, {})[sym] = {"liquido_com_menos_sem_usdt": full - x["resultado_liquido"],
                                                    "drawdown_com_menos_sem_pct": a["variantes"]["completo"]["drawdown_maximo_pct"] - x["drawdown_maximo_pct"],
                                                    "p_holm": cmp_.get(k, {}).get("p_holm"), "identica": cmp_.get(k, {}).get("identica", False)}
    redund = {sym: a["poder_preditivo_dos_agentes"]["correlacao_entre_sinais"] for sym, a in H["ativos"].items()}
    cards = []
    for aid, (name, spec, data) in REG.items():
        state = "indisponivel" if aid in PENDING else ("sem_dados" if aid == "flow" else "funcionando")
        c = contrib.get(aid)
        rr = {sym: reg["ativos"][sym].get(aid) for sym in reg["ativos"]} if aid in reg["ativos"]["BTCUSDT"] else None
        top_corr = sorted((p for s in redund.values() for p in s if aid in (p["a"], p["b"]) and p["correlacao"] is not None),
                          key=lambda p: -abs(p["correlacao"]))[:2]
        cards.append({
            "agente": name, "id": aid, "especialidade": spec, "estado": state, "dados_utilizados": [data],
            "criticidade_da_fonte": PENDING.get(aid),
            "analises_registradas_periodo_independente": (rr["BTCUSDT"]["todos"]["analises"] + rr["ETHUSDT"]["todos"]["analises"]) if rr else None,
            "historico_por_regime": rr,
            "calibracao_de_confianca": "não aplicável: os agentes emitem sinal −1/0/+1, sem probabilidade",
            "poder_preditivo_24h": pred.get(aid),
            "contribuicao_incremental_ablacao": c,
            "redundancia_maior_correlacao": top_corr,
            "latencia": lat.get(aid),
            "consumo_de_recursos": "CPU local; sem chamada paga" if aid not in PENDING else "nenhum (indisponível)",
            "erros_recorrentes": ERRORS.get(aid, []),
            "autoridade": "inalterada: nenhuma autoridade adicional por taxa de acerto",
            "fonte": {"arquivo": "site research/results/holdout_fase06.json, latencia_agentes.json, agentes_por_regime_holdout.json"},
        })
    ranking = []
    for aid, c in contrib.items():
        vals = [x["liquido_com_menos_sem_usdt"] for x in c.values()]
        ps = [x["p_holm"] for x in c.values() if x["p_holm"] is not None]
        ranking.append({"agente": REG.get(aid, (aid,))[0], "contribuicao_media_usdt": sum(vals) / len(vals),
                        "significativa": bool(ps) and min(ps) < 0.05, "identica_ao_sistema": all(x["identica"] for x in c.values())})
    ranking.sort(key=lambda r: -r["contribuicao_media_usdt"])
    out = {"periodo": "2018-07 → 2021-12 (independente)", "fichas": cards, "ranking_contribuicao": ranking}
    (HERE / "results" / "fichas_agentes.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for r in ranking:
        print(r)


if __name__ == "__main__":
    main()
