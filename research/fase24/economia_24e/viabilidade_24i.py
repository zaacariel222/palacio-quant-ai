"""Fase 24-I — viabilidade econômica do Projeto S: ponto de equilíbrio em três cenários. Sem promessa de rentabilidade.

    python viabilidade_24i.py SAIDA.json

Os cenários NÃO são previsões: são hipóteses declaradas, ancoradas em medições já publicadas (V2, V3, V4, 24-E, 24-I).
"""
from __future__ import annotations

import json
import sys

from custos import PREMISSAS, custo_fixo_brl_mes

CAMBIOS = (5.0, 6.0)                       # R$/US$ — cenários, não cotação
IA_USD_MES = {"atual_medido": 2.8,         # 24-I: US$ 0,137 em 35 h (US$ 0,112 do conselho em 3 oportunidades) → ~US$ 2,8/mês
              "teto_oficial": 5.0,         # limite mensal autorizado
              "deterministico": 0.0}       # proposta: conselho e notícias substituídos por cálculo
GIRO_ANUAL = 15.0                          # V4 B com camada de risco: ~15× o capital por ano
CUSTO_POR_LADO = 0.0015 + 0.0005           # taxa conservadora do V4 + deslizamento
CENARIOS = {
    # retorno anual da estratégia JÁ líquido de taxas e deslizamento, antes dos custos fixos
    "pessimista": {"retorno_anual": -0.10, "base": "perdas medidas: V2 −84% a −99% em 2023–26; B do V4 −0,6% e −4,8% em 2025–26; "
                                                    "−10%/ano é uma perda moderada dentro desse intervalo"},
    "neutro": {"retorno_anual": -GIRO_ANUAL * CUSTO_POR_LADO, "base": "sem vantagem (retorno bruto 0): perde só o custo de giro "
                                                                       "(15× por ano × 0,20% por lado)"},
    "otimista": {"retorno_anual": 1.745 ** (1 / 6) - 1, "base": "B do V4 fora da amostra 2021–26 (+74,5% em 6 anos), já líquido de "
                                                                "custos; reprovada e otimista por ter sido desenhada com dados examinados"},
}
CAPITAIS = (5_000, 10_000, 50_000, 100_000)


def custo_fixo_anual(ia_usd_mes: float, cambio: float) -> float:
    return 12 * (custo_fixo_brl_mes(PREMISSAS) + ia_usd_mes * cambio)


def resultado_anual(capital: float, retorno: float, fixo_anual: float) -> float:
    return capital * retorno - fixo_anual


def capital_de_equilibrio(retorno: float, fixo_anual: float):
    """Capital mínimo para o resultado cobrir os custos fixos; None se nenhum capital empata (retorno ≤ 0)."""
    return fixo_anual / retorno if retorno > 0 else None


def main(saida):
    out = {"aviso": "cenários hipotéticos; nenhum é previsão ou promessa de rentabilidade",
           "premissas": {**PREMISSAS, "cambios_brl_usd": CAMBIOS, "ia_usd_mes": IA_USD_MES, "giro_anual": GIRO_ANUAL,
                         "custo_por_lado": CUSTO_POR_LADO, "custo_fixo_brl_mes_sem_ia": round(custo_fixo_brl_mes(PREMISSAS), 2)},
           "cenarios": {}}
    for nome, c in CENARIOS.items():
        r = c["retorno_anual"]; linhas = {}
        for ia_nome, ia in IA_USD_MES.items():
            for cb in CAMBIOS:
                fixo = custo_fixo_anual(ia, cb)
                eq = capital_de_equilibrio(r, fixo)
                linhas[f"ia_{ia_nome}_cambio_{cb:.0f}"] = {
                    "custo_fixo_anual_brl": round(fixo, 2),
                    "capital_de_equilibrio_brl": round(eq, 0) if eq else None,
                    "capital_para_lucrar_r$1000_mes_brl": round((fixo + 12_000) / r, 0) if r > 0 else None,
                    "resultado_anual_brl_por_capital": {str(k): round(resultado_anual(k, r, fixo), 2) for k in CAPITAIS}}
        out["cenarios"][nome] = {"retorno_anual_liquido_de_negociacao_pct": round(r * 100, 2), "base": c["base"], "linhas": linhas}
    with open(saida, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    for nome, c in out["cenarios"].items():
        l = c["linhas"]["ia_atual_medido_cambio_5"]; d = c["linhas"]["ia_deterministico_cambio_5"]
        print(nome, c["retorno_anual_liquido_de_negociacao_pct"], l["custo_fixo_anual_brl"], l["capital_de_equilibrio_brl"],
              d["capital_de_equilibrio_brl"], l["capital_para_lucrar_r$1000_mes_brl"], l["resultado_anual_brl_por_capital"])


if __name__ == "__main__":
    main(sys.argv[1])
