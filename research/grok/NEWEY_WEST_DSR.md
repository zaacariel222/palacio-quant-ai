# Ajustes de Autocorrelação para o Deflated Sharpe Ratio

**Implementação:** `src/palacio/quant/newey_west.py`  
**Revisão:** `ffa376b` (baseado em `93704a2` e `7ab6739`)

## Status

- **Lo η(q)**: estável. Para `q=1` preserva o Sharpe original.
- **Newey-West (SR_HAC + T_eff)**: **experimental**. Desativado por padrão. Sem calibração demonstrada da taxa de falsos positivos sob a hipótese nula.

## Unidades e componentes

| Componente | Símbolo | Unidade | Descrição |
|------------|---------|---------|-----------|
| Variância de longo prazo | Ω | Var(r_t) | Por observação |
| Variância da média | Ω / T | Var(μ̂) | Da média amostral |
| Variância amostral | σ² | Var(r_t) | ddof=1 |
| Sharpe | SR | período da série | Salvo agregação explícita (q) |

**T_eff** = σ² / Ω. Pode exceder T sob autocorrelação negativa (quando Ω < σ²).

## Lo (2002) — η(q)

\[
\eta(q) = \frac{q}{\sqrt{q + 2\sum_{k=1}^{q-1}(q-k)\rho_k}}
\]

- `lo_eta_factor(q=1)` retorna sempre 1.0.
- `lo_adjusted_sharpe(..., q=1)` preserva o Sharpe original.
- Fator assintótico AR(1) `sqrt((1-ρ)/(1+ρ))` está em função separada: `lo_ar1_asymptotic_factor`.

## Newey-West (experimental)

`deflated_sharpe_newey_west(..., use_hac_sr=False, use_effective_n=False)` por padrão.

A combinação SR_HAC + T_eff deve ser usada apenas em análise de sensibilidade. O benchmark de seleção (SR0) deve estar na mesma escala do Sharpe observado.

## Uso recomendado

```python
from palacio.quant.newey_west import lo_adjusted_sharpe, lo_eta_factor, deflated_sharpe_newey_west

# Correção de anualização (estável)
result = lo_adjusted_sharpe(returns, q=12)

# DSR clássico (recomendado)
classical = deflated_sharpe_newey_west(returns, n_trials=100, sr_variance=0.002)

# Experimental (desativado por padrão)
exp = deflated_sharpe_newey_west(
    returns, n_trials=100, sr_variance=0.002,
    use_hac_sr=True, use_effective_n=True
)
assert exp["experimental"] is True
```

## CPCV / PBO

PBO/CSCV permanece separado. Quando a métrica for aplicada a caminhos CPCV:
- os caminhos compartilham dados (não são independentes);
- valide continuidade temporal antes de calcular autocovariâncias.

## Limitações

- Sem calibração completa de falsos positivos para a combinação experimental.
- Estimativa de ρ em amostras curtas é ruidosa.
- Bandwidth Newey-West é heurístico.
- Tudo em simulação; não há dados reais nesta revisão.
