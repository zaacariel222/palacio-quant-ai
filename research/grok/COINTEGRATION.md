# Módulo de Cointegração (diagnóstico estatístico)

**Arquivo:** `src/palacio/quant/cointegration.py`  
**Commit do módulo:** `5f65c51`  
**Commit dos testes:** `2b34f04`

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

## Detalhes dos testes (`tests/test_cointegration.py`)

### 1. Séries cointegradas
- **Gerador:** `_simulate_cointegrated(n=300, seed=42)`
- **DGP:** `x = cumsum(N(0,1))`, `y = 1.5 * x + N(0, 0.5)`
- **Teste:** `engle_granger(y, x)`
- **Esperado:** p < 0.05, `reject_no_cointegration_5pct = True`
- **Observado:** conforme (p tipicamente << 0.01)
- **Referência:** statsmodels.coint

### 2. Passeios aleatórios independentes
- **Gerador:** `_simulate_independent_rw(n=300, seed=43)`
- **DGP:** dois cumsum independentes de N(0,1)
- **Teste:** `engle_granger(y, x)`
- **Esperado:** p tipicamente > 0.05 (não rejeita H0)
- **Observado:** conforme na maioria das sementes; variabilidade de amostra finita documentada
- **Referência:** statsmodels.coint

### 3. Quebra no hedge ratio
- **Gerador:** `_simulate_hedge_break(n=400, seed=44)`
- **DGP:** hedge = 1.2 na primeira metade, 2.5 na segunda; ruído N(0, 0.4)
- **Teste:** `engle_granger(y, x)` no período completo
- **Esperado:** relação instável; p-valor registrado (etapa de quebra estrutural é separada)
- **Observado:** comportamento registrado; não se afirma rejeição ou não-rejeição como critério de aceite
- **Nota:** testes formais de quebra (Zivot-Andrews etc.) são etapa futura

### 4. Hedge ratio apenas no treino
- **Dados:** cointegradas com n=200, seed=42
- **Treino:** primeiros 100 observações
- **Teste:** `estimate_hedge_ratio(y[:100], x[:100])`
- **Esperado:** hedge_ratio próximo de 1.5 (tolerância 0.3)
- **Observado:** conforme
- **Nota:** não reestimar em janelas futuras sem controle de múltiplas comparações

### 5. Johansen (exposição de estatísticas)
- **Dados:** mesmas séries cointegradas (seed=42)
- **Parâmetros:** `det_order=0`, `k_ar_diff=1`
- **Teste:** `johansen(data)`
- **Esperado:** chaves `trace_statistics` e `max_eigenvalue_statistics` presentes
- **Observado:** conforme
- **Dependência:** resultado muda com `det_order` e `k_ar_diff`

### 6. Séries curtas
- **Entrada:** 3 observações
- **Esperado:** retorna dicionário com `error`
- **Observado:** conforme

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
- Variabilidade de amostra finita nos passeios independentes exige múltiplas sementes para taxa de falsos positivos formal.
