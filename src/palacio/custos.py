"""Fase 24-J: fonte única das premissas de custo de negociação.

Antes da 24-J havia cinco cópias: corretora simulada (0,10% + 0,05%), backtest (0,10% + 0,05%), Testnet (só taxa de
0,10% na projeção de risco), dossiê (0,10% + 0,05%) e prospectivo (0,15% por lado). Agora todos leem daqui.

- TAXA_PCT e DERRAPAGEM_PCT: premissa operacional (taxa Spot padrão + deslizamento estimado), por lado.
- CUSTO_LADO: as duas somadas, como fração (0,0015).
- ESTRESSE_*: premissa conservadora dos laboratórios V3 e V4 (0,15% + 0,05%), usada só em pesquisa e em
  análises de sensibilidade. Diferenças entre as duas devem ser declaradas em qualquer relatório.
"""
from decimal import Decimal

TAXA_PCT = Decimal("0.10")
DERRAPAGEM_PCT = Decimal("0.05")
CUSTO_LADO = float((TAXA_PCT + DERRAPAGEM_PCT) / 100)          # 0.0015
CUSTO_IDA_E_VOLTA = 2 * CUSTO_LADO                              # 0.003

ESTRESSE_TAXA_PCT = Decimal("0.15")
ESTRESSE_DERRAPAGEM_PCT = Decimal("0.05")


def custo_da_ordem(valor: Decimal) -> Decimal:
    """Custo estimado (taxa + deslizamento) de uma ordem de `valor` em moeda de cotação."""
    return valor * (TAXA_PCT + DERRAPAGEM_PCT) / 100
