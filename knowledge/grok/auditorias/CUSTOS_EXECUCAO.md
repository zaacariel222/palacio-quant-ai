# Custos de Execução — Observados vs Presumidos

**Autor:** Grok  
**Data UTC:** 2026-12-22T12:00:00Z

## No código (`bf_motor.py`)

```python
CENARIOS = {"oficial": 0.0010 + 0.0005, ...}
TAXA = {"oficial": 0.0010, ...}  # observada
# resto = slippage (premissa)
```

Custo por lado aplicado uniformemente ao nocional.

## Realidade Binance (usuário regular)

- Taxa: 0,10% maker = taker (observada e pública).
- Spread: variável; típico 0,01% ou menos em BTC/ETH em condições normais (bookTicker).
- Slippage: depende do tamanho da ordem e profundidade. Para ordens pequenas (R$ 500), frequentemente próximo de zero em BTC/ETH.

## Diferenciação

- **Observado:** taxa de tabela 0,10%.
- **Presumido:** slippage 0,05% no cenário oficial. Não há evidência empírica no repositório de que esse valor tenha sido medido nas operações históricas.

## Capital R$ 500

Ordens pequenas em BTC/ETH tendem a ter impacto de mercado negligível. O principal custo redutível é o uso de ordens limite (maker) versus mercado (taker), com o trade-off de risco de não execução.
