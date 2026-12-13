# Uso do Purged K-Fold

Implementado em `src/palacio/backtest/purged_kfold.py`.

## Exemplo

```python
from palacio.backtest import purged_kfold_backtest, summary_purged_kfold, sma_cross, Costs
from palacio.data.binance import Candle  # ou seus candles

candles: list[Candle] = ...  # carregue seus dados

results = purged_kfold_backtest(
    candles=candles,
    strategy_factory=sma_cross,
    param_grid=[{"fast": 10, "slow": 30}, {"fast": 20, "slow": 50}],
    interval="1h",
    n_splits=5,
    embargo_pct=0.01,   # 1% de embargo
    purge_pct=0.0,      # aumente se labels dependem de futuro
    costs=Costs(fee_pct=0.1, slippage_pct=0.05),
)

print(summary_purged_kfold(results))
```

## Parâmetros

- `embargo_pct`: percentual de barras após o teste que são removidas do treino (evita leakage imediato).
- `purge_pct`: percentual de barras antes do teste removidas (necessário quando o label depende de dados futuros, ex. triple barrier).

## Referência

López de Prado, *Advances in Financial Machine Learning*, Capítulo 7.
