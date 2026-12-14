# Contrato do Painel de Validação Científica

Contrato sugerido para o frontend apresentar os resultados da Fase 07.1.

```json
{
  "cpcv": {
    "n_groups": 6,
    "n_test_groups": 2,
    "n_splits": 15,
    "n_paths": 5,
    "mean_return_pct": 0.0,
    "std_return_pct": 0.0,
    "positive_ratio": 0.0,
    "paths": []
  },
  "dsr": {
    "value": 0.0,
    "sr0": 0.0,
    "psr_vs_zero": 0.0,
    "n_trials": 0,
    "n_obs": 0
  },
  "psr": 0.0,
  "pbo": {
    "value": 0.0,
    "n_combinations": 0,
    "mean_logit": 0.0
  },
  "conventional": {
    "sharpe": null,
    "max_drawdown_pct": null,
    "net_return_pct": null,
    "costs_pct_of_gross": null
  },
  "metadata": {
    "n_experiments": 0,
    "embargo_pct": 0.01,
    "limitations": [
      "Caminhos CPCV não são independentes",
      "DSR assume trials aproximadamente independentes",
      "PBO é diagnóstico da seleção, não da estratégia isolada"
    ]
  }
}
```
