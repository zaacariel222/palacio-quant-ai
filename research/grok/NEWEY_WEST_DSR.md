# Ajuste Newey-West para o Deflated Sharpe Ratio

**Implementação:** `src/palacio/quant/newey_west.py`  
**Commit:** `0953f2d`

## Por que ajustar?

O DSR clássico assume observações aproximadamente independentes ao usar \(\sqrt{T-1}\).  
Retornos financeiros frequentemente têm autocorrelação positiva, o que **infla** o Sharpe e o DSR.

## Dois métodos implementados

### 1. Correção de Lo (2002) — AR(1)

```python
from palacio.quant.newey_west import lo_ar1_correction

result = lo_ar1_correction(returns)
print(result["sr_corrected"])  # SR * sqrt((1-ρ)/(1+ρ))
```

Simples e rápido. Adequado quando a dependência é predominantemente de lag 1.

### 2. Newey-West (HAC) — número efetivo de observações

```python
from palacio.quant.newey_west import deflated_sharpe_newey_west

result = deflated_sharpe_newey_west(
    returns=returns,
    n_trials=100,
    sr_variance=0.002,
)
print(result["dsr"], result["n_eff"])
```

Usa a variância de longo prazo da média (kernel de Bartlett) para estimar \(T_{eff}\) e substitui \(T\) no DSR.

## Bandwidth

Padrão: \(L = \lfloor 4 \cdot (n/100)^{2/9} \rfloor\) (regra de Newey-West).

## Interpretação

| Situação | Efeito no DSR |
|-----------|---------------|
| Autocorrelação positiva | \(T_{eff} < T\) → DSR menor (mais conservador) |
| Retornos iid | \(T_{eff} \approx T\) → DSR quase inalterado |
| Autocorrelação negativa | \(T_{eff} > T\) (raro em finanças) |

## Limitações

- O método de \(T_{eff}\) é uma aproximação prática, não a solução analítica completa de Ledoit-Wolf.
- Não corrige a dependência entre trials (isso continua sendo responsabilidade do N efetivo).
- Bandwidth muito alto pode tornar a estimativa instável em amostras pequenas.

## Recomendação

Para relatórios finais, reporte **ambos** o DSR clássico e o DSR-Newey-West.  
Se a diferença for material (>5 pontos percentuais), prefira o valor com ajuste.
