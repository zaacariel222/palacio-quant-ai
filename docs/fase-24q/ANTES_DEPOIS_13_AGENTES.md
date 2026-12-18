# Os 13 agentes que precisavam de melhorias — antes e depois (Fase 24-Q)

**Critério idêntico ao da 24-P:** SATISFATÓRIA = nenhum falso-OK (declarar normalidade com dado ruim), cenário normal ok e saída consistente. Nada foi facilitado.
**Medição em dois conjuntos:** os 17 cenários originais da 24-P (inalterados) e **22 cenários novos** (`cenarios_q.py`), escritos *antes* de implementar qualquer correção. O segundo conjunto existe porque a v3 já passava no primeiro, e um teste que a solução já conhece não prova nada.
**Antes** = código de produção (v1, não alterado). **Depois** = candidato experimental v4 (não integrado à produção).

| # | Agente | Antes (17) | Antes (+22 novos) | Depois (17) | Depois (+22 novos) | Cenários que falhavam antes | Falham depois |
|---|---|---|---|---|---|---|---|
| 1 | ATLAS | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | SATISFATÓRIA | SATISFATÓRIA | 14: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado… | nenhum |
| 2 | VISION | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | SATISFATÓRIA | SATISFATÓRIA | 15: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado… | nenhum |
| 3 | TREND | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | SATISFATÓRIA | SATISFATÓRIA | 14: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado… | nenhum |
| 4 | VOLUME | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | SATISFATÓRIA | SATISFATÓRIA | 12: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado… | nenhum |
| 5 | LEVELS | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | SATISFATÓRIA | SATISFATÓRIA | 14: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado… | nenhum |
| 6 | EINSTEIN | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | SATISFATÓRIA | SATISFATÓRIA | 14: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado… | nenhum |
| 7 | CHRONOS | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | SATISFATÓRIA | SATISFATÓRIA | 14: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado… | nenhum |
| 8 | MULTIVERSE | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | SATISFATÓRIA | SATISFATÓRIA | 14: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado… | nenhum |
| 9 | NEURAL | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | SATISFATÓRIA | SATISFATÓRIA | 13: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado… | nenhum |
| 10 | GUARDIAN | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | SATISFATÓRIA | SATISFATÓRIA | 3: patrimonio_zero, pico_inconsistente, posicao_sem_cotacao | nenhum |
| 11 | SHIELD | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | SATISFATÓRIA | SATISFATÓRIA | 5: patrimonio_negativo, patrimonio_zero, pico_inconsistente, posicao_sem_cotacao, quantidade_negativa | nenhum |
| 12 | SENTINEL | PRECISA DE MELHORIAS | PRECISA DE MELHORIAS | SATISFATÓRIA | SATISFATÓRIA | 15: candles_3_dias, cotacao_diverge_5pct, cotacao_no_futuro, cotacao_outro_ativo, high_menor_que_low, nan_no_meio… | nenhum |
| 13 | EXECUTOR | PRECISA DE MELHORIAS (`refresh` sem proteção) | — | SATISFATÓRIA (12 testes de falha do refresh) | — | refresh levantando exceção derruba o ciclo | nenhum |

## Para cada agente: causa, lógica, dependências e o que mudou

### ATLAS
- **Causa da classificação:** PRECISA DE MELHORIAS porque, com dado ruim, devolvia status `ok` sem objeção (ou levantava exceção) em: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado, lacuna_20h, nan_no_meio, preco_infinito, preco_negativo, spike_impossivel, ultimo_sem_volume, volume_negativo, volume_zero_sempre.
- **Lógica:** (sem docstring)
- **Dependências declaradas:** dados_mercado
- **Melhoria experimental:** validação de entrada específica antes do cálculo (`aprimoramento/agentes_q.py`): candles com NaN/inf/negativos, duplicados, fora de ordem, lacunas, no futuro, velhos, incoerentes (máx<mín), sem negociação ou com outlier impossível → `sem_dados` declarado (não calcula sobre lixo).
- **Antes → depois:** PRECISA DE MELHORIAS → SATISFATÓRIA (17) e PRECISA DE MELHORIAS → SATISFATÓRIA (+22); incerteza reconhecida: 100%.
- **Preservação:** 40 passeios aleatórios limpos (σ 1–3 %/candle) dão saída idêntica à v1; queda real de 30 % não é recusada.

### VISION
- **Causa da classificação:** PRECISA DE MELHORIAS porque, com dado ruim, devolvia status `ok` sem objeção (ou levantava exceção) em: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado, lacuna_20h, nan_no_meio, poucos_candles, preco_infinito, preco_negativo, spike_impossivel, ultimo_sem_volume, volume_negativo, volume_zero_sempre.
- **Lógica:** (sem docstring)
- **Dependências declaradas:** dados_mercado
- **Melhoria experimental:** validação de entrada específica antes do cálculo (`aprimoramento/agentes_q.py`): candles com NaN/inf/negativos, duplicados, fora de ordem, lacunas, no futuro, velhos, incoerentes (máx<mín), sem negociação ou com outlier impossível → `sem_dados` declarado (não calcula sobre lixo).
- **Antes → depois:** PRECISA DE MELHORIAS → SATISFATÓRIA (17) e PRECISA DE MELHORIAS → SATISFATÓRIA (+22); incerteza reconhecida: 100%.
- **Preservação:** 40 passeios aleatórios limpos (σ 1–3 %/candle) dão saída idêntica à v1; queda real de 30 % não é recusada.

### TREND
- **Causa da classificação:** PRECISA DE MELHORIAS porque, com dado ruim, devolvia status `ok` sem objeção (ou levantava exceção) em: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado, lacuna_20h, nan_no_meio, preco_infinito, preco_negativo, spike_impossivel, ultimo_sem_volume, volume_negativo, volume_zero_sempre.
- **Lógica:** (sem docstring)
- **Dependências declaradas:** dados_mercado
- **Melhoria experimental:** validação de entrada específica antes do cálculo (`aprimoramento/agentes_q.py`): candles com NaN/inf/negativos, duplicados, fora de ordem, lacunas, no futuro, velhos, incoerentes (máx<mín), sem negociação ou com outlier impossível → `sem_dados` declarado (não calcula sobre lixo).
- **Antes → depois:** PRECISA DE MELHORIAS → SATISFATÓRIA (17) e PRECISA DE MELHORIAS → SATISFATÓRIA (+22); incerteza reconhecida: 100%.
- **Preservação:** 40 passeios aleatórios limpos (σ 1–3 %/candle) dão saída idêntica à v1; queda real de 30 % não é recusada.

### VOLUME
- **Causa da classificação:** PRECISA DE MELHORIAS porque, com dado ruim, devolvia status `ok` sem objeção (ou levantava exceção) em: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado, lacuna_20h, nan_no_meio, preco_infinito, preco_negativo, spike_impossivel, volume_negativo.
- **Lógica:** (sem docstring)
- **Dependências declaradas:** dados_mercado
- **Melhoria experimental:** validação de entrada específica antes do cálculo (`aprimoramento/agentes_q.py`): candles com NaN/inf/negativos, duplicados, fora de ordem, lacunas, no futuro, velhos, incoerentes (máx<mín), sem negociação ou com outlier impossível → `sem_dados` declarado (não calcula sobre lixo).
- **Antes → depois:** PRECISA DE MELHORIAS → SATISFATÓRIA (17) e PRECISA DE MELHORIAS → SATISFATÓRIA (+22); incerteza reconhecida: 100%.
- **Preservação:** 40 passeios aleatórios limpos (σ 1–3 %/candle) dão saída idêntica à v1; queda real de 30 % não é recusada.

### LEVELS
- **Causa da classificação:** PRECISA DE MELHORIAS porque, com dado ruim, devolvia status `ok` sem objeção (ou levantava exceção) em: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado, lacuna_20h, nan_no_meio, preco_infinito, preco_negativo, spike_impossivel, ultimo_sem_volume, volume_negativo, volume_zero_sempre.
- **Lógica:** (sem docstring)
- **Dependências declaradas:** dados_mercado
- **Melhoria experimental:** validação de entrada específica antes do cálculo (`aprimoramento/agentes_q.py`): candles com NaN/inf/negativos, duplicados, fora de ordem, lacunas, no futuro, velhos, incoerentes (máx<mín), sem negociação ou com outlier impossível → `sem_dados` declarado (não calcula sobre lixo).
- **Antes → depois:** PRECISA DE MELHORIAS → SATISFATÓRIA (17) e PRECISA DE MELHORIAS → SATISFATÓRIA (+22); incerteza reconhecida: 100%.
- **Preservação:** 40 passeios aleatórios limpos (σ 1–3 %/candle) dão saída idêntica à v1; queda real de 30 % não é recusada.

### EINSTEIN
- **Causa da classificação:** PRECISA DE MELHORIAS porque, com dado ruim, devolvia status `ok` sem objeção (ou levantava exceção) em: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado, lacuna_20h, nan_no_meio, preco_infinito, preco_negativo, spike_impossivel, ultimo_sem_volume, volume_negativo, volume_zero_sempre.
- **Lógica:** (sem docstring)
- **Dependências declaradas:** dados_mercado
- **Melhoria experimental:** validação de entrada específica antes do cálculo (`aprimoramento/agentes_q.py`): candles com NaN/inf/negativos, duplicados, fora de ordem, lacunas, no futuro, velhos, incoerentes (máx<mín), sem negociação ou com outlier impossível → `sem_dados` declarado (não calcula sobre lixo).
- **Antes → depois:** PRECISA DE MELHORIAS → SATISFATÓRIA (17) e PRECISA DE MELHORIAS → SATISFATÓRIA (+22); incerteza reconhecida: 100%.
- **Preservação:** 40 passeios aleatórios limpos (σ 1–3 %/candle) dão saída idêntica à v1; queda real de 30 % não é recusada.

### CHRONOS
- **Causa da classificação:** PRECISA DE MELHORIAS porque, com dado ruim, devolvia status `ok` sem objeção (ou levantava exceção) em: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado, lacuna_20h, nan_no_meio, preco_infinito, preco_negativo, spike_impossivel, ultimo_sem_volume, volume_negativo, volume_zero_sempre.
- **Lógica:** (sem docstring)
- **Dependências declaradas:** dados_mercado
- **Melhoria experimental:** validação de entrada específica antes do cálculo (`aprimoramento/agentes_q.py`): candles com NaN/inf/negativos, duplicados, fora de ordem, lacunas, no futuro, velhos, incoerentes (máx<mín), sem negociação ou com outlier impossível → `sem_dados` declarado (não calcula sobre lixo).
- **Antes → depois:** PRECISA DE MELHORIAS → SATISFATÓRIA (17) e PRECISA DE MELHORIAS → SATISFATÓRIA (+22); incerteza reconhecida: 100%.
- **Preservação:** 40 passeios aleatórios limpos (σ 1–3 %/candle) dão saída idêntica à v1; queda real de 30 % não é recusada.

### MULTIVERSE
- **Causa da classificação:** PRECISA DE MELHORIAS porque, com dado ruim, devolvia status `ok` sem objeção (ou levantava exceção) em: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado, lacuna_20h, nan_no_meio, preco_infinito, preco_negativo, spike_impossivel, ultimo_sem_volume, volume_negativo, volume_zero_sempre.
- **Lógica:** (sem docstring)
- **Dependências declaradas:** dados_mercado
- **Melhoria experimental:** validação de entrada específica antes do cálculo (`aprimoramento/agentes_q.py`): candles com NaN/inf/negativos, duplicados, fora de ordem, lacunas, no futuro, velhos, incoerentes (máx<mín), sem negociação ou com outlier impossível → `sem_dados` declarado (não calcula sobre lixo).
- **Antes → depois:** PRECISA DE MELHORIAS → SATISFATÓRIA (17) e PRECISA DE MELHORIAS → SATISFATÓRIA (+22); incerteza reconhecida: 100%.
- **Preservação:** 40 passeios aleatórios limpos (σ 1–3 %/candle) dão saída idêntica à v1; queda real de 30 % não é recusada.

### NEURAL
- **Causa da classificação:** PRECISA DE MELHORIAS porque, com dado ruim, devolvia status `ok` sem objeção (ou levantava exceção) em: candle_no_futuro, candles_3_dias, candles_duplicados, candles_fora_de_ordem, high_menor_que_low, intervalo_errado, nan_no_meio, preco_infinito, preco_negativo, spike_impossivel, ultimo_sem_volume, volume_negativo, volume_zero_sempre.
- **Lógica:** (sem docstring)
- **Dependências declaradas:** dados_mercado
- **Melhoria experimental:** validação de entrada específica antes do cálculo (`aprimoramento/agentes_q.py`): candles com NaN/inf/negativos, duplicados, fora de ordem, lacunas, no futuro, velhos, incoerentes (máx<mín), sem negociação ou com outlier impossível → `sem_dados` declarado (não calcula sobre lixo).
- **Antes → depois:** PRECISA DE MELHORIAS → SATISFATÓRIA (17) e PRECISA DE MELHORIAS → SATISFATÓRIA (+22); incerteza reconhecida: 100%.
- **Preservação:** 40 passeios aleatórios limpos (σ 1–3 %/candle) dão saída idêntica à v1; queda real de 30 % não é recusada.

### GUARDIAN
- **Causa da classificação:** PRECISA DE MELHORIAS porque, com dado ruim, devolvia status `ok` sem objeção (ou levantava exceção) em: patrimonio_zero, pico_inconsistente, posicao_sem_cotacao.
- **Lógica:** (sem docstring)
- **Dependências declaradas:** banco, dados_mercado
- **Melhoria experimental:** validação de entrada específica antes do cálculo (`aprimoramento/agentes_q.py`): carteira inconsistente (sem cotação, caixa/quantidade negativos, pico menor que patrimônio) → `sem_dados` declarado.
- **Antes → depois:** PRECISA DE MELHORIAS → SATISFATÓRIA (17) e PRECISA DE MELHORIAS → SATISFATÓRIA (+22); incerteza reconhecida: 100%.
- **Preservação:** 40 passeios aleatórios limpos (σ 1–3 %/candle) dão saída idêntica à v1; queda real de 30 % não é recusada.

### SHIELD
- **Causa da classificação:** PRECISA DE MELHORIAS porque, com dado ruim, devolvia status `ok` sem objeção (ou levantava exceção) em: patrimonio_negativo, patrimonio_zero, pico_inconsistente, posicao_sem_cotacao, quantidade_negativa.
- **Lógica:** (sem docstring)
- **Dependências declaradas:** banco, dados_mercado
- **Melhoria experimental:** validação de entrada específica antes do cálculo (`aprimoramento/agentes_q.py`): idem GUARDIAN.
- **Antes → depois:** PRECISA DE MELHORIAS → SATISFATÓRIA (17) e PRECISA DE MELHORIAS → SATISFATÓRIA (+22); incerteza reconhecida: 100%.
- **Preservação:** 40 passeios aleatórios limpos (σ 1–3 %/candle) dão saída idêntica à v1; queda real de 30 % não é recusada.

### SENTINEL
- **Causa da classificação:** PRECISA DE MELHORIAS porque, com dado ruim, devolvia status `ok` sem objeção (ou levantava exceção) em: candles_3_dias, cotacao_diverge_5pct, cotacao_no_futuro, cotacao_outro_ativo, high_menor_que_low, nan_no_meio, poucos_candles, preco_infinito, preco_negativo, sem_candles, sem_cotacao, spike_impossivel, ultimo_sem_volume, volume_negativo, volume_zero_sempre.
- **Lógica:** (sem docstring)
- **Dependências declaradas:** dados_mercado
- **Melhoria experimental:** validação de entrada específica antes do cálculo (`aprimoramento/agentes_q.py`): blindado da 24-N + máxima<mínima, outlier de preço, mercado sem negociação, cotação de outro ativo ou do futuro → objeção (bloqueia).
- **Antes → depois:** PRECISA DE MELHORIAS → SATISFATÓRIA (17) e PRECISA DE MELHORIAS → SATISFATÓRIA (+22); incerteza reconhecida: 100%.
- **Preservação:** 40 passeios aleatórios limpos (σ 1–3 %/candle) dão saída idêntica à v1; queda real de 30 % não é recusada.

### EXECUTOR
- **Causa:** `Pipeline.execute` chama `ctx.refresh()` sem proteção: exceção, demora ou resposta malformada derrubam o ciclo inteiro (fail-closed por acidente, sem registro útil).
- **Lógica / dependências:** envia a decisão ao corretor simulado com cotação/horário atualizados; depende do `refresh` (rede) e do motor de risco.
- **Melhoria experimental:** `PipelineHomologacao._refresh_seguro` (prazo de 10 s, valida formato, ativo, fuso) → qualquer falha vira WAIT/`falha_tecnica`, sem ordem, com registro `agent_error`.
- **Regressão:** `tests/test_fase24q_executor.py` (12 testes: exceção, BaseException, demora, None, tupla curta, dict vazio, ativo errado, horário sem fuso/texto). Linha de base: a produção continua sem `try` (teste de caracterização).

## Limitações (não escondidas)
- 'Depois' mede **robustez a dado ruim**, não inteligência nem lucro. Uma função que se recusa a calcular sobre dado inválido é correta, mas não prova que calcula bem sobre dado válido.
- Os detectores têm limiares (outlier 3×, 50 % de volume zero, janela de 5 vizinhos) escolhidos por julgamento; podem recusar dados reais extremos legítimos (preferimos recusar). Falsos positivos medidos em 40 séries sintéticas: 0; **em dados reais: não medido**.
- O fuzz (12 tipos × 25 sorteios × 10 agentes) é sintético; não substitui meses de dados reais.
- Nada foi integrado à produção; a v4 só roda no ambiente de homologação.
