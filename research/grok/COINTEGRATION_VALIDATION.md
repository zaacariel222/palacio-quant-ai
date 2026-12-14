# Validação final do módulo de cointegração

**Referência:** commit `b238e66`  
**Branch:** `grok/global-quant-research`  
**Data da execução:** 2026-12-14

## Ambiente

```
Python 3.10.21
numpy 2.2.6
statsmodels 0.15.0
scipy 1.15.3
pytest 9.2.0
```

## Comando executado

```bash
PYTHONPATH=src python3 -m pytest tests/test_cointegration.py -v --tb=short
```

## Saída completa

```
============================= test session starts ==============================
platform linux -- Python 3.10.21, pytest-9.2.0, pluggy-1.7.0
collected 6 items

tests/test_cointegration.py::test_engle_granger_cointegrated PASSED      [ 16%]
tests/test_cointegration.py::test_engle_granger_independent_rw PASSED    [ 33%]
tests/test_cointegration.py::test_engle_granger_hedge_break PASSED       [ 50%]
tests/test_cointegration.py::test_hedge_ratio_train_only PASSED          [ 66%]
tests/test_cointegration.py::test_johansen_exposes_trace_and_maxeig PASSED [ 83%]
tests/test_cointegration.py::test_short_series_handled PASSED            [100%]

============================== 6 passed in 1.32s ===============================
```

**Totais:** 6 aprovados, 0 reprovados, 0 pulados.

## Taxa de falsos positivos (passeios aleatórios independentes)

- Sementes: 0 a 99 (100 repetições)
- n = 300 por série
- Nível de significância: 0.05
- Rejeições: **5/100 = 5.00%**
- p-valor médio: 0.5050
- p-valor mediano: 0.5374

A taxa observada coincide com o nível nominal. O exemplo isolado (seed=43) no teste de regressão não substitui esta repetição.

## Quebra de hedge ratio (treino vs futuro)

Semente 44, n=400, quebra na observação 200.

| Janela | Hedge verdadeiro | Hedge estimado |
|--------|------------------|----------------|
| Treino (0:200) | 1.2 | 1.2012 |
| Futuro (200:400) | 2.5 | 2.5069 |

Diferença absoluta entre hedge do treino e hedge da janela futura: **1.3057**.

**Condição verificada pelo teste automatizado:**
- `test_hedge_ratio_train_only` verifica `|hedge_treino - 1.5| < 0.3` em dados cointegrados **sem quebra**.
- No cenário de quebra, o teste apenas confirma que o resultado é um dicionário válido com p-valor (não afirma rejeição ou não-rejeição).

## Limitações

- Diagnóstico estatístico apenas; não constitui evidência de retorno após custos.
- Seleção de lags no Johansen é manual.
- Controle de múltiplas comparações é responsabilidade do chamador.
- Caminhos CPCV que compartilham dados são dependentes.
- Testes de quebra estrutural formal (Zivot-Andrews etc.) são etapa separada.
- Módulo permanece no laboratório, fora do fluxo de ordens.
- Main preservada.

## Hash final

Commit de referência da documentação de status: `b238e66`.  
Esta validação fecha o ciclo do módulo de cointegração na branch de pesquisa.
