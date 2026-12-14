# GROK_PHASE093_HANDOFF.md
## Integração e validação do laboratório

**Branch:** `grok/global-quant-research`  
**Status:** Integrado. Testes executados. Ranking real produzido.

---

## Correções aplicadas

1. `lab_real.py` agora usa `metrics_v2` e custos oficiais (`BACKTEST`).
2. PnL em unidades monetárias com reconciliação.
3. Custo de encerramento forçado.
4. Testes com resultados conhecidos: **5 passed**.

---

## Ranking real (BTCUSDT, 1d, n=1000, capital 10.000)

| Estratégia | Líquido | Final | Max DD | Sharpe | Sortino | Trades | WR | Custos |
|------------|---------|-------|--------|--------|---------|--------|----|--------|
| sma_20_50 | +3654 | 13654 | -35.5% | 0.46 | 0.53 | 11 | 55% | 352 |
| regime_causal | +3007 | 13007 | -61.1% | 0.28 | 0.37 | 102 | 44% | 3264 |
| cash | 0 | 10000 | 0% | 0.00 | 0.00 | 0 | — | 0 |
| momentum_20 | -125 | 9875 | -89.4% | -0.01 | -0.01 | 108 | 36% | 3456 |
| buy_hold | -456 | 9544 | -51.6% | -0.04 | -0.05 | 1 | 0% | 32 |
| mean_rev_20 | -7620 | 2380 | -82.8% | -1.21 | -0.81 | 142 | 38% | 4544 |

## Ranking real (ETHUSDT)

| Estratégia | Líquido | Final | Max DD | Sharpe | Sortino | Trades |
|------------|---------|-------|--------|--------|---------|--------|
| sma_20_50 | +6088 | 16088 | -33.9% | 0.55 | 0.60 | 8 |
| momentum_20 | +3001 | 13001 | -141% | 0.16 | 0.23 | 104 |
| cash | 0 | 10000 | 0% | 0.00 | 0.00 | 0 |
| buy_hold | -2752 | 7248 | -70.1% | -0.15 | -0.22 | 1 |

---

## Impedimentos

- Ablation leave-one-agent-out: sem logs de sinais dos 24 agentes.
- Paginação >1000 candles: não executada (rate limit).
- Intervalos de confiança / bootstrap: não aplicados ao ranking.
- Sistema oficial dos agentes: não reproduzível sem sinais.

## Declaração

SMA 20/50 mostrou retorno líquido positivo em BTC e ETH neste período exploratório. Resultado não é evidência prospectiva. Main preservada. VPS não modificada.
