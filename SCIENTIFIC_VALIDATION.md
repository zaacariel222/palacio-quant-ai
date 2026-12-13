# SCIENTIFIC VALIDATION — Validação Estatística de Estratégias

**QUANT RESEARCH LAB — Palácio Quant AI** · Isaac Ariel (Palácio Digital, GitHub `zaacariel222`) · 13/12/2026

> **Escopo verificado:** backend `zaacariel222/palacio-quant-ai`, main `b1ca974` (13/12/2026). A branch `muse/quant-research-lab` **existe**, criada a partir de `main b1ca974` em 13/12/2026. Este trabalho continua só em `~/workspace/quant-research-lab/` (staging); **nenhum push foi feito**. O frontend `zaacariel222/palacio-quant-ai-9174984f` retornou 404 na API — não acessível / não verificado. Este documento é metodológico e independente do backend: não executa código do repositório, não usa dados reais, não promete rentabilidade.
>
> **Aplicação (FASE 05):** o procedimento aqui descrito foi aplicado em `STRATEGY_COMPARISON.md` (9 estratégias, 3 períodos sintéticos, OOS + walk-forward + choque de custos). Itens pendentes e declarados como **não verificado** lá: Monte Carlo, reserva de dados inéditos, testes de significância formais e sensibilidade a parâmetros.

---

## 1. Princípio

Uma estratégia só pode ser levada a sério depois de sobreviver a tentativas honestas de refutá-la. O trabalho de validação não é confirmar que a estratégia "funciona"; é tentar mostrar que o resultado observado **poderia ser sorte, sobreajuste ou artefato dos dados** — e registrar o que resistiu.

Regra de ouro: **nenhuma conclusão antes do checklist da seção 9 estar completo.** Um resultado sem validação é uma hipótese, não uma conclusão.

## 2. Out-of-sample (fora da amostra)

- **Definição:** avaliar a estratégia em dados que **não** foram usados para escolhê-la, parametrizá-la ou ajustá-la.
- **Procedimento:** dividir a série temporal em treino e teste (ordem preservada, sem embaralhar o tempo). Decisões de parâmetros e regras só no treino; o teste é lido uma vez.
- **Armadilhas:**
  - *Vazamento (leakage):* usar no treino qualquer informação do período de teste — inclusive estatísticas calculadas sobre a série inteira (média, volatilidade, normalização global).
  - *Re-teste iterativo:* testar, ajustar, testar de novo no mesmo "teste". Após o primeiro ajuste com base nele, o conjunto deixa de ser fora da amostra.
  - *Escolha do corte:* o ponto de divisão deve ser fixado antes de ver os resultados, não escolhido porque "ficou bom ali".
- **Leitura:** se o desempenho cai muito do treino para o teste, a hipótese mais provável é sobreajuste, não azar.

## 3. Walk-forward

- **Definição:** janelas sequenciais de treino → teste, avançando no tempo (ex.: treina em 12 meses, testa no mês seguinte, desliza a janela e repete).
- **O que ele prova:** se a estratégia se adapta a regimes diferentes ou se só funcionou num período específico.
- **Como reportar:** métrica de decisão por janela de teste, com média, mediana e pior janela — não só o agregado. Uma estratégia cujo resultado depende de uma única janela é frágil.
- **Critério de falha:** degradação sistemática treino → teste em várias janelas, ou resultado fora da amostra dominado por 1–2 janelas.

## 4. Monte Carlo

- **Definição:** gerar muitas versões alternativas da história — reembaralhando retornos, reamostrando blocos (para preservar autocorrelação) ou simulando séries sintéticas com volatilidade semelhante — e reexecutar a estratégia em cada uma.
- **O que ele responde:** "se a história tivesse sido um pouco diferente, o resultado seria parecido?" Se a resposta for não, o resultado original era sensível demais à sequência exata observada.
- **Como reportar:** distribuição do retorno final e do drawdown máximo; percentis 5, 50 e 95; fração de cenários com prejuízo; fração de cenários piores que `buy_and_hold` e que o caixa.
- **Limite:** Monte Carlo com reembaralhamento destrói a estrutura temporal real; é um teste de robustez, não uma previsão.

## 5. Testes de estresse

- **Regimes adversos:** queda prolongada, mercado lateral longo, volatilidade alta, gaps abruptos. Usar séries sintéticas de regime (ex.: `generate_regime_prices` na arena) ou trechos históricos adversos.
- **Choque de custos:** repetir com taxa e slippage dobrados (e, se relevante, triplicados). Se o lucro some, a vantagem dependia de custos irreais.
- **Choque de parâmetros:** variar cada parâmetro ±20–50% em torno do valor escolhido. Se uma pequena variação destrói o resultado, a estratégia está sobreajustada ao valor exato.
- **Atraso de execução:** testar com execução um período mais tarde que o previsto. Estratégias que dependem de execução instantânea no preço do sinal são frágeis na prática.

## 6. Sobreajuste (overfitting)

- **O que é:** ajustar regras e parâmetros até o ruído do histórico parecer sinal. Quanto mais graus de liberdade (parâmetros, regras condicionais, filtros), maior o risco.
- **Sinais de alerta:** muitos parâmetros para poucos trades; parâmetros "redondos demais" que só funcionam naquele valor exato; regras adicionadas para explicar um único evento passado; desempenho no treino muito superior ao do teste.
- **Defesas:** poucos parâmetros e justificados por uma hipótese explícita (não "porque funcionou"); validação fora da amostra e walk-forward; teste de sensibilidade a parâmetros; reserva de dados inéditos (seção 8); penalizar a complexidade na comparação — entre duas estratégias com resultado fora da amostra semelhante, prefere-se a mais simples.

## 7. Vantagem estatística, significância e intervalos de confiança

- **Vantagem estatística** significa: o resultado médio é improvável sob a hipótese de "não há vantagem" — e grande o bastante para importar depois de custos. Significância sem tamanho de efeito não basta; tamanho de efeito sem significância não basta.
- **Intervalos de confiança (IC):** reportar o IC 95% da média dos retornos (na arena, por bootstrap determinístico com seed fixo, `metrics.bootstrap_ci`). Se o IC inclui zero, **não há evidência de vantagem média** — mesmo que o retorno pontual seja positivo.
- **Testes de significância:** quando usados, registrar o teste, a hipótese nula, o nível de significância fixado **antes** de ver os dados e o p-valor. Um p-valor não é a probabilidade de a estratégia funcionar; é a probabilidade de ver um resultado tão extremo quanto o observado se não houvesse vantagem.
- **Nunca:** escolher o teste depois de ver qual dá significativo; reportar só o teste que "passou"; interpretar p = 0,04 como prova e p = 0,06 como refutação.

## 8. Tamanho de amostra e múltiplas comparações

- **Tamanho de amostra:** poucos trades tornam qualquer métrica instável. Com 10 trades, uma taxa de acerto de 70% tem IC enorme. Regra prática: reportar sempre o **número de trades** ao lado de cada métrica e desconfiar de conclusões baseadas em amostras pequenas. Não existe número mágico universal; existe a obrigação de mostrar a incerteza.
- **Múltiplas comparações:** testar 100 estratégias e celebrar a melhor é viés de seleção — entre 100 tentativas aleatórias, alguma parecerá boa por acaso. Quanto mais estratégias, parâmetros e janelas forem testados, mais rigoroso deve ser o critério de evidência.
- **Defesas:** pré-registrar (escrever antes de rodar) quais estratégias e métricas serão avaliadas; corrigir o nível de significância quando houver muitas comparações (ex.: Bonferroni ou controle de FDR — registrar o método usado); validar o "vencedor" na reserva de dados inéditos, que não participou da seleção.
- **Reserva de dados inéditos:** uma parte dos dados é separada no início e nunca usada para escolha de parâmetros, estratégias ou regras. É tocada uma única vez, na validação final, com o procedimento congelado. Se for usada para novos ajustes, deixa de ser inédita.

## 9. Checklist de validação — antes de qualquer conclusão

Nenhuma conclusão sobre uma estratégia pode ser afirmada sem que **todos** os itens abaixo estejam marcados e documentados. Se um item não se aplica, registrar por quê.

- [ ] **Protocolo congelado:** dados, período, custos, parâmetros, métrica de decisão e limite de drawdown fixados por escrito antes de rodar.
- [ ] **Sem vazamento:** nenhuma informação do período de teste usada no treino (inclusive estatísticas globais).
- [ ] **Referências incluídas:** `buy_and_hold` e `wait_only` (caixa) rodados nas mesmas condições e reportados.
- [ ] **Custos contabilizados:** taxa + slippage em todas as operações; teste de choque de custos realizado.
- [ ] **Out-of-sample:** resultado no teste reportado separadamente do treino, com degradação quantificada.
- [ ] **Walk-forward:** resultado por janela de teste reportado; nenhuma janela única domina o resultado.
- [ ] **Monte Carlo:** distribuição do retorno e do drawdown, percentis 5/50/95 e fração de cenários com prejuízo.
- [ ] **Estresse:** regimes adversos e choque de parâmetros testados e reportados.
- [ ] **Incerteza quantificada:** IC 95% da média dos retornos reportado; número de trades reportado ao lado de cada métrica.
- [ ] **Múltiplas comparações tratadas:** número total de estratégias/parâmetros testados registrado; correção aplicada ou justificada.
- [ ] **Reserva inédita:** validação final feita uma única vez em dados nunca usados, com procedimento congelado.
- [ ] **Regra do vencedor cumprida:** os seis critérios de `QUANT_ARENA.md` §8 atendidos — ou registrado explicitamente que **não há vencedor**.
- [ ] **Reprodutibilidade:** configuração completa (dados + seed + versão do código + parâmetros) registrada, de modo que um terceiro possa reproduzir o número.

## 10. O que a validação não pode afirmar

- Nenhum teste estatístico sobre dados passados prova rentabilidade futura.
- Passar no checklist significa "o resultado sobreviveu a estas tentativas de refutação", não "a estratégia funciona".
- Resultados em dados sintéticos (como os da arena) validam apenas o **motor e o procedimento** — nunca uma estratégia real.
- Qualquer afirmação pública ou decisão envolvendo dinheiro real exige validação adicional fora deste laboratório, com dados reais, custos reais e revisão independente — e continua sem garantia de retorno.
