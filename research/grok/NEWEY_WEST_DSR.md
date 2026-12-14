# Ajustes de Autocorrelação para o Deflated Sharpe Ratio

**Implementação:** `src/palacio/quant/newey_west.py`  
**Commit:** `7ab6739`

## Problema

O DSR clássico de Bailey & López de Prado assume observações aproximadamente independentes ao usar \(\sqrt{T-1}\). Retornos financeiros frequentemente exibem autocorrelação positiva, o que infla o Sharpe clássico e, portanto, o DSR. Além disso, a anualização por \(\sqrt{q}\) só é válida sob iid.

## Soluções implementadas

### 1. Newey-West (HAC)

Estimador não-paramétrico da variância de longo prazo da média (kernel de Bartlett).

- **SR_HAC** = \(\bar{r} / \sqrt{\widehat{\mathrm{Var}}_{\mathrm{HAC}}(\bar{r})}\)
- **T_eff** = \(\sigma^2_{\mathrm{cl\'assica}} / (n \cdot \widehat{\mathrm{Var}}_{\mathrm{HAC}}(\bar{r}))\)

### 2. Lo (2002) — Fator completo η(q)

\[
\eta(q) = \frac{q}{\sqrt{q + 2\sum_{k=1}^{q-1}(q-k)\rho_k}}
\]

- Quando todas as autocorrelações são zero, \(\eta(q) = \sqrt{q}\).
- Suporta AR(1) explícito ou ACF empírica completa.
- Para q=1 (mesmo horizonte), aplica a correção simplificada \(\sqrt{(1-\rho)/(1+\rho)}\).

## Uso

```python
from palacio.quant.newey_west import lo_adjusted_sharpe, lo_eta_factor
import numpy as np

returns = np.random.normal(0.0005, 0.01, 1000)

# Anualização mensal → anual com AR(1)
result = lo_adjusted_sharpe(returns, q=12, use_ar1=True)
print(result["eta"], result["sr_adjusted"])

# Fator explícito
eta = lo_eta_factor(q=12, rho=0.3)
print(f"η(12 | ρ=0.3) = {eta:.4f}")  # < sqrt(12) ≈ 3.464
```

## Interpretação

| Situação                  | Efeito                          |
|---------------------------|---------------------------------|
| Autocorrelação positiva  | η(q) < √q → Sharpe anualizado menor |
| Retornos iid             | η(q) = √q                          |
| Autocorrelação negativa  | η(q) > √q → Sharpe anualizado maior |

## Recomendação prática

- Use **Lo η(q)** quando o objetivo principal for corrigir a anualização sob estrutura AR(1).
- Use **Newey-West** para inferência robusta quando a estrutura de dependência for desconhecida ou complexa.
- Reporte sempre o Sharpe clássico, o Lo e o HAC lado a lado.

## Limitações

- A estimativa de ρ em amostras curtas é ruidosa.
- O método não corrige dependência entre trials (responsabilidade do N efetivo).
- Bandwidth Newey-West é heurístico; faça análise de sensibilidade.
