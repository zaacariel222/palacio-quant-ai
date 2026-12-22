"""Constantes de custo da Controladoria, centralizadas com fonte (B6). Uma única definição; os demais módulos importam daqui.

Slippage: o simulador usa 5 bps/lado (premissa, PESSIMISTA). O livro público mediu ~0,001 a 0,2 bps (mediana) e no máximo ~1,2 bps até US$ 50 mil
(docs/homologacao/CUSTOS_REAIS_EXECUCAO.md; 40 min, dia calmo). Usar o medido no lugar da premissa REDUZ o custo: é um cenário OTIMISTA, não conservador.
"""
TAXA_LADO = 0.0010                 # 0,10%/lado, verificada (CUSTOS_REAIS_EXECUCAO.md)
SLIP_SIMULADOR_LADO = 0.0005       # 5 bps/lado, premissa do simulador (pessimista frente ao medido)
SLIP_MEDIDO_TIPICO_LADO = 0.0001   # ~1 bp/lado: valor arredondado citado nos relatórios
SLIP_MEDIDO_MAXIMO_LADO = 0.00012  # 1,2 bps/lado: máximo medido até US$ 50 mil (dia calmo; amostra pequena)
FONTE_SLIPPAGE = "docs/homologacao/CUSTOS_REAIS_EXECUCAO.md"

# rótulos das colunas de sensibilidade: o medido é OTIMISTA frente à premissa de 5 bps
ROTULO_SLIP_1BP = "medido_otimista_1bp"
ROTULO_SLIP_1_2BPS = "medido_otimista_1,2bps"
ROTULO_SLIP_SIM = "premissa_simulador_5bps"
SLIP_LADO = {ROTULO_SLIP_1BP: SLIP_MEDIDO_TIPICO_LADO, ROTULO_SLIP_1_2BPS: SLIP_MEDIDO_MAXIMO_LADO, ROTULO_SLIP_SIM: SLIP_SIMULADOR_LADO}

# totais do registro das 429 operacoes (recalculados do zero em Decimal pela controladoria e pela revisao independente)
TOTAL_TAXAS_429 = 405.29
TOTAL_SLIPPAGE_429 = 202.64
CUSTO_IDA_VOLTA = 2 * (TAXA_LADO + SLIP_SIMULADOR_LADO)   # 0,003 (0,30%)

COMPRAR_MANTER_PCT = {"BTCUSDT": -47.16, "ETHUSDT": -37.67}   # COMPARACAO_24J
