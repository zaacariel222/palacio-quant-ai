# Ajuste Newey-West (HAC) para o Deflated Sharpe Ratio

**Implementação:** `src/palacio/quant/newey_west.py`  
**Commit:** `93704a2`

## Problema

O DSR clássico de Bailey & López de Prado assume observações aproximadamente independentes ao usar \(\sqrt{T-1}\). Retornos financeiros frequentemente exibem autocorrelação positiva (estratégias de momentum, holding periods longos, etc.), o que **infla** o Sharpe clássico e, portanto, o DSR.

## Solução implementada

### 1. Newey-West (Bartlett kernel)

Estima a variância de longo prazo da média:

\[
\widehat{\mathrm{Var}}(\bar{r}) = \frac{1}{n}\left(\hat{\gamma}_0 + 2\sum_{k=1}^{L}w_k\hat{\gamma}_k\right), \quad w_k = 1 - \frac{k}{L+1}
\]

- **SR_HAC** = \(\bar{r} / \sqrt{\widehat{\mathrm{Var}}(\bar{r})}\)
- **T_eff** = \(\sigma^2_{\mathrm{cl\'assica}} / (n \cdot \widehat{\mathrm{Var}}(\bar{r}))\)

### 2. Correção de Lo (2002) — AR(1)

\[
\widehat{\mathrm{SR}}_{\mathrm{Lo}} = \widehat{\mathrm{SR}} \sqrt{\frac{1-\rho}{1+\rho}}
\]

## Uso

```python
from palacio.quant.newey_west import deflated_sharpe_newey_west
import numpy as np

# Série com autocorrelação
returns = np.random.normal(0.0005, 0.01, 1000)
returns = 0.3 * returns + 0.7 * np.roll(returns, 1)  # AR(1) artificial

result = deflated_sharpe_newey_west(
    returns=returns,
    n_trials=100,
    sr_variance=0.002,
)
print(f"DSR clássico aprox.: {result['dsr']:.3f}")
print(f"T bruto: {result['n_raw']}, T_eff: {result['n_eff']:.1f}")
print(f"SR clássico: {result['sr_classical']:.4f}, SR_HAC: {result['sr_hac']:.4f}")
```

## Interpretação

| Situação                  | Efeito no DSR                  |
|---------------------------|--------------------------------|
| Autocorrelação positiva  | T_eff < T → DSR menor (mais conservador) |
| Retornos aproximadamente iid | T_eff ≈ T → DSR quase inalterado |
| Autocorrelação negativa  | T_eff > T (raro em finanças) |

## Recomendação prática

Reporte **sempre** os dois valores:
- DSR clássico (transparência)
- DSR Newey-West (robustez)

Se a diferença for material (> 5 pontos percentuais), prefira o valor com ajuste e documente a autocorrelação observada.

## Limitações

- Bandwidth automático é heurístico; faça análise de sensibilidade em séries curtas.
- Não corrige dependência entre trials (isso continua sendo responsabilidade do N efetivo / clustering).
- Em amostras muito pequenas (T < 50), o estimador HAC pode ser instável.
