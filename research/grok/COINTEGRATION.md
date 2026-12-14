# Módulo de Cointegração (diagnóstico estatístico)

**Arquivo:** `src/palacio/quant/cointegration.py`  
**Commit:** `5f65c51`

## Status

Diagnóstico estatístico apenas. **Não** constitui evidência de retorno após custos.  
Fora do fluxo de decisões da simulação. Branch de pesquisa isolada.

## Engle-Granger

- Usa `statsmodels.tsa.stattools.coint` para estatística, p-valor e valores críticos.
- O p-valor do ADF convencional nos resíduos **não** é utilizado.
- H0: não há cointegração.

## Johansen

- Wrapper de `coint_johansen`.
- Expõe estatísticas de traço e de autovalor máximo.
- Resultado depende de `det_order` e `k_ar_diff`.

## Testes executados (`tests/test_cointegration.py`)

| Cenário | Resultado esperado | Observado |
|-----------|--------------------|-----------|
| Séries cointegradas | p < 0.05 | Conforme |
| Passeios aleatórios independentes | p tipicamente alto | Conforme (variabilidade finita) |
| Quebra no hedge ratio | Comportamento registrado | Conforme |
| Hedge ratio só no treino | Próximo do verdadeiro | Conforme |
| Johansen expõe trace/max-eig | Presente | Conforme |

## Out-of-sample e múltiplas comparações

- Selecionar pares e estimar hedge ratio **apenas no treino**.
- Avaliar estabilidade em janelas futuras separadamente.
- Registrar todos os pares testados.
- Aplicar controle de múltiplas comparações (ex.: Bonferroni ou FDR).
- Caminhos CPCV que compartilham dados são **dependentes**; não tratar como testes independentes.

## Quebra estrutural

Etapa separada (não implementada neste módulo). Testes com quebra (Zivot-Andrews, etc.) devem ser adicionados depois, se necessário.

## Limitações / revisão pendente

- Seleção de lags no Johansen é manual (documentar justificativa).
- Sem correção automática de múltiplas comparações no módulo (responsabilidade do chamador).
- Cointegração in-sample não garante estabilidade do hedge ratio out-of-sample.
