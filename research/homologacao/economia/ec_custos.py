"""Laboratório de custos: separa taxas verificadas, slippage observado/estimado, spread, infraestrutura, IA e
resultado bruto/líquido. Só lê dados JÁ gerados (baixa_frequencia.json, viabilidade, diagnóstico) e as medições HF-3
documentadas; não refaz simulações."""
from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
DADOS = RAIZ / "docs/homologacao/dados"
VERIFICADAS = {
    "taxa_spot_VIP0_maker_bps": {"valor": 10.0, "fonte": "https://www.binance.com/en/fee/schedule (página oficial), lida em 2026-12-21; docs/homologacao/CUSTOS_REAIS_EXECUCAO.md", "status": "VERIFICADO"},
    "taxa_spot_VIP0_taker_bps": {"valor": 10.0, "fonte": "idem", "status": "VERIFICADO"},
    "desconto_BNB_bps_por_lado": {"valor": 7.5, "fonte": "premissa do simulador; a leitura de 21/12 mostrou rótulo promocional e coluna '0,095%' ambíguos", "status": "NÃO VERIFICADO"},
}
SLIPPAGE_OBSERVADO = {   # HF-3: livro público ao vivo, 2026-12-21 ~11:23-12:03 UTC, n=20 por símbolo, dia calmo (segunda)
    "fonte": "docs/homologacao/CUSTOS_REAIS_EXECUCAO.md (HF-3), medição de livro público, sem ordens",
    "bps_vs_meio_mediana_ordem_500usd": {"BTCUSDT": 0.001, "ETHUSDT": 0.033},
    "bps_vs_meio_p95_ordem_500usd": {"BTCUSDT": 0.054, "ETHUSDT": 0.10},
    "bps_vs_meio_p95_ordem_10000usd": {"BTCUSDT": 0.66, "ETHUSDT": 0.62},
    "bps_maximo_observado_ate_50000usd": 1.2,
    "limites": ["~40 min em 2 horas UTC de um único dia calmo", "estresse/crise/notícia NÃO medidos",
                "latência sinal->execução (gap até a abertura seguinte) NÃO medida", "p95 sobre 20 amostras é indicativo"],
}
SPREAD_OBSERVADO_BPS = {"BTCUSDT": 0.0022, "ETHUSDT": 0.067, "nota": "mediana; 1 tick; já embutido no 'vs meio' do slippage observado (não somar)"}
SLIPPAGE_ESTIMADO = {
    "premissa_simulador_bps_por_lado": 5.0,
    "cenarios_baixa_frequencia_bps_por_lado": {"baixo": 2.0, "oficial": 5.0, "elevado": 10.0, "estresse": 20.0},
    "proxy_Corwin_Schultz_bps_mediana": {"BTC": 8.4, "ETH": 13.8, "nota": "superestima muito o nível (mede volatilidade intrabarra); só padrão relativo"},
}
INFRA = {   # docs/fase-24/AUDITORIA_24A_24B_24E.md, docs/fase-24m/CUSTOS.md, baixa_frequencia_viabilidade.json
    "vps_brl_mes": {"valor": 108.99, "status": "DOCUMENTADO (KVM 2: 2 vCPU, ~8 GB); pago até 14/01/2027, sem renovação automática; preço depois: NÃO VERIFICADO"},
    "dominio_brl_mes": {"valor": round(333.08 / 12, 2), "status": "DOCUMENTADO (R$ 333,08/ano, pago até 14/12/2027)"},
    "lovable_supabase_outros_brl_mes": {"valor": None, "status": "NÃO VERIFICADO"},
    "cambio_brl_usd": {"valor": [5.0, 5.5], "status": "PARÂMETRO; câmbio atual NÃO VERIFICADO (docs herdam 5,72 de data antiga)"},
}
# Cenários de custo por lado (bps), DEFINIDOS ANTES de calcular. 'Conservador' = só o verificado/medido, sem presumir piora;
# 'Intermediário' = premissa oficial usada em TODOS os experimentos; 'Adverso' = cenário 'estresse' pré-registrado de baixa frequência.
CENARIOS_BPS = {
    "conservador": {"taxa": 10.0, "slippage": 1.2, "base": "taxa VERIFICADA + pior slippage observado ate US$ 50 mil (HF-3)"},
    "intermediario": {"taxa": 10.0, "slippage": 5.0, "base": "premissa oficial dos experimentos (0,10% + 0,05%)"},
    "adverso": {"taxa": 15.0, "slippage": 20.0, "base": "cenário 'estresse' pré-registrado (baixa_frequencia.json); taxa 0,15% hipotética"},
}
CAPITAIS_BRL = (500, 1000, 5000, 10000, 50000)
IA_USD_MES = {"zero_regras": 0.0, "teto_atual_5": 5.0, "plano_20": 20.0, "plano_100": 100.0}


def por_lado(c): return c["taxa"] + c["slippage"]


def equilibrio_por_operacao(nocional_usd=500.0):
    out = {}
    for n, c in CENARIOS_BPS.items():
        lado = por_lado(c)
        ida_volta = 2 * lado
        out[n] = {"custo_por_lado_bps": lado, "custo_ida_e_volta_bps": ida_volta,
                  "retorno_bruto_minimo_por_operacao_pct": round(ida_volta / 100, 4),
                  f"custo_usd_ida_e_volta_nocional_{int(nocional_usd)}": round(nocional_usd * ida_volta / 1e4, 3)}
    return out


def _bruto_liquido(t):
    liq, cus = t["resultado_usd"], t["custos_totais_usd"]
    return {"liquido_usd": round(liq, 2), "custos_usd": round(cus, 2), "bruto_aproximado_usd": round(liq + cus, 2),
            "taxa_usd": round(t["custo_observado_taxa_usd"], 2), "slippage_usd": round(t["custo_estimado_slippage_usd"], 2),
            "operacoes": t["operacoes"], "nocional_usd": round(t["nocional_negociado_usd"], 0),
            "queda_maxima_pct": round(t["queda_maxima_pct"], 2)}


def estrategias(dados=None):
    bf = dados or json.loads((DADOS / "baixa_frequencia.json").read_text("utf-8"))
    ver = {k: v["veredito"] for k, v in bf["veredito"].items()}
    out = {}
    for nome in ("lf1", "lf2", "lf3", "sma", "bh_equiv_lf1", "caixa"):
        por = {}
        for cen, tab in bf["tabela"].items():
            t = tab.get(nome)
            if not t:
                continue
            r = _bruto_liquido(t)
            if r["nocional_usd"]:
                r["custo_por_nocional_bps"] = round(10000 * r["custos_usd"] / r["nocional_usd"], 2)
                r["custo_por_lado_de_equilibrio_historico_bps"] = round(10000 * r["bruto_aproximado_usd"] / r["nocional_usd"], 1)
                r["custo_medio_por_operacao_usd"] = round(r["custos_usd"] / r["operacoes"], 2) if r["operacoes"] else None
                r["bruto_medio_por_operacao_usd"] = round(r["bruto_aproximado_usd"] / r["operacoes"], 2) if r["operacoes"] else None
            por[cen] = r
        out[nome] = {"cenarios": por, "veredito_pre_registrado": ver.get(nome, "n/a (benchmark)")}
    o = bf["estrategia_original_janela_comum"]
    out["sistema_original_429_operacoes"] = {
        "liquido_usd": o["resultado_liquido_original_usd"], "custos_usd": o["custos_original_usd"],
        "bruto_aproximado_usd": round(o["resultado_liquido_original_usd"] + o["custos_original_usd"], 2),
        "operacoes": o["operacoes_originais"], "janela": o["janela"],
        "nota": "bruto -135,58 do diagnóstico de rentabilidade; capital original ASSUMIDO em US$ 10.000; 1 amostra curta (~21 meses)"}
    out["aviso_bruto"] = ("bruto aproximado = líquido + custos (aditivo); não existe cenário sem custos nos arquivos e o efeito composto "
                          "faz o contrafactual real diferir. Resultados históricos em-amostra; vereditos pré-registrados = REPROVADA.")
    return out


def minimo_mensal_por_capital():
    out = {"nota": "PISO: só custos fixos (VPS+domínio+IA); custo variável de negociação entra no retorno líquido simulado e soma por cima",
           "linhas": []}
    fixo_brl = INFRA["vps_brl_mes"]["valor"] + INFRA["dominio_brl_mes"]["valor"]
    for cambio in INFRA["cambio_brl_usd"]["valor"]:
        for nome, ia in IA_USD_MES.items():
            f = fixo_brl + ia * cambio
            out["linhas"].append({"cambio": cambio, "ia": nome, "custo_fixo_brl_mes": round(f, 2),
                                  "retorno_mensal_minimo_pct_por_capital_brl": {str(c): round(100 * f / c, 2) for c in CAPITAIS_BRL}})
    return out


def custo_minimo_sustentavel():
    fixo = INFRA["vps_brl_mes"]["valor"] + INFRA["dominio_brl_mes"]["valor"]
    return {"sem_ia_paga_brl_mes": round(fixo, 2),
            "com_ia_us5_brl_mes": [round(fixo + 5 * c, 2) for c in INFRA["cambio_brl_usd"]["valor"]],
            "premissas": ["VPS atual KVM 2 R$ 108,99 (faixas menores: preço NÃO VERIFICADO)", "domínio R$ 333,08/ano",
                          "IA US$ 0 (modo regras) a US$ 5 (teto atual)", "câmbio 5,0-5,5 NÃO VERIFICADO",
                          "Lovable/Supabase/outros NÃO VERIFICADOS (fora da conta)", "sem impostos nem custo de conversão"],
            "pago_ate": {"vps": "2027-01-14", "dominio": "2027-12-14"}}


def laboratorio(dados=None):
    return {"taxas_oficiais": VERIFICADAS, "slippage_observado": SLIPPAGE_OBSERVADO, "slippage_estimado": SLIPPAGE_ESTIMADO,
            "spread_observado_bps": SPREAD_OBSERVADO_BPS, "infraestrutura": INFRA, "ia_usd_mes_planos": IA_USD_MES,
            "cenarios_definidos_antes_bps_por_lado": CENARIOS_BPS, "equilibrio_por_operacao": equilibrio_por_operacao(),
            "estrategias_bruto_liquido": estrategias(dados), "minimo_mensal_por_capital": minimo_mensal_por_capital(),
            "custo_minimo_mensal_sustentavel": custo_minimo_sustentavel()}
