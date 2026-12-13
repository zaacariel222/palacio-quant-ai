# QUANT ARENA — Ambiente de Comparação de Estratégias

**QUANT RESEARCH LAB — Palácio Quant AI** · Isaac Ariel (Palácio Digital, GitHub `zaacariel222`) · 13/12/2026

> **Resultado real dos testes do motor:** `python3 -m unittest -v` em `quant-arena/` — **31 testes, todos passaram (OK, 0,580 s)** em 13/12/2026 (FASE 05; eram 23 na fase anterior). Na primeira execução da fase anterior, 22/23 passaram; a única falha era a expectativa escrita no próprio teste de drawdown (110→80 = 27,27%, não 20% como constava); o código de métricas estava correto e o teste foi corrigido. Nenhum resultado financeiro é afirmado aqui: os testes verificam apenas a aritmética do motor sobre dados sintéticos.
>
> **Comparação experimental:** ver `STRATEGY_COMPARISON.md` (FASE 05) — 9 estratégias em 3 períodos sintéticos distintos, fora da amostra e walk-forward. Conclusão: **nenhuma estratégia mostrou vantagem estatística após custos; a arena não tem vencedor nesta rodada.**
>
> **Escopo verificado:** backend `zaacariel222/palacio-quant-ai`, main `b1ca974` (13/12/2026). A branch `muse/quant-research-lab` **existe**, criada a partir de `main b1ca974` em 13/12/2026. Este trabalho continua só em `~/workspace/quant-research-lab/` (staging); **nenhum push foi feito**. O frontend `zaacariel222/palacio-quant-ai-9174984f` retornou 404 na API — não acessível / não verificado. Este documento e o código em `quant-arena/` são independentes do backend: Python puro, só stdlib, sem rede, sem credenciais, sem dinheiro real.

---

## 1. Princípio

A arena existe para responder a uma pergunta estreita: **dadas as mesmas condições, os mesmos dados e os mesmos custos, uma estratégia se comporta de forma diferente das estratégias de referência — e essa diferença sobrevive a validação fora da amostra?**

Tudo o que não for essa pergunta está fora do escopo: a arena não prevê mercado, não promete rentabilidade, não recomenda alocação de dinheiro real e não avalia os 24 agentes do Palácio Quant AI (isso é trabalho de auditoria separado).

## 2. Carteira virtual e condições idênticas

- **Capital inicial: 10.000 USDT por experimento**, independente por participante. Sem aportes, sem retiradas, sem juros sobre o caixa (o caixa não rende — não inventar rendimento).
- **Mesmos dados para todos:** a mesma série de preços, o mesmo período, a mesma granularidade. Nenhum participante recebe dado privilegiado ou janela diferente.
- **Mesmos custos para todos:** taxa + slippage configuráveis por experimento, aplicados a cada virada de posição (compra ou venda). Padrão desta versão: taxa 0,1% + slippage 0,05% por operação. Os custos padrão são arbitrários; antes de qualquer avaliação séria, devem ser calibrados com custos reais do ambiente de execução que se pretende simular.
- **Mesma regra de execução:** posição 0 (caixa) ou 1 (100% do capital comprado). Sem alavancagem, sem short, sem fracionamento parcial nesta versão. O sinal do período `i` é executado no preço de fechamento de `i+1` — nunca no preço que gerou o sinal. Isso elimina look-ahead na execução. Uma posição ainda aberta no fim do período é liquidada ao preço final, com o custo normal de venda, para que o experimento feche com todos os trades registrados.
- **Um experimento = uma configuração completa registrada:** série de dados (origem + seed + período), parâmetros da estratégia, taxa, slippage, capital inicial e versão do código. Sem esse registro, o resultado não é reproduzível e não entra na comparação.

## 3. Métricas

Todas são calculadas pelo mesmo código (`quant-arena/metrics.py`) para todos os participantes. Nenhuma métrica isolada decide nada.

| Métrica | O que mede | Leitura correta |
|---|---|---|
| Retorno líquido | `equity_final / equity_inicial − 1`, já com custos | Lucro passado, não promessa futura. |
| Drawdown máximo | Maior queda percentual do pico da equity | Mede a pior dor suportada, não o risco futuro. |
| Taxa de acerto | Fração de trades com lucro > 0 | Alta taxa de acerto com perdas grandes ainda quebra a carteira. |
| Expectativa matemática | Média do resultado por trade (USDT) | Expectativa > 0 no histórico é condição necessária, nunca suficiente. |
| Sharpe | (média − rf) / desvio-padrão dos retornos | Retorno por unidade de volatilidade total. Sem anualização implícita: informar `periods_per_year`. |
| Sortino | Como o Sharpe, mas o denominador usa só retornos negativos | Penaliza só a volatilidade para baixo. |
| Profit Factor | Soma dos lucros / soma dos prejuízos | < 1 no histórico significa que a estratégia perdeu dinheiro no período. |
| Custos | Soma de taxas + slippage de todos os trades | Estratégias de alto giro pagam mais; custo alto pode inverter o resultado. |
| Consistência | Retorno e drawdown por janela (mês / trimestre / regime) | Um bom total concentrado numa única janela é frágil. |
| Intervalo de confiança (IC) | Bootstrap determinístico (seed fixo) da média dos retornos | Se o IC de 95% inclui zero, não há evidência de vantagem média. |
| Robustez | Variação das métricas sob walk-forward, Monte Carlo e estresse | É o que separa um resultado de um acaso bem-vestido. |

Regras de interpretação:

- **Sharpe/Sortino com desvio zero ou série curta retornam 0,0** no código — isso significa "não calculável", não "sem risco". O relatório deve registrar a causa.
- **Profit Factor infinito** (lucros sem nenhum prejuízo no período) é artefato de amostra pequena, não evidência de perfeição.
- **Taxa de acerto sem expectativa e sem Profit Factor não diz nada.** Uma estratégia pode acertar 90% e ainda perder dinheiro.

## 4. Estratégias de referência

Toda estratégia candidata é comparada com estas quatro, nas mesmas condições. Elas estão em `quant-arena/strategies.py` e servem como piso de exigência — não como recomendação.

| Estratégia | Regra | Por que existe |
|---|---|---|
| `buy_and_hold` | Compra no início e segura até o fim | O benchmark mais honesto: "fazer nada, mas comprado". |
| `sma_crossover` / `trend_following` | Comprado quando SMA(10) > SMA(30) e preço > SMA(10) | Seguidora de tendência simples, com parâmetros explícitos. |
| `mean_reversion` | Comprado quando o preço está ≥ 0,5 desvio abaixo da média de 20 períodos; fora quando ≥ 0,5 acima; histerese entre os limiares | Reversão à média simples, com redução de giro. |
| `breakout` (Donchian 20) | Comprado ao romper a máxima de 20 períodos; fora ao romper a mínima | Rompimento — só entra em nova máxima/mínima. |
| `momentum` (20) | Comprado quando o retorno de 20 períodos é > 0 | Momentum simples de preço. |
| `volatility` | Comprado quando a volatilidade realizada curta (10) está abaixo da longa (30); fora em regime volátil | Volatilidade — opera só em regime calmo. |
| `volume` | Comprado com pico de volume (> 1,5× a média de 20) e alta de preço; fora com pico e queda | Volume — exige confirmação por volume sintético; sem volumes, fica em caixa. |
| `combined` | Voto majoritário (2 de 3) entre tendência, momentum e rompimento | Combinada — nenhuma família de sinal basta sozinha. |
| `wait_only` (WAIT / só-caixa) | Nunca opera | O controle nulo. **Qualquer estratégia que não supere o caixa, depois de custos, não demonstrou vantagem alguma.** |

Os parâmetros das referências (10/30, 20 períodos, 0,5 desvio) são escolhas arbitrárias de partida, não valores otimizados. Otimizá-los no mesmo dado usado para avaliar seria sobreajuste — ver `SCIENTIFIC_VALIDATION.md`.

## 5. Protocolo de comparação

1. **Congelar o experimento antes de rodar:** dados, período, custos, parâmetros e métricas de decisão. Nada disso muda depois de ver o resultado.
2. **Rodar todas as estratégias — candidatas e referências — nas mesmas condições.** Incluir sempre `wait_only`.
3. **Reportar a tabela completa de métricas**, não só o retorno. Incluir número de trades, custos totais e IC 95%.
4. **Aplicar a validação científica** (`SCIENTIFIC_VALIDATION.md`): out-of-sample, walk-forward, Monte Carlo, estresse e reserva de dados inéditos (abaixo).
5. **Decidir pelo conjunto**, segundo a regra da seção 8. Um experimento que não passe no checklist de validação não produz vencedor.

## 6. Walk-forward

- Dividir a série em janelas sequenciais de treino → teste, sem sobreposição e sem olhar o futuro. Parâmetros só podem ser escolhidos no treino e aplicados no teste seguinte.
- Repetir em várias janelas. Uma estratégia que só funciona numa janela não é robusta.
- Reportar a métrica de decisão (ex.: retorno líquido e drawdown) **por janela de teste**, não só agregada. Degradação sistemática do treino para o teste é sinal de sobreajuste.

## 7. Monte Carlo e testes de estresse

- **Monte Carlo:** reembaralhar / reamostrar os retornos (ou gerar cenários sintéticos com a mesma volatilidade) e reexecutar a estratégia centenas de vezes. Reportar a distribuição do retorno final e do drawdown máximo — em especial os percentis 5 e 95 — e a fração de cenários com prejuízo.
- **Estresse:** aplicar a estratégia a regimes adversos — queda prolongada, lateralidade longa, volatilidade alta, gaps — usando séries sintéticas de regime (`data.generate_regime_prices`) ou trechos históricos adversos. Uma estratégia que só sobrevive em alta não é robusta.
- **Choque de custos:** repetir o experimento com taxa e slippage dobrados. Se o resultado inverte, a vantagem dependia de custos irreais.

## 8. Reserva de dados inéditos e a regra do vencedor

- **Uma parte dos dados é reservada desde o início e nunca é usada** para escolher parâmetros, escolher estratégias ou ajustar regras. Ela só é tocada uma vez, na validação final, com o procedimento já congelado.
- Se a reserva for usada para uma nova rodada de ajustes, ela deixa de ser inédita — é preciso reservar outra.

### Regra explícita: não selecionar vencedor só pelo maior lucro histórico

O vencedor da arena **não** é a estratégia de maior retorno líquido no histórico. Para ser declarada vencedora, uma estratégia precisa, cumulativamente:

1. Superar `wait_only` (caixa) **e** `buy_and_hold` em retorno líquido **após custos**, no conjunto de testes fora da amostra;
2. Apresentar IC 95% da média dos retornos **que não inclua zero** (ou justificar formalmente por que outro critério foi usado);
3. Ter drawdown máximo fora da amostra **compatível com o limite de risco definido antes do experimento** (o limite é fixado antes, não depois de ver o número);
4. Mostrar **consistência entre janelas** de walk-forward (não concentrar o resultado numa única janela);
5. **Não degradar de forma relevante** sob Monte Carlo, estresse e choque de custos;
6. Ter passado em **todo** o checklist de `SCIENTIFIC_VALIDATION.md`.

Se nenhuma estratégia cumprir os seis itens, **a arena não tem vencedor** — e isso é um resultado válido, que deve ser registrado como tal. Empate, ausência de vencedor e resultado negativo são resultados; escondê-los é viés de publicação.

## 9. O que a arena não faz

- Não usa dados reais da Binance nem qualquer chamada de rede (nesta versão, só dados sintéticos determinísticos).
- Não executa dinheiro real, não envia ordens, não acessa credenciais.
- Não avalia os 24 agentes do Palácio Quant AI — a auditoria deles é outro trabalho, que poderá *usar* a arena como instrumento, mas não se confunde com ela.
- Não promete rentabilidade. Nenhum resultado da arena, por melhor que seja, autoriza afirmar retorno futuro.

## 10. Arquivos do código

`quant-arena/arena.py` (motor), `quant-arena/strategies.py` (9 estratégias), `quant-arena/metrics.py` (métricas), `quant-arena/data.py` (dados sintéticos, incl. volumes), `quant-arena/test_arena.py` (31 testes), `quant-arena/run_experiment.py` (experimento da FASE 05), `quant-arena/README.md` (uso e limitações). Detalhes de uso no README. Comparação experimental em `STRATEGY_COMPARISON.md`.
