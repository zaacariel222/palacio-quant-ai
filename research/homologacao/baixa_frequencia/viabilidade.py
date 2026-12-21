"""Viabilidade financeira (missão 8). Custos fixos lidos do repositório (fontes citadas); câmbio é PARÂMETRO (NÃO VERIFICADO o atual).
Resultados históricos aplicados ao capital sem projeção nem promessa."""
CAPITAIS_BRL = (500, 1_000, 5_000, 10_000, 50_000)
CAMBIOS = (5.00, 5.50, 6.00)
FONTES = {
    "vps_brl_mes": (108.99, "docs/fase-24/AUDITORIA_24A_24B_24E.md (linha 'VPS KVM 2') e docs/fase-24m/CUSTOS.md; pago até 14/01/2027, sem renovação automática; preço após essa data: NÃO VERIFICADO"),
    "dominio_brl_mes": (333.08 / 12, "docs/fase-24m/CUSTOS.md (R$ 333,08/ano, já pago até 14/12/2027) / 12"),
    "ia_usd_mes_medido": (1.5, "docs/fase-24/AUDITORIA_24A_24B_24E.md (IA medida ≈ US$ 1,5/mês); outros documentos citam US$ 2 a US$ 2,8 (24I, 24L); medidas pontuais, não contínuas"),
    "ia_usd_mes_teto": (5.0, "docs/homologacao/CUSTOS_E_MEMORIA.md (orçamento US$ 5/mês)"),
}


def custo_fixo_brl(cambio: float, nivel: str) -> float:
    vps, dom = FONTES["vps_brl_mes"][0], FONTES["dominio_brl_mes"][0]
    ia = FONTES["ia_usd_mes_medido" if nivel == "medido" else "ia_usd_mes_teto"][0] * cambio
    return vps + dom + ia


def tabela(retornos_mensais_pct: dict) -> dict:
    """retornos_mensais_pct: {hipotese: retorno médio mensal histórico, em % (aritmético, cenário oficial, já líquido de taxa e slippage)}."""
    out = {"fontes_custos_fixos": {k: {"valor": v[0], "fonte": v[1]} for k, v in FONTES.items()},
           "cambio": "parâmetro; NÃO VERIFICADO o câmbio atual", "linhas": [], "ponto_de_equilibrio": [], "capital_minimo_para_cobrir_custos": []}
    for cambio in CAMBIOS:
        for nivel in ("medido", "teto"):
            fixo = custo_fixo_brl(cambio, nivel)
            for cap in CAPITAIS_BRL:
                out["ponto_de_equilibrio"].append({"cambio": cambio, "nivel_ia": nivel, "capital_brl": cap, "custo_fixo_brl_mes": round(fixo, 2),
                                                   "retorno_mensal_necessario_pct": round(100 * fixo / cap, 2),
                                                   "meses_ate_custos_fixos_igualarem_o_capital": round(cap / fixo, 1),
                                                   "custos_fixos_anuais_pct_do_capital": round(1200 * fixo / cap, 1)})
            for h, rm in retornos_mensais_pct.items():
                out["capital_minimo_para_cobrir_custos"].append({"cambio": cambio, "nivel_ia": nivel, "hipotese": h, "retorno_mensal_historico_pct": round(rm, 3),
                                                                 "capital_brl_de_equilibrio": None if rm <= 0 else round(100 * fixo / rm, 0)})
    for cambio in (5.50,):
        for cap in CAPITAIS_BRL:
            for h, rm in retornos_mensais_pct.items():
                for nivel in ("medido", "teto"):
                    fixo = custo_fixo_brl(cambio, nivel)
                    bruto = cap * rm / 100
                    out["linhas"].append({"cambio": cambio, "nivel_ia": nivel, "capital_brl": cap, "hipotese": h, "resultado_historico_medio_mensal_brl": round(bruto, 2),
                                          "custo_fixo_brl_mes": round(fixo, 2), "resultado_apos_custos_fixos_brl_mes": round(bruto - fixo, 2)})
    out["aviso"] = ("Resultado histórico médio de uma simulação exploratória (sem execução real, dados já consultados); NÃO é projeção nem promessa. "
                    "Taxas e slippage já estão dentro do retorno simulado; custos fixos não. Sem impostos, sem custo de conversão cambial e sem lote mínimo da corretora (NÃO VERIFICADOS).")
    return out
