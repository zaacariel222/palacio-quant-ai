# Guia de Integração para Claude Code

## O que foi entregue

1. **Purged K-Fold** + análise de embargo
2. **CPCV** com reconstrução de caminhos
3. **Deflated Sharpe Ratio** + PSR
4. **PBO via CSCV**
5. Contratos de painel e documentação

## Como usar

```python
from palacio.backtest import cpcv_backtest, CPCVConfig
from palacio.backtest.cpcv_paths import reconstruct_paths
from palacio.quant import deflated_sharpe_ratio, probability_of_backtest_overfitting
```

## Restrições

- Não altere a `main`.
- Não aprove estratégias automaticamente.
- Preserve resultados negativos.
- Use apenas dados de simulação.

## Próximos passos sugeridos

1. Escrever testes em `tests/test_validation.py`.
2. Rodar CPCV + DSR + PBO nos 175 configs da Fase 06.2.
3. Publicar o painel de validação no frontend.
