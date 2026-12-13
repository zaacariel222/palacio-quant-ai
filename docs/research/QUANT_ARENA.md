# QUANT ARENA — campeonato experimental de estratégias

Ambiente de comparação sob condições idênticas: mesmos candles, carteira
virtual independente de 10.000 USDT por participante, taxa de 0,10% e
slippage de 0,05% por mudança de posição. O sinal do candle t rende o
retorno de t→t+1 (sem lookahead). Dados: 1.000 candles 1h públicos da
Binance por ativo (BTC, ETH, SOL), divididos cronologicamente em
treino/validação (750) e **holdout inédito** (250). Resultados completos em
`lab/reports/arena.json`; código em `lab/arena.py` e `lab/strategies.py`.

**Critério de ranking**: escore composto (Sharpe, consistência, drawdown,
desempenho no holdout, significância estatística) — nunca só o maior lucro
histórico. Resultados passados não garantem rentabilidade futura; a janela
analisada é predominantemente de baixa (buy-and-hold BTC: −23,8% no treino).

## Resultados — BTCUSDT

| Estratégia | Treino | Sharpe | Trades | DD máx | Holdout | Custos (US$) |
|---|---|---|---|---|---|---|
| ema_crossover | −18,5% | −7,85 | 17 | 18,8% | **+4,9%** | 466 |
| trend_gate_replica (sistema atual) | −3,2% | −5,08 | 2 | 3,2% | 0,0% (0 trades) | 59 |
| rsi_mean_reversion | −9,0% | −2,59 | 6 | 17,5% | −21,1% | 171 |
| buy_and_hold | −23,8% | −5,25 | 1 | 30,9% | −18,6% | 15 |
| trend_gate_relaxed | −12,8% | −7,72 | 8 | 13,9% | −3,4% | 230 |
| macd_trend | −21,0% | −8,26 | 28 | 24,3% | −14,0% | 754 |
| random_baseline (controle) | −41,9% | −16,87 | 184 | 42,7% | −27,9% | 4.122 |

## Resultados — ETHUSDT / SOLUSDT (resumo)

- ETH: trend_gate_replica −2,9% (3 trades, DD 3,7%), holdout 0,0%;
  ema_crossover −16,4% → holdout +1,7%; buy_and_hold −26,5% → −10,3%.
- SOL: trend_gate_replica −3,4% (1 trade, DD 4,1%), holdout 0,0%;
  ema_crossover −8,9% → −7,2%; buy_and_hold −24,1% → −18,9%.

## Leitura científica (VALIDATOR + COST + DARWIN)

- **Nenhuma estratégia apresentou vantagem estatística robusta**: intervalos
  de confiança de 95% (bootstrap) do retorno incluem zero ou são negativos
  para a réplica do sistema atual (BTC: [−7,4%, +0,3%], p=0,30). Após
  correção de Bonferroni, ema_crossover, buy_and_hold, macd_trend e o
  controle aleatório são "significativos" — mas no sentido de
  **perderem de forma consistente** nesta janela de baixa.
- A réplica da porta atual é a estratégia de **menor perda e menor
  drawdown** nos três ativos — proteção real de capital —, mas com
  atividade quase nula (0 operações no holdout dos três ativos): ela
  "vence" por não jogar, o que não constitui vantagem estatística.
- Custos importam: o controle aleatório pagou US$ 4.122 em taxas/slippage
  (184 operações) — 41% do capital inicial só em custos. MACD pagou US$ 754.
  Estratégias frequentes precisam de vantagem bruta muito maior.
- Walk-forward (4 janelas, BTC): ema_crossover foi negativa em 3 de 4
  janelas e positiva na última (+4,9%) — comportamento dependente de regime,
  não vantagem estável.
- Regimes na janela BTC (REGIME): baixa_calmo 37,2%, baixa_volatil 22,6%,
  alta_volatil 19,0%, alta_calmo 4,4%. Conclusões valem para este regime;
  estratégias de tendência longa não foram testadas em mercado de alta
  sustentada nesta amostra.

## Limitações

Amostra de ~41 dias por ativo; slippage fixo (crises custam mais); sem
funding/short; posição binária (sem dimensionamento); um único período
gráfico (1h) com aproximações multiperíodo por reamostragem. A Arena deve
ser reexecutada com janelas maiores e múltiplos regimes antes de qualquer
promoção de estratégia.
