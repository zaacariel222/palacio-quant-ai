# Deflated Sharpe Ratio (DSR)

Implementado em `src/palacio/quant/deflated_sharpe.py`.

## O que é

O DSR é a probabilidade de que o Sharpe verdadeiro de uma estratégia seja maior que zero, **depois de corrigir**:
- Número de trials testados (selection bias)
- Não-normalidade dos retornos (skew e kurtosis)
- Tamanho finito da amostra

Referência: Bailey & López de Prado (2014).

## Fórmula resumida

1. `SR0 = √V · [(1-γ)·Z(1-1/N) + γ·Z(1-1/(N·e))]`
2. `DSR = Φ[(SR - SR0) · √(T-1) / √(1 - skew·SR + ((kurt-1)/4)·SR²)]`

Onde todos os Sharpes são **período** (não anualizados).

## Exemplo de uso

```python
from palacio.quant.deflated_sharpe import deflated_sharpe_ratio, deflated_sharpe_from_returns
import numpy as np

# Forma direta
result = deflated_sharpe_ratio(
    sr=0.158,          # Sharpe diário (≈ 2.5 anualizado)
    n_obs=1250,
    n_trials=100,
    sr_variance=0.002, # variância diária dos trials
    skew=-3.0,
    kurtosis=10.0,     # Pearson
)
print(result["dsr"])  # ≈ 0.90

# A partir de retornos + lista de Sharpes dos trials
returns = np.random.normal(0.0005, 0.01, 1000)
trial_sharpes = np.random.normal(0.0, 0.05, 50)
result2 = deflated_sharpe_from_returns(returns, trial_sharpes)
print(result2["dsr"])
```

## Interpretação

| DSR     | Interpretação                          |
|---------|----------------------------------------|
| > 0.95  | Evidência forte de edge real            |
| 0.80–0.95 | Evidência moderada; investigar mais  |
| < 0.80  | Provavelmente overfit ou sorte         |

## Integração com CPCV

Use os Sharpes dos splits do CPCV como `trial_sharpes` para obter um DSR realista do processo de pesquisa.

## Avisos

- Nunca passe Sharpe anualizado diretamente.
- `n_trials` deve refletir trials **independentes** (ou use número efetivo).
- DSR alto não garante lucro futuro; só reduz a probabilidade de falso positivo.
