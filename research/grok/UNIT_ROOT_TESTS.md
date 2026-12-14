# Testes de Raiz Unitária

**Arquivo:** `src/palacio/quant/unit_root.py`  
**Commit:** `9f245df`

## Propósito

Diagnosticar estacionariedade de séries antes de aplicar Newey-West, Lo η(q) ou DSR.  
Retornos devem ser estacionários; níveis/preços frequentemente não são.

## Testes

| Teste | H0 | Interpretação (5%) |
|-------|----|---------------------|
| ADF | Raiz unitária | p < 0.05 → rejeita (estacionária) |
| KPSS | Estacionariedade | p < 0.05 → rejeita (não-estacionária) |
| Phillips-Perron (aprox.) | Raiz unitária | Aproximação leve |

## Uso

```python
from palacio.quant.unit_root import stationarity_summary
import numpy as np

returns = np.random.normal(0.0005, 0.01, 500)
summary = stationarity_summary(returns)
print(summary["conclusion"])
```

## Nota

- Phillips-Perron aqui é uma aproximação simples. Para valores críticos MacKinnon completos, use `arch.unitroot.PhillipsPerron`.
- PBO/CSCV permanece separado.
- Simulação apenas.
