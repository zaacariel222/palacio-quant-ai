# Combinatorial Purged Cross-Validation (CPCV)

Implementado em `src/palacio/backtest/cpcv.py`.

## Fórmulas

- Número de splits: \( C(N, k) \)
- Número de caminhos completos: \( C(N-1, k-1) \)
- Exemplo clássico: N=6, k=2 → 15 splits e 5 caminhos.

## Exemplo de uso

```python
from palacio.backtest import (
    cpcv_backtest, summary_cpcv, CPCVConfig, sma_cross, Costs, n_splits, n_paths
)

print(f"Splits: {n_splits(6, 2)}")   # 15
print(f"Paths:  {n_paths(6, 2)}")    # 5

config = CPCVConfig(n_groups=6, n_test_groups=2, embargo_pct=0.01)

results = cpcv_backtest(
    candles=candles,
    strategy_factory=sma_cross,
    param_grid=[{"fast": 10, "slow": 30}, {"fast": 20, "slow": 50}],
    interval="1h",
    config=config,
    costs=Costs(),
)

print(summary_cpcv(results))
```

## Quando usar CPCV vs Purged K-Fold

| Método              | Caminhos | Uso principal                     | Custo computacional |
|----------------------|----------|-----------------------------------|---------------------|
| Purged K-Fold        | 1        | Validação rápida                  | Baixo               |
| CPCV (N=6, k=2)      | 5        | Distribuição de performance         | Médio              |
| CPCV (N=8, k=2)      | 7        | Análise de robustez               | Alto                |

## Recomendação

- Use **Purged K-Fold** para iteração rápida.
- Use **CPCV** para validação final e estimativa de Probability of Backtest Overfitting (PBO).
- Sempre registre `N`, `k` e `embargo_pct` nos relatórios.

Referência: López de Prado, *Advances in Financial Machine Learning*, Cap. 12.
