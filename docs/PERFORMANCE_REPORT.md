# Relatório de Desempenho — Fase 03

## Janelas e métricas

`GET /evaluation/{1h|24h|7d|30d|90d}` devolve, por janela:

- Capital inicial e atual; lucro líquido (antes e depois dos custos de IA); prejuízo bruto.
- Número de operações e de operações fechadas; taxa de acerto.
- Drawdown máximo; expectativa matemática por operação; profit factor.
- Sharpe e Sortino sobre a curva de equity da janela.
- Taxas, slippage e custos de IA acumulados.
- Comparação com comprar e manter (buy-and-hold) no mesmo período.
- Desempenho por ativo e por estratégia; divergências entre agentes.

## Separação histórico × simulação contínua

O campo `historical_backtest` traz o backtest fora-da-amostra (cruzamento de EMAs com taxas/slippage) rotulado como resultado histórico. Os demais campos refletem apenas a simulação contínua real. Os dois nunca são somados.

## Estado na abertura da Fase 03

Carteira: 10.000 USDT, 0 operações executadas, drawdown 0%, reconciliação íntegra. As decisões até aqui foram WAIT fundamentadas (períodos divergentes, volume fraco, Fear & Greed em 7 — medo extremo). Sem operações, métricas como taxa de acerto e Sharpe permanecem nulas por ausência de amostra — o relatório declara isso em vez de estimar.
