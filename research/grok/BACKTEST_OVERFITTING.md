# Probability of Backtest Overfitting (PBO)

**Método:** Combinatorially Symmetric Cross-Validation (CSCV)  
**Referência:** Bailey, Borwein, López de Prado & Zhu (2016)

## Distinção importante

| Método | Objetivo | Estrutura |
|---------|----------|-----------|
| CPCV | Múltiplos caminhos OOS | C(N, k) splits, φ caminhos |
| CSCV / PBO | Probabilidade de overfitting da seleção | C(S, S/2) splits simétricos |

**Não são intercambiáveis.**

## Interpretação

- PBO ≈ 0: seleção IS generaliza bem.
- PBO ≈ 0.5: seleção equivalente a escolha aleatória.
- PBO > 0.5: seleção sistematicamente piora OOS.
- Regra de bolso: rejeitar se PBO > 0.05 (Neyman-Pearson).

## Uso

```python
from palacio.quant.pbo import probability_of_backtest_overfitting
import numpy as np

returns = np.random.normal(0, 0.01, size=(1000, 50))  # T×N
result = probability_of_backtest_overfitting(returns, n_blocks=16)
print(result["pbo"])
```
