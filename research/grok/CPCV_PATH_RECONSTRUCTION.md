# Reconstrução Explícita de Caminhos CPCV

**Branch:** `grok/global-quant-research`  
**Commit base:** `2ac553d8fd791e997f5af84525a214741fb04dc5`

## Configurações validadas

| N | k | Splits C(N,k) | Caminhos φ = C(N-1, k-1) |
|---|---|---------------|---------------------------|
| 6 | 2 | 15 | 5 |
| 8 | 2 | 28 | 7 |
| 10 | 2 | 45 | 9 |
| 12 | 3 | 220 | 55 |

## Propriedades garantidas

- Cada caminho cobre todos os grupos exatamente uma vez.
- Ordem cronológica preservada.
- Purge e embargo aplicados nos splits originais.
- Parâmetros selecionados apenas no treino de cada split.
- Caminhos **não** são estatisticamente independentes (observam dados sobrepostos).

## Uso

```python
from palacio.backtest.cpcv_paths import reconstruct_paths, validate_paths

paths = reconstruct_paths(n_groups=6, n_test_groups=2)
print(validate_paths(paths, 6))
```

## Limitações

- A reconstrução atual é determinística e balanceada; em casos extremos pode exigir validação adicional.
- Não reconstrói a equidade contínua automaticamente (o caller deve concatenar os segmentos de teste com cuidado de custos).
