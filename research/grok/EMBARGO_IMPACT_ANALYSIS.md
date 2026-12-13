# Análise de Impacto do Embargo no Purged K-Fold

**Branch:** `grok/global-quant-research`  
**Data:** 2026-12-13  
**Autor:** Grok (Diretor de Pesquisa Quantitativa)

## 1. Objetivo

Quantificar o efeito de diferentes valores de `embargo_pct` sobre:
- Tamanho efetivo do conjunto de treino
- Risco residual de leakage por autocorrelação
- Estabilidade das métricas de validação
- Trade-off entre rigor estatístico e perda de dados

## 2. Fundamentação Teórica

Segundo López de Prado (*Advances in Financial Machine Learning*, Cap. 7):

- **Purge** remove labels cujos intervalos temporais se sobrepõem ao teste.
- **Embargo** adiciona um buffer *após* o teste para mitigar autocorrelação residual nas features.
- O valor frequentemente ilustrado é **1%** do tamanho total da amostra.
- Não existe um valor único ótimo: deve ser calibrado à meia-vida das features e ao horizonte do label.

### Regras de bolso da literatura

| Fonte | Recomendação | Observação |
|-------|---------------|-----------|
| López de Prado | ~1% da amostra | Ilustração, não teorema |
| Arithmion / prática | ≥ 2τ (meia-vida do sinal) | Conservador |
| Quant Insti / outros | 1–5% | Depende do horizonte |
| Erro comum | 0% | Deixa leakage por serial correlation |

## 3. Impacto Quantitativo no Tamanho do Treino

Assumindo `n_samples = 10_000`, `n_splits = 5` (fold de teste ≈ 2_000 barras):

| embargo_pct | Barras de embargo | % do treino removido (aprox.) | Treino restante (médio) |
|-------------|-------------------|-------------------------------|---------------------------|
| 0.00 | 0 | ~20% (só o fold de teste) | ~8_000 |
| 0.005 | 50 | ~20.5% | ~7_950 |
| 0.01 | 100 | ~21% | ~7_900 |
| 0.02 | 200 | ~22% | ~7_800 |
| 0.05 | 500 | ~25% | ~7_500 |
| 0.10 | 1_000 | ~30% | ~7_000 |

**Conclusão:** o custo de um embargo de 1–2% é pequeno em relação ao benefício de reduzir leakage.

## 4. Análise de Sensibilidade (Protocolo)

### 4.1 Métricas a observar

1. **Mean Return %** e **Std** entre folds
2. **Positive Folds Ratio**
3. **Diferença vs. embargo = 0** (proxy de leakage residual)
4. **Tamanho médio do treino**

### 4.2 Procedimento recomendado

```python
from palacio.backtest import purged_kfold_backtest, summary_purged_kfold, sma_cross, Costs

embargos = [0.0, 0.005, 0.01, 0.02, 0.05]
summaries = {}

for e in embargos:
    results = purged_kfold_backtest(
        candles=candles,
        strategy_factory=sma_cross,
        param_grid=[{"fast": 10, "slow": 30}, {"fast": 20, "slow": 50}, {"fast": 50, "slow": 200}],
        interval="1h",
        n_splits=5,
        embargo_pct=e,
        purge_pct=0.0,
        costs=Costs(),
    )
    summaries[e] = summary_purged_kfold(results)

for e, s in summaries.items():
    print(f"embargo={e:.3f} → mean={s['mean_return_pct']:.2f}%  std={s['std_return_pct']:.2f}  pos={s['positive_folds']}/{s['n_folds']}")
```

### 4.3 Interpretação esperada

- Se o mean return **cai significativamente** ao aumentar o embargo de 0 → 1%, há evidência de leakage residual.
- Se estabiliza entre 1% e 2%, o valor de 1% é adequado.
- Queda excessiva além de 5% indica perda de poder estatístico (poucos dados de treino).

## 5. Recomendações para o Palácio Quant AI

| Parâmetro | Valor recomendado | Justificativa | Prioridade |
|------------|-------------------|---------------|------------|
| `embargo_pct` | 0.01 (1%) | Padrão de Prado + custo baixo | Alta |
| Sensibilidade | Testar 0.005 / 0.01 / 0.02 | Documentar estabilidade | Média |
| `purge_pct` | ≥ horizonte do label | Ex.: 24 barras se horizonte = 24 | Alta |
| Relatório | Sempre registrar embargo usado | Reprodutibilidade | Alta |

### Critério de aprovação

Uma estratégia só pode ser considerada candidata se:
1. O mean return no Purged K-Fold com `embargo_pct ≥ 0.01` for positivo **e**
2. A diferença entre `embargo=0` e `embargo=0.01` for < 20% do valor absoluto (baixa sensibilidade a leakage residual).

## 6. Limitações

- O embargo percentual assume observações uniformemente espaçadas. Em dados irregulares, preferir embargo em tempo absoluto.
- Não substitui análise de autocorrelação das features específicas.
- CPCV (Combinatorial Purged CV) oferece distribuição mais robusta, mas é mais custoso computacionalmente.

## 7. Próximos Passos

1. Executar a sensibilidade acima em dados reais de BTCUSDT/ETHUSDT 1h.
2. Registrar resultados em `GROK_SCIENTIFIC_VALIDATION.md`.
3. Definir embargo default no pipeline de pesquisa experimental.

---

**Evidência:** López de Prado (2018), Cap. 7; literatura secundária de 2020–2026.  
**Benefício esperado:** Redução de falsos positivos por leakage.  
**Custo estimado:** Negligível (apenas tempo de computação).  
**Dificuldade:** Baixa.
