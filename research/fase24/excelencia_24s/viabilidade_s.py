"""24-S Missão 7: custos fixos e variáveis e ponto de equilíbrio por escala de capital. NÃO presume rentabilidade: calcula quanto o retorno BRUTO precisaria ser
para cobrir os custos. Premissas explícitas (nenhuma é previsão): VPS R$ 108,99/mês (24-P); câmbio implícito R$ 5,72/US$ (de 24-P: R$ 121 ≈ 108,99 + US$ 2,1; NÃO verificado hoje);
IA paga ≤ US$ 5/mês (política); taxa+derrapagem 0,15% por lado (24-M); ≈ 20 operações/30 dias (24-M); posição ≤ 10% e exposição total ≤ 30% (risk_limits.yaml)."""
import json
import sys
from pathlib import Path

VPS_BRL = 108.99
CAMBIO = 5.72
IA_TETO_USD = 5.0
CUSTO_LADO = 0.0015
OPS_MES = 20
POS_MAX = 0.10
EXPOSICAO_MAX = 0.30
CAPITAIS = (500, 2_000, 10_000, 50_000, 100_000, 500_000)


def linha(K, ia_usd, vps=VPS_BRL):
    fixo = vps
    ia = ia_usd * CAMBIO
    trade = OPS_MES * POS_MAX * K * CUSTO_LADO              # custo de negociação por mês (cada operação = 1 lado)
    total = fixo + ia + trade
    eq = total / K
    return {"capital_brl": K, "custo_fixo_vps_brl": round(fixo, 2), "custo_ia_brl": round(ia, 2), "custo_negociacao_brl_20ops": round(trade, 2), "custo_total_mensal_brl": round(total, 2),
            "retorno_bruto_minimo_mes_pct_do_patrimonio": round(eq * 100, 2), "retorno_bruto_minimo_mes_pct_do_capital_exposto_max": round(eq / EXPOSICAO_MAX * 100, 2),
            "retorno_bruto_minimo_ano_composto_pct": round(((1 + eq) ** 12 - 1) * 100, 1) if eq < 5 else None}


def main(saida=None):
    res = {"premissas": {"vps_brl_mes": VPS_BRL, "cambio_implicito": CAMBIO, "ia_teto_usd_mes": IA_TETO_USD, "custo_por_lado": CUSTO_LADO, "ops_mes": OPS_MES, "posicao_max": POS_MAX, "exposicao_max": EXPOSICAO_MAX,
                         "nota": "premissas herdadas de 24-M/24-P; câmbio e preço futuro da VPS NÃO VERIFICADOS; nenhuma é projeção de rentabilidade"},
           "com_ia_paga_no_teto": [linha(K, IA_TETO_USD) for K in CAPITAIS], "sem_ia_paga": [linha(K, 0.0) for K in CAPITAIS]}
    # capital em que o custo fixo cai a 1% ao mês do patrimônio (apenas referência de escala)
    res["capital_para_custo_fixo_de_1pct_ao_mes_sem_ia"] = round(VPS_BRL / 0.01)
    res["capital_para_custo_fixo_de_0_1pct_ao_mes_sem_ia"] = round(VPS_BRL / 0.001)
    if saida:
        Path(saida).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in res["sem_ia_paga"]:
        print(r["capital_brl"], r["custo_total_mensal_brl"], r["retorno_bruto_minimo_mes_pct_do_patrimonio"], r["retorno_bruto_minimo_mes_pct_do_capital_exposto_max"], r["retorno_bruto_minimo_ano_composto_pct"])
    print("com IA no teto:")
    for r in res["com_ia_paga_no_teto"]:
        print(r["capital_brl"], r["custo_total_mensal_brl"], r["retorno_bruto_minimo_mes_pct_do_patrimonio"], r["retorno_bruto_minimo_mes_pct_do_capital_exposto_max"], r["retorno_bruto_minimo_ano_composto_pct"])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
