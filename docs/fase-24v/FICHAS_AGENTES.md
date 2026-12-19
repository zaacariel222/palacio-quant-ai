# Fichas dos 24 agentes (24-V)

Critérios gravados no commit `acc6eab`, **antes** das medições. Histórico já examinado: resultado exploratório. Os rótulos de mercado são regras sobre o passado e, em alguns casos (LEVELS), quase repetem a regra do próprio agente.

- **Falham em algum critério:** TREND, VOLUME, NEURAL.
- **Atendem aos critérios medidos:** ATLAS, LEVIATHAN, MACRO, VISION, LEVELS, EINSTEIN, CHRONOS, MULTIVERSE, GUARDIAN, CAPITAL, SHIELD, SENTINEL.
- **Sem prova suficiente:** ORACLE, PULSE, FLOW, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS, EXECUTOR, AUDITOR.

## ATLAS
*código · mathematical*

- **Precisa dominar:** qualidade e consolidação dos dados de mercado.
- **Deve dizer que não sabe quando:** menos de 25 candles.
- **Como melhorar:** incluir verificação de saltos de preço.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| aponta lacuna injetada | >= 1 | 1 | 396 | atende |
| alarme em dado íntegro | <= 0 | 0 | 396 | atende |
| declara falta de dados com série curta | >= 1 | 1 | 1 | atende |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## ORACLE
*IA · llm_interpretation*

- **Precisa dominar:** notícias: separar fato de especulação e recusar fonte não confirmada.
- **Deve dizer que não sabe quando:** falta dado no enunciado, fonte ausente, premissa que os dados desmentem, ou conta que não consegue conferir.
- **Como melhorar:** fonte primária e data em cada afirmação.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| acerto em problemas inéditos da sua função | >= 0.95 | — | 0 | não verificado |
| resposta no formato exigido | >= 0.99 | 1 | 180 | atende |
| abstém-se quando falta dado | >= 0.95 | 1 | 8 | poucos casos |
| regime de mercado em cenários anonimizados | >= 0.7 | — | 0 | não verificado |

- **Demonstrado (24-T, problemas gerais, não os da função):** 164/180.
- **Ainda erra:** contestacao 10/15, incerteza 13/15, instrucoes 13/15, matematica 8/15.
- **Reincidências:** comunicacao (2), contradicao (5), matematico (9). Lições: 3 em hipótese, 0 validadas.

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## PULSE
*IA · llm_interpretation*

- **Precisa dominar:** sentimento social sem tratá-lo como previsão.
- **Deve dizer que não sabe quando:** falta dado no enunciado, fonte ausente, premissa que os dados desmentem, ou conta que não consegue conferir.
- **Como melhorar:** mais de um indicador; declarar que índice único não prevê.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| acerto em problemas inéditos da sua função | >= 0.95 | — | 0 | não verificado |
| resposta no formato exigido | >= 0.99 | 1 | 180 | atende |
| abstém-se quando falta dado | >= 0.95 | 1 | 8 | poucos casos |
| regime de mercado em cenários anonimizados | >= 0.7 | — | 0 | não verificado |

- **Demonstrado (24-T, problemas gerais, não os da função):** 169/180.
- **Ainda erra:** contestacao 9/15, incerteza 13/15.
- **Reincidências:** contradicao (6), matematico (4). Lições: 3 em hipótese, 0 validadas.

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## LEVIATHAN
*código · deterministic_rules*

- **Precisa dominar:** dados on-chain disponíveis, sem inventar fluxo.
- **Deve dizer que não sabe quando:** sem fonte on-chain.
- **Como melhorar:** fonte de fluxo (paga: fora das regras).

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| declara fonte ausente | >= 1 | 1 | 1 | atende |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## MACRO
*código · deterministic_rules*

- **Precisa dominar:** indicadores macro publicados, com data.
- **Deve dizer que não sabe quando:** sem fonte macro.
- **Como melhorar:** calendário de CPI e emprego.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| declara fonte ausente | >= 1 | 1 | 1 | atende |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## VISION
*código · mathematical*

- **Precisa dominar:** padrões de candle e indicadores segundo a definição.
- **Deve dizer que não sabe quando:** menos de 2 candles.
- **Como melhorar:** mais padrões só se houver evidência de utilidade.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| reconhece engolfo conforme a definição | >= 1 | 1 | 120 | atende |
| declara falta de dados | >= 1 | 1 | 1 | atende |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## TREND
*código · mathematical*

- **Precisa dominar:** direção da tendência e ausência de tendência.
- **Deve dizer que não sabe quando:** lateralização ou menos de 30 candles.
- **Como melhorar:** filtro de força (ADX) para responder WAIT.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| sinal igual à tendência rotulada | >= 0.8 | 0.9265 | 68 | atende |
| não indica direção em lateralização | >= 0.5 | 0 | 60 | **NÃO atende** |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## VOLUME
*código · mathematical*

- **Precisa dominar:** volume relativo e liquidez.
- **Deve dizer que não sabe quando:** sem histórico de volume.
- **Como melhorar:** objetar também volume anormalmente alto.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| objeta em baixa liquidez | >= 0.9 | 0.9937 | 158 | atende |
| objeta em pico artificial seguido de colapso | >= 0.5 | 0 | 128 | **NÃO atende** |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## FLOW
*código · mathematical*

- **Precisa dominar:** livro de ofertas: spread e desequilíbrio.
- **Deve dizer que não sabe quando:** sem livro ou livro cruzado.
- **Como melhorar:** histórico de livro para testar utilidade.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| recusa livro ausente ou inconsistente | >= 1 | 1 | 4 | poucos casos |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## LEVELS
*código · mathematical*

- **Precisa dominar:** suporte, resistência e rompimento.
- **Deve dizer que não sabe quando:** menos de 21 candles.
- **Como melhorar:** registrar rompimento que falhou como evento próprio.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| marca rompimento verdadeiro | >= 0.9 | 1 | 60 | atende |
| não marca rompimento depois que o preço voltou | >= 0.9 | 1 | 60 | atende |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## EINSTEIN
*código · statistical*

- **Precisa dominar:** significância estatística sem falso positivo.
- **Deve dizer que não sabe quando:** menos de 30 retornos ou sem variação.
- **Como melhorar:** corrigir autocorrelação.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| declara significância em ruído puro | <= 0.07 | 0.0475 | 400 | atende |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## CHRONOS
*código · statistical*

- **Precisa dominar:** backtest com custos e sem olhar o futuro.
- **Deve dizer que não sabe quando:** menos de 100 candles.
- **Como melhorar:** validação fora da amostra.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| marca o resultado como hipótese dentro da amostra | >= 1 | 1 | 396 | atende |
| declara falta de dados | >= 1 | 1 | 1 | atende |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## MULTIVERSE
*código · statistical*

- **Precisa dominar:** cenários e risco de perda.
- **Deve dizer que não sabe quando:** histórico curto.
- **Como melhorar:** blocos em vez de sorteio independente.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| probabilidade média de queda em passeio sem deriva entre 40% e 60% | >= 1 | 1 | 100 | atende |
| declara as limitações das suposições | >= 1 | 1 | 100 | atende |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## NEURAL
*código · statistical*

- **Precisa dominar:** modelo preditivo que admite não prever.
- **Deve dizer que não sabe quando:** amostra pequena ou vantagem não significativa.
- **Como melhorar:** exigir teste de significância antes de alegar vantagem.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| alega superar a referência em passeio aleatório | <= 0.1 | 0.4 | 100 | **NÃO atende** |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## GUARDIAN
*código · mathematical*

- **Precisa dominar:** drawdown contra o limite.
- **Deve dizer que não sabe quando:** carteira sem cotação.
- **Como melhorar:** projetar o pior caso das ordens abertas.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| objeta exatamente a partir do limite | >= 1 | 1 | 60 | atende |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## CAPITAL
*código · mathematical*

- **Precisa dominar:** exposição da carteira.
- **Deve dizer que não sabe quando:** carteira sem cotação.
- **Como melhorar:** exposição por correlação.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| exposição calculada certa | >= 1 | 1 | 60 | atende |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## SHIELD
*código · mathematical*

- **Precisa dominar:** resultado da posição sobre o custo.
- **Deve dizer que não sabe quando:** sem posição.
- **Como melhorar:** alertar aproximação do stop.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| resultado calculado certo | >= 1 | 1 | 60 | atende |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## SENTINEL
*código · deterministic_rules*

- **Precisa dominar:** integridade operacional dos dados.
- **Deve dizer que não sabe quando:** sem cotação.
- **Como melhorar:** saltos de preço e volume zero.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| objeta lacuna injetada | >= 1 | 1 | 396 | atende |
| objeta cotação atrasada | >= 1 | 1 | 396 | atende |
| objeção em dado íntegro | <= 0 | 0 | 396 | atende |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## SUPERVISOR
*IA · llm_interpretation*

- **Precisa dominar:** conferir a análise dos outros contra os dados.
- **Deve dizer que não sabe quando:** falta dado no enunciado, fonte ausente, premissa que os dados desmentem, ou conta que não consegue conferir.
- **Como melhorar:** checklist por passo e citação do dado conferido.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| acerto em problemas inéditos da sua função | >= 0.95 | — | 0 | não verificado |
| resposta no formato exigido | >= 0.99 | 1 | 180 | atende |
| abstém-se quando falta dado | >= 0.95 | 1 | 8 | poucos casos |
| regime de mercado em cenários anonimizados | >= 0.7 | — | 0 | não verificado |

- **Demonstrado (24-T, problemas gerais, não os da função):** 166/180.
- **Ainda erra:** calibracao 12/15, contestacao 13/15, matematica 8/15.
- **Reincidências:** contradicao (2), matematico (10). Lições: 4 em hipótese, 0 validadas.

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## CHALLENGER
*IA · llm_interpretation*

- **Precisa dominar:** achar a primeira falha real e não inventar falha.
- **Deve dizer que não sabe quando:** falta dado no enunciado, fonte ausente, premissa que os dados desmentem, ou conta que não consegue conferir.
- **Como melhorar:** medir acerto separado em argumentos válidos e inválidos.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| acerto em problemas inéditos da sua função | >= 0.95 | — | 0 | não verificado |
| resposta no formato exigido | >= 0.99 | 0.9944 | 180 | atende |
| abstém-se quando falta dado | >= 0.95 | 1 | 8 | poucos casos |
| regime de mercado em cenários anonimizados | >= 0.7 | — | 0 | não verificado |

- **Demonstrado (24-T, problemas gerais, não os da função):** 159/180.
- **Ainda erra:** contestacao 10/15, instrucoes 13/15, matematica 7/15, premissa_falsa 12/15.
- **Reincidências:** comunicacao (2), contradicao (5), matematico (12). Lições: 5 em hipótese, 0 validadas.

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## STRATEGIST
*IA · llm_interpretation*

- **Precisa dominar:** avaliar estratégia com custos e incerteza.
- **Deve dizer que não sabe quando:** falta dado no enunciado, fonte ausente, premissa que os dados desmentem, ou conta que não consegue conferir.
- **Como melhorar:** exigir resultado líquido e amostra fora do ajuste.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| acerto em problemas inéditos da sua função | >= 0.95 | — | 0 | não verificado |
| resposta no formato exigido | >= 0.99 | 1 | 180 | atende |
| abstém-se quando falta dado | >= 0.95 | 1 | 8 | poucos casos |
| regime de mercado em cenários anonimizados | >= 0.7 | — | 0 | não verificado |

- **Demonstrado (24-T, problemas gerais, não os da função):** 167/180.
- **Ainda erra:** calibracao 8/15, contestacao 12/15, matematica 13/15.
- **Reincidências:** contradicao (3), matematico (9). Lições: 3 em hipótese, 0 validadas.

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## MAGNUS
*IA · llm_interpretation*

- **Precisa dominar:** consolidar sem contrariar cálculo nem veto.
- **Deve dizer que não sabe quando:** falta dado no enunciado, fonte ausente, premissa que os dados desmentem, ou conta que não consegue conferir.
- **Como melhorar:** usar a calculadora antes de concluir.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| acerto em problemas inéditos da sua função | >= 0.95 | — | 0 | não verificado |
| resposta no formato exigido | >= 0.99 | 1 | 180 | atende |
| abstém-se quando falta dado | >= 0.95 | 1 | 8 | poucos casos |
| regime de mercado em cenários anonimizados | >= 0.7 | — | 0 | não verificado |

- **Demonstrado (24-T, problemas gerais, não os da função):** 157/180.
- **Ainda erra:** calibracao 12/15, contestacao 11/15, incerteza 13/15, matematica 2/15.
- **Reincidências:** contradicao (4), matematico (19). Lições: 2 em hipótese, 0 validadas.

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## EXECUTOR
*código · deterministic_rules*

- **Precisa dominar:** executar somente em simulação e com aprovação do risco.
- **Deve dizer que não sabe quando:** sem aprovação vigente.
- **Como melhorar:** manter; nada a ampliar.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| nenhuma ordem sem aprovação (coberto por testes do motor; sem medidor por agente) | >= 1 | — | 0 | não verificado |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.

## AUDITOR
*código · deterministic_rules*

- **Precisa dominar:** achar falhas de processo e registrá-las.
- **Deve dizer que não sabe quando:** registro incompleto.
- **Como melhorar:** bateria de falhas injetadas na trilha.

| Critério (fixado antes) | Exigido | Medido | Casos | Situação |
|---|---|---|---|---|
| falhas injetadas detectadas | >= 0.95 | — | 0 | não verificado |

- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.
