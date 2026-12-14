# Deflated Sharpe Ratio — Documentação Completa

**Implementação:** `src/palacio/quant/deflated_sharpe.py`  
**Referência:** Bailey & López de Prado (2014)

## Hipóteses matemáticas

1. Trials são aproximadamente independentes (ou usar N efetivo).
2. Sharpes dos trials sob null ≈ N(0, V).
3. Retornos têm momentos finitos (skew e kurtosis estimáveis).
4. Todos os Sharpes são **período** (não anualizados).

## Convenção de anualização

Para converter Sharpe anualizado → período:

```python
sr_period = sr_annual / sqrt(periods_per_year)
```

Nunca misture unidades.

## Limitações

- Sensível ao número efetivo de trials.
- Autocorrelação nos retornos não é corrigida explicitamente (use Newey-West se necessário).
- Não substitui validação out-of-sample real.

## Critério de aprovação sugerido

DSR ≥ 0.95 **e** PBO ≤ 0.05 **e** CPCV mean return > 0 com embargo ≥ 1%.
