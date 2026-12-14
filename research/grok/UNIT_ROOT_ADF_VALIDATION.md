# Validação dos testes de raiz unitária ADF

**Arquivo:** `src/palacio/quant/unit_root.py`  
**Branch:** `grok/global-quant-research`  
**Data:** 2026-12-14

## Ambiente

```
Python 3.10.21
numpy 2.2.6
statsmodels 0.15.0
scipy 1.15.3
pytest 9.2.0
```

## Comando

```bash
PYTHONPATH=src python3 -m pytest tests/test_unit_root.py -v --tb=short
```

## Resultado dos testes unitários

```
5 passed in 0.96s
```

| Teste | Status |
|-------|--------|
| test_adf_rejects_stationary | PASSED |
| test_adf_fails_to_reject_random_walk | PASSED |
| test_kpss_stationary | PASSED |
| test_stationarity_summary_white_noise | PASSED |
| test_short_series_handled | PASSED |

**Totais:** 5 aprovados, 0 reprovados, 0 pulados.

## Tamanho e poder do ADF (100 sementes, n=200, α=0.05)

| DGP | H0 verdadeira? | Rejeições | Taxa |
|-----|----------------|-----------|------|
| Random walk | Sim | 5/100 | 5.0% |
| Ruído branco | Não | 100/100 | 100% |
| AR(1) ρ=0.8 | Não | 100/100 | 100% |

- Tamanho (size) nominal de 5% observado no random walk.
- Poder alto em processos estacionários com n=200.

## Interpretação

- **H0:** raiz unitária (série não-estacionária).
- **Rejeitar H0 (p < 0.05):** evidência de estacionariedade.
- Referência: `statsmodels.tsa.stattools.adfuller`.
- Valores críticos de MacKinnon incluídos no retorno.

## Limitações

- Warning de depreciação futura do retorno de tupla em statsmodels (usar `result_object=True` em versões futuras).
- p-valores de KPSS podem ser truncados em [0.01, 0.1].
- Phillips-Perron no módulo é aproximação leve.
- Simulação apenas; não altera PBO/CSCV.
- Módulo no laboratório, fora do fluxo de ordens.
- Main preservada.
