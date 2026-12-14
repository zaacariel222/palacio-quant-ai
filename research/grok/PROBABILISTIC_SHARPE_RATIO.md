# Probabilistic Sharpe Ratio (PSR)

**Implementação:** `probabilistic_sharpe_ratio` em `deflated_sharpe.py`  
**Referência:** Bailey & López de Prado (2012)

## Definição

P(true SR > SR*) dado o SR observado, T observações, skew e kurtosis.

O DSR é um caso especial do PSR onde SR* = SR0 (máximo esperado por sorte).

## Uso

```python
from palacio.quant.deflated_sharpe import probabilistic_sharpe_ratio

psr = probabilistic_sharpe_ratio(
    sr=0.05,
    sr_benchmark=0.0,
    n_obs=1000,
    skew=-0.5,
    kurtosis=4.0,
)
```
