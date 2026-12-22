"""Economia do fundador por capital (Controladoria, item 6). Só aritmética sobre custos DOCUMENTADOS; nenhuma projeção de retorno.

Fontes: docs/fase-24m/CUSTOS.md (VPS R$ 108,99/mês; domínios da Hostinger NÃO servem a produção; IA medida ≈ US$ 2,1/mês, teto US$ 5),
docs/homologacao/CUSTOS_REAIS_EXECUCAO.md (taxa 0,10%/lado verificada; slippage medido ≤ 1,2 bps (OTIMISTA frente à premissa do simulador de 5 bps)),
docs/homologacao/ECONOMIA_E_EFICIENCIA.md (cenários de custo fixo), docs/fase-24t/CUSTO_REAL.md (avaliação 24-T ≤ US$ 0,84, pontual).
CÂMBIO: premissa declarada de R$ 5,50/US$ (NÃO VERIFICADO; sensibilidade 5,00 e 6,00). Lovable/Supabase/impostos/IOF/domínio .com.br: NÃO VERIFICADOS (fora da conta).
Definições: sobrevivência operacional = quantos meses o capital cobre o custo fixo SEM negociar; ponto de equilíbrio = retorno BRUTO mensal necessário para pagar
custo fixo + execução; rentabilidade = só existe se houver vantagem demonstrada (não há): o retorno líquido mensal OBSERVADO do sistema original é mostrado como referência histórica (não previsão).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import fc_metricas as M  # noqa: E402

CAPITAIS_BRL = (500, 1_000, 2_500, 5_000, 10_000, 25_000, 50_000, 100_000)
CAMBIOS = (5.0, 5.5, 6.0)
CAMBIO_CENTRAL = 5.5
VPS = 108.99                    # R$/mês; paga até 14/01/2027; preço após: NÃO VERIFICADO
DOMINIO_HOSTINGER_NAO_PALACIO = round(333.08 / 12, 2)   # 27,76: documentado em ECONOMIA_E_EFICIENCIA, mas CUSTOS.md mostra que NÃO serve a produção
IA_USD = {"regras": 0.0, "medido_~2,1": 2.1, "teto_5": 5.0}
from fc_constantes import SLIP_LADO, TAXA_LADO, ROTULO_SLIP_1_2BPS  # noqa: E402  (B6: constantes únicas, com fonte, em fc_constantes.py)
# do sistema original (429 operações, 21,5 meses): nocional negociado por mês / capital
TURNOVER_MES_ORIGINAL = 40.5289 / 21.5            # notional(ent+saída)/capital por mês; fc_decomposicao (fc_metricas.turnover)
RETORNO_LIQUIDO_MENSAL_OBSERVADO = -0.0744 / 21.5  # −7,44% em 21,5 meses; histórico, não previsão
POSICAO_PCT_PATRIMONIO = 0.047                    # tamanho médio de posição da produção simulada


def fixos(cambio: float) -> dict:
    ia = {k: v * cambio for k, v in IA_USD.items()}
    return {
        "A_comprovado_regras": {"VPS": VPS, "IA": ia["regras"], "dados": 0.0, "total": VPS},
        "B_comprovado_IA_medida": {"VPS": VPS, "IA": ia["medido_~2,1"], "dados": 0.0, "total": VPS + ia["medido_~2,1"]},
        "C_IA_no_teto_US$5": {"VPS": VPS, "IA": ia["teto_5"], "dados": 0.0, "total": VPS + ia["teto_5"]},
        "D_documentacao_antiga_(inclui_domínio_Hostinger_que_NÃO_serve_a_produção)": {"VPS": VPS, "domínio_alheio": DOMINIO_HOSTINGER_NAO_PALACIO, "IA": ia["teto_5"], "dados": 0.0,
                                                                                    "total": VPS + DOMINIO_HOSTINGER_NAO_PALACIO + ia["teto_5"]},
    }


CATEGORIAS = {
    "VPS": {"classe": "COMPARTILHADO (hospeda toda a plataforma, não só a negociação)", "incremental_para_negociar": "≈ 0 se a VPS já existe; senão R$ 108,99/mês inteiro",
            "exclusivo_da_pesquisa": "não (a pesquisa roda na máquina de desenvolvimento local)"},
    "IA": {"classe": "EXCLUSIVO da camada de decisão; ganho financeiro da IA NÃO DEMONSTRADO", "incremental_para_negociar": "US$ 0 em modo regras; ≈ US$ 2,1 medido; teto US$ 5",
           "exclusivo_da_pesquisa": "avaliação 24-T: ≤ US$ 0,84 uma vez (pontual)"},
    "dados": {"classe": "EXCLUSIVO da pesquisa/decisão; Binance pública", "incremental_para_negociar": "R$ 0", "exclusivo_da_pesquisa": "R$ 0 (klines/livro públicos)"},
    "execução": {"classe": "VARIÁVEL com o giro (taxa 0,10%/lado verificada; slippage medido ≤ 1,2 bps (otimista), premissa 5 bps)", "incremental_para_negociar": "proporcional ao nocional negociado",
                 "exclusivo_da_pesquisa": "0 (simulação)"},
    "não verificados": {"classe": "Lovable, Supabase (free), domínio .com.br, impostos, IOF/câmbio na entrada e saída de BRL", "incremental_para_negociar": "NÃO VERIFICADO", "exclusivo_da_pesquisa": "NÃO VERIFICADO"},
}


def linha(cap_brl: float, cambio: float) -> dict:
    cap_usd = cap_brl / cambio
    fx = fixos(cambio)
    exec_mes = {k: TURNOVER_MES_ORIGINAL * (TAXA_LADO + s) for k, s in SLIP_LADO.items()}       # fração do capital por mês, giro do sistema original
    out = {"capital_brl": cap_brl, "capital_usd_no_cambio": round(cap_usd, 2), "cambio": cambio,
           "posicao_tipica_usd_(4,7%)": round(cap_usd * POSICAO_PCT_PATRIMONIO, 2),
           "alerta_ordem_minima": ("posição típica de ~US$ " + f"{cap_usd * POSICAO_PCT_PATRIMONIO:.2f}" + " pode ficar abaixo do mínimo de ordem da exchange (valor NÃO VERIFICADO; costuma ser ~US$ 5 a 10)") if cap_usd * POSICAO_PCT_PATRIMONIO < 10 else None,
           "cenarios": {}}
    for nome, f in fx.items():
        t = f["total"]
        meses = cap_brl / t
        out["cenarios"][nome] = {
            "custo_fixo_mensal_brl": round(t, 2),
            "sobrevivencia_operacional_meses_sem_negociar": round(meses, 1),
            "custo_fixo_pct_do_capital_ao_mes": round(100 * t / cap_brl, 3),
            "equilibrio_retorno_bruto_mensal_pct": {k: round(100 * (t / cap_brl + e), 3) for k, e in exec_mes.items()},
            "equilibrio_incremental_se_VPS_ja_existe_pct": {k: round(100 * ((t - VPS) / cap_brl + e), 3) for k, e in exec_mes.items()},
        }
    out["rentabilidade"] = {"retorno_liquido_mensal_observado_original_pct_(histórico,_não_previsão)": round(100 * RETORNO_LIQUIDO_MENSAL_OBSERVADO, 3),
                            "veredito": "NÃO DEMONSTRADA: nenhuma estratégia tem vantagem comprovada; o equilíbrio acima é um PISO exigido, não uma expectativa"}
    return out


def gerar() -> dict:
    out = {"natureza": "ARITMÉTICA sobre custos documentados; sem projeção de retorno", "premissa_cambio": f"R$ {CAMBIO_CENTRAL}/US$ central (NÃO VERIFICADO); sensibilidade {CAMBIOS}",
           "categorias": CATEGORIAS,
           "giro_usado_na_execucao": {"fonte": "sistema original: nocional negociado/capital = 40,53× em 21,5 meses ⇒ 1,885×/mês (429 operações; posição ≈ 4,7% do patrimônio)",
                                      "execução_mensal_pct_do_capital": {k: round(100 * TURNOVER_MES_ORIGINAL * (TAXA_LADO + s), 4) for k, s in SLIP_LADO.items()},
                                      "aviso": "estratégia de menor giro tem execução proporcionalmente menor; o piso fixo (VPS/IA) não muda"},
           "custos_fixos_brl_mes_por_cambio": {str(c): {k: round(v["total"], 2) for k, v in fixos(c).items()} for c in CAMBIOS},
           "por_capital": [linha(c, CAMBIO_CENTRAL) for c in CAPITAIS_BRL],
           "sensibilidade_cambio_equilibrio_cenario_B_slippage_medido": {str(c): {str(cap): linha(cap, c)["cenarios"]["B_comprovado_IA_medida"]["equilibrio_retorno_bruto_mensal_pct"][ROTULO_SLIP_1_2BPS]
                                                                                for cap in CAPITAIS_BRL} for c in CAMBIOS},
           "interpretacao": [
               "Sobrevivência operacional: com R$ 500 o capital cobre ~4,6 meses só da VPS, sem negociar; o custo fixo come 21,8% do capital por mês.",
               "Ponto de equilíbrio: exige retorno BRUTO mensal acima do mostrado; o sistema original teve bruto negativo (−0,3% do nocional/operação) e líquido −0,35%/mês.",
               "A VPS é custo COMPARTILHADO: se a plataforma existir de qualquer forma, o equilíbrio INCREMENTAL da negociação é bem menor (coluna incremental).",
               "Nenhum retorno futuro é projetado: sem vantagem demonstrada, o resultado esperado de operar com capital real é perda de custos (fixos + execução)."]}
    return out


def main():
    d = gerar()
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "economia_fundador.json"
    dest.write_text(json.dumps(M.para_json(d), ensure_ascii=False, indent=1) + "\n", "utf-8")
    for l in d["por_capital"]:
        c = l["cenarios"]["B_comprovado_IA_medida"]
        print(l["capital_brl"], c["custo_fixo_mensal_brl"], c["sobrevivencia_operacional_meses_sem_negociar"], c["equilibrio_retorno_bruto_mensal_pct"], c["equilibrio_incremental_se_VPS_ja_existe_pct"][ROTULO_SLIP_1_2BPS], l["alerta_ordem_minima"] is not None)


if __name__ == "__main__":
    main()
