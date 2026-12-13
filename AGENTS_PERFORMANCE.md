# AGENTS_PERFORMANCE.md — Desempenho dos 24 agentes (contribuição, risco, redundância, erros)

**Projeto:** Palácio Quant AI — Palácio Digital, Isaac Ariel (GitHub `zaacariel222`)
**Data:** 13/12/2026
**Base:** repositório `zaacariel222/palacio-quant-ai`, `main b1ca974`
**Método:** apenas análise estática por leitura de texto via API do GitHub. Não foi executado código do repositório, não houve clone, testes, simulações nem chamadas pagas. Nenhum dinheiro real foi usado.
**Fase 05:** a branch `muse/quant-research-lab` agora existe (criada a partir de `main b1ca974` em 13/12/2026). Este documento é produzido só em staging, em `~/workspace/quant-research-lab/`. **Não foi feito push.**

## 0. Aviso prévio — o que este documento é e o que não é

**Não existe, nos arquivos lidos, nenhuma medida de desempenho real dos agentes.** Não há logs de produção, atas de reuniões executadas, resultados de backtest corridos, tabela de `ai_calls`, nem relatório do AUDITOR. Por isso:

- **Contribuição** abaixo é a contribuição *de desenho* (o que o agente deveria acrescentar ao ciclo, segundo o seu YAML e a sua função em código) — não uma contribuição medida.
- **Erros** são de dois tipos, sempre distinguidos: (a) **erros/risco de código encontrados por leitura estática** (com a evidência citada); (b) **erros de desempenho — não verificado** (não há dados para afirmar que o agente errou, acertou, ou com que frequência).
- **Nenhum número de retorno, acerto, drawdown ou custo por agente é apresentado como facto.** Qualquer número que apareça é um limiar *proposto* para o teste de ablação, não um resultado.
- O documento complementar `AGENT_AUDIT.md` (§ 4–5) contém a auditoria de desenho e o protocolo de ablação; este documento aplica esse protocolo agente a agente e regista o estado de cada erro.

**Como ler cada ficha:** *Contribuição* (o que acrescenta) · *Risco* (o que pode correr mal) · *Redundância* (com quem se sobrepõe) · *Erros* (evidência ou “não verificado”) · *Ablação proposta* (retirar um por vez, o que medir, critério de decisão). Para os agentes de controlo de risco e de execução, a ablação é substituída por um teste de cobertura (nunca se retira um travão sem substituto).

**Natureza (resumo, cf. `registry.py` + `analysts.py`):** IA por desenho (conexão ao vivo não verificada): ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS (6). Estatística: EINSTEIN, CHRONOS, MULTIVERSE, NEURAL (4). Regras: LEVIATHAN, MACRO, SENTINEL (+ EXECUTOR, AUDITOR por classificação, sem função lida) (5). Matemática: ATLAS, VISION, TREND, VOLUME, FLOW, LEVELS, GUARDIAN, CAPITAL, SHIELD (9).

## 1. Tabela-resumo

| # | Agente | Contribuição de desenho | Risco principal | Redundância principal | Erros com evidência | Desempenho medido |
|---|---|---|---|---|---|---|
| 01 | ATLAS | Triagem multi-ativo + correlação | Regimes/anomalias prometidos sem implementação | EINSTEIN, VISION/TREND | Nenhum erro de desempenho conhecido; código exige ≥ 25 candles | **Não verificado** |
| 02 | ORACLE | Único contexto noticioso com links | Classificação/autenticidade dependem só do LLM | PULSE, MACRO | Risco estático: `news[0]` sem guarda de lista vazia | **Não verificado** |
| 03 | PULSE | Único sentimento social | Fallback é 1 índice agregado; redes não são lidas | ORACLE | Risco estático: `social[0]` sem guarda de lista vazia | **Não verificado** |
| 04 | LEVIATHAN | Único on-chain | Fonte quase sempre indisponível → `sem_dados` | ATLAS, FLOW | Sem erro conhecido; cobertura de fonte não verificada | **Não verificado** |
| 05 | MACRO | Contexto juros/inflação | Só CPI + T-Bills; sem calendário/Fed/dólar | ORACLE | Sem erro conhecido | **Não verificado** |
| 06 | VISION | Padrões gráficos + RSI/MACD/Bollinger | Só 2 padrões | TREND, LEVELS | Padrões limitados (evidência de código) | **Não verificado** |
| 07 | TREND | **Único sinal que decide** no ciclo mínimo | Regra única SMA 10/30; circularidade | CHRONOS, VISION | Circularidade com CHRONOS/MULTIVERSE | **Não verificado** |
| 08 | VOLUME | Confirmação por volume (objeção) | Filtro pode nunca travar nada | FLOW, ATLAS | Sem erro conhecido | **Não verificado** |
| 09 | FLOW | Spread/desequilíbrio do livro | Livro pode estar indisponível | VOLUME | Sem erro conhecido; disponibilidade não verificada | **Não verificado** |
| 10 | LEVELS | Suporte/resistência/Fibonacci | Janela fixa de 21 candles | VISION, TREND | Sem erro conhecido | **Não verificado** |
| 11 | EINSTEIN | Teste-t de significância | Hipótese de independência assumida | ATLAS, MULTIVERSE | Sem erro conhecido | **Não verificado** |
| 12 | CHRONOS | Backtest (único teste histórico no ciclo) | Backtest dentro da amostra; mesma regra do sinal | TREND, MULTIVERSE | Tautologia SMA 10/30 (evidência de código) | **Não verificado** |
| 13 | MULTIVERSE | Único quantificador de cauda (p5, drawdown p95) | Depende das operações do mesmo backtest | CHRONOS | Sem erro conhecido | **Não verificado** |
| 14 | NEURAL | Único modelo preditivo treinado | Probabilidade não calibrada | TREND, EINSTEIN | “Não calibrada” declarado no próprio relatório | **Não verificado** |
| 15 | GUARDIAN | Travão de drawdown | Objeção pode não travar a decisão | CAPITAL, SHIELD | Travão não ligado (evidência: só reporta) | **Não verificado** |
| 16 | CAPITAL | Exposição % | Não calcula concentração por ativo | GUARDIAN, SHIELD | Função de 1 linha; resto prometido sem código | **Não verificado** |
| 17 | SHIELD | PnL da posição | Não monitora limites/mecanismos | GUARDIAN, CAPITAL | Função só calcula PnL; resto sem código | **Não verificado** |
| 18 | SENTINEL | Único alarme de dados | Só lacunas + atraso; resto prometido sem código | Futuro ARGUS | Cobertura parcial (evidência de código) | **Não verificado** |
| 19 | SUPERVISOR | Consolidação (desenho) | Camada LLM sem implementação lida | STRATEGIST, MAGNUS, AUDITOR | Implementação não verificada | **Não verificado** |
| 20 | CHALLENGER | Único contrapeso | No ciclo mínimo é só 2 objeções por regras | EINSTEIN | Divergência LLM vs. regras não verificada | **Não verificado** |
| 21 | STRATEGIST | Recomendação (desenho) | Camada intermédia sem implementação lida | SUPERVISOR, MAGNUS | Implementação não verificada | **Não verificado** |
| 22 | MAGNUS | Autoridade de decisão | Decisão LLM sem implementação lida | SUPERVISOR, STRATEGIST | Decisão real lida é por regras | **Não verificado** |
| 23 | EXECUTOR | Único envio ao simulador | Conciliação/duplicados sem código lido | — | Implementação não verificada | **Não verificado** |
| 24 | AUDITOR | Auditoria/melhoria (desenho) | Papel sem implementação lida | SUPERVISOR, SHERLOCK/JUDGE | Nenhum relatório lido | **Não verificado** |

## 2. Fichas por agente

### 01 — ATLAS
- **Contribuição:** triagem de mercado multi-ativo — é o único analista que compara o símbolo com pares (correlação) e resume preço/variação/ATR num relatório. Alimenta a lista de “ativos a investigar”.
- **Risco:** o prompt promete “regimes” e “movimentos anormais”, mas a função só calcula variação, ATR e correlação. Um utilizador que leia o YAML espera deteção de anomalias que o código não faz.
- **Redundância:** média com EINSTEIN (correlação/regimes) e com VISION/TREND (leitura de preço de um símbolo). Baixa redundância na parte multi-ativo.
- **Erros:** desempenho **não verificado** (sem logs/atas). Por leitura estática, nenhum erro de cálculo encontrado; a função devolve `sem_dados` com menos de 25 candles e omite a correlação com menos de 30 pares — comportamento correto e declarado.
- **Ablação:** retirar ATLAS; medir ativos sinalizados/ciclo, decisões alteradas e falsos positivos. **Critério:** manter se a remoção reduzir ≥ 20% os ativos investigados que geram decisão ou mudar > 5% das decisões; senão, fundir a correlação em EINSTEIN.

### 02 — ORACLE
- **Contribuição:** único contexto noticioso — manchetes com fonte/link, contagem por categoria e, por desenho LLM, verificação de autenticidade e classificação de impacto.
- **Risco:** a parte valiosa (autenticidade, confiabilidade, impacto) só existe se o LLM estiver ligado; sem IA, o fallback é contagem de manchetes por palavra-chave. Em produção sem IA, ORACLE é um contador de títulos.
- **Redundância:** baixa; parcial com PULSE (narrativa) e MACRO (bancos centrais).
- **Erros:** desempenho **não verificado**. Erro potencial por leitura estática: `oracle()` em `analysts.py` acede a `ctx.news[0]` sem verificar se a lista está vazia — com zero manchetes, o fallback falha em vez de devolver `sem_dados`. (Leitura estática; não executado.)
- **Ablação:** retirar ORACLE + fallback; medir decisões `WAIT` por falta de contexto e decisões tomadas em janelas com notícias. **Critério:** manter se a remoção aumentar em > 10% as decisões sem contexto noticioso em ciclos com notícias; se o fallback bastar (diferença < 5%), despromover o LLM.

### 03 — PULSE
- **Contribuição:** único sentimento social; por desenho LLM, deteção de euforia/medo/rumores/manipulação.
- **Risco:** o fallback lê um único índice agregado (`social[0]`) e declara “redes sociais não são lidas”. Sem LLM, PULSE é um número entre 0 e 100 sem contexto — e o prompt proíbe seguir redes sociais, mas nada no código impede que o índice influencie a decisão.
- **Redundância:** parcial com ORACLE (narrativa/ruído).
- **Erros:** desempenho **não verificado**. Erro potencial por leitura estática: `pulse()` acede a `ctx.social[0]` sem guarda — lista vazia causa erro em vez de `sem_dados`. (Leitura estática; não executado.)
- **Ablação:** retirar PULSE; medir mudança de decisão em ciclos de euforia/pânico definidos pelo índice. **Critério:** manter só se mudar ≥ 5% das decisões *e* essas mudanças não piorarem o retorno fora da amostra; caso contrário, rebaixar a contexto informativo sem influência no sinal.

### 04 — LEVIATHAN
- **Contribuição:** único on-chain (transações e BTC movimentado em 24h na rede Bitcoin).
- **Risco:** depende de uma fonte (`onchain`) cuja disponibilidade está **não verificada**; sem ela, devolve sempre `sem_dados`. Carteiras, concentração e fluxos de corretoras — prometidos no YAML — não têm implementação (o próprio relatório diz que fluxos de corretoras exigem fonte paga).
- **Redundância:** baixa; temática com ATLAS (fluxos/liquidez) e FLOW (fluxo).
- **Erros:** desempenho **não verificado**. Nenhum erro de cálculo encontrado por leitura; o erro a vigiar é operacional (fonte ausente).
- **Ablação:** retirar LEVIATHAN; medir decisões alteradas em janelas com picos de BTC movimentado. **Critério:** manter se a fonte estiver disponível em ≥ 80% dos ciclos e mudar ≥ 3% das decisões; se estiver quase sempre indisponível, suspender até haver fonte.

### 05 — MACRO
- **Contribuição:** contexto económico (inflação EUA, juros das Treasury Bills) com data do indicador — o único que cumpre a regra de datar cada indicador.
- **Risco:** cobertura parcial — dólar, Fed, calendário de divulgações e liquidez global, prometidos no YAML, não aparecem na função; o relatório admite “dado mensal, sem calendário de divulgações”.
- **Redundância:** parcial com ORACLE (bancos centrais/notícias macro).
- **Erros:** desempenho **não verificado**. Nenhum erro de cálculo encontrado por leitura.
- **Ablação:** retirar MACRO; medir decisões em semanas de divulgação de CPI/Fed vs. semanas sem divulgação. **Critério:** manter se mudar ≥ 5% das decisões nas janelas de divulgação; senão, reduzir a campo de contexto no relatório do SUPERVISOR.

### 06 — VISION
- **Contribuição:** leitura gráfica (padrões de candles + RSI + MACD + Bollinger) — o relatório técnico mais legível do sistema.
- **Risco:** só reconhece 2 padrões (engolfo de alta/baixa) nos últimos 2 candles; “estrutura de mercado” não tem implementação. Dois candles são uma base frágil para um relatório chamado “visão”.
- **Redundância:** **alta** com TREND (momentum) e LEVELS (estrutura/rompimento).
- **Erros:** desempenho **não verificado** (não há registo de acerto dos padrões). Por leitura estática, a lógica de engolfo está implementada mas não há validação da sua taxa de acerto em lado nenhum do código lido.
- **Ablação:** retirar VISION; medir mudança de decisão e de confiança do executivo. **Critério:** fundir com TREND se mudar < 3% das decisões; manter separado só se o engolfo prever isoladamente a direção seguinte fora da amostra acima do acaso.

### 07 — TREND
- **Contribuição:** **a maior do sistema** — é o único sinal (`BUY`/`SELL`) que alimenta diretamente a decisão no ciclo mínimo (`cycle.py`). SMA10 vs SMA30 + ADX + divergência com SMA100.
- **Risco:** **o maior risco de desenho do sistema.** Uma única regra (SMA 10/30) decide tudo no ciclo lido; não há diversificação de sinal. E a mesma regra é “testada” por CHRONOS e “simulada” por MULTIVERSE (circularidade, § 12–13).
- **Redundância:** **alta** com VISION, LEVELS e CHRONOS.
- **Erros:** desempenho **não verificado** — não há registo de quantas vezes o sinal acertou, nem do retorno das entradas geradas. Erro de desenho com evidência: a validação da regra é feita pela própria regra.
- **Ablação:** retirar TREND (sinal → `WAIT`); medir nº de ordens simuladas, retorno fora da amostra e drawdown. **Critério:** se a remoção não piorar retorno/drawdown fora da amostra, a regra SMA 10/30 não tem valor e deve ser substituída; se piorar, manter e documentar a dependência total do sistema nesta regra. Este é o teste prioritário.

### 08 — VOLUME
- **Contribuição:** confirmação por volume — rácio vs. média de 20, OBV, VWAP(24); no ciclo mínimo, a falta de confirmação de volume é uma objeção que impede o `BUY`.
- **Risco:** é um filtro que pode nunca travar nada (se o volume confirmar quase sempre) ou travar entradas boas (se o limiar for demasiado exigente) — sem dados, não se sabe qual.
- **Redundância:** média com FLOW (liquidez) e ATLAS (volume/liquidez).
- **Erros:** desempenho **não verificado**. Nenhum erro de cálculo encontrado por leitura.
- **Ablação:** retirar VOLUME (e a objeção de volume em `cycle.py`); medir nº de `BUY` adicionais e o seu retorno subsequente. **Critério:** manter se os `BUY` sem confirmação tiverem retorno fora da amostra pior ou drawdown maior que os confirmados; caso contrário, o filtro não tem valor.

### 09 — FLOW
- **Contribuição:** único leitor do livro de ofertas — spread e desequilíbrio entre procura e oferta, informação que nenhum outro agente tem.
- **Risco:** depende do livro (`book`), cuja disponibilidade em produção está **não verificada**; sem livro, devolve `sem_dados` e a sua contribuição é zero nesse ciclo.
- **Redundância:** média com VOLUME (liquidez/confirmação).
- **Erros:** desempenho **não verificado**. Por leitura, a função valida o livro (lances/ofertas inconsistentes → `sem_dados`) — comportamento defensivo correto.
- **Ablação:** retirar FLOW; medir decisões em janelas com livro disponível e a taxa de `sem_dados`. **Critério:** se o livro estiver indisponível em > 50% dos ciclos, suspender até haver fonte; se disponível e mudar ≥ 3% das decisões, manter.

### 10 — LEVELS
- **Contribuição:** suportes/resistências (máx./mín. de 21 candles) e Fibonacci 61,8% — referência de preço para entradas e saídas.
- **Risco:** janela fixa de 21 candles (excluindo o último) sem justificação documentada no código lido; “consolidação” prometida sem deteção explícita.
- **Redundância:** **alta** com VISION (estrutura) e TREND (rompimento).
- **Erros:** desempenho **não verificado** — não há registo de quantas vezes um “rompimento” se confirmou ou falhou.
- **Ablação:** retirar LEVELS; medir saídas `CLOSE` atrasadas perto de suportes/resistências. **Critério:** manter se a remoção aumentar saídas tardias (drawdown por operação) em > 5%; senão, fundir em VISION como campo.

### 11 — EINSTEIN
- **Contribuição:** único travão estatístico explícito — teste-t da média dos retornos, com veredito de significância a ~5%.
- **Risco:** o teste assume independência dos retornos (o próprio relatório o diz) — hipótese falsa em séries financeiras com autocorrelação/volatilidade agrupada. Um “significativo” pode ser um artefacto.
- **Redundância:** com ATLAS (correlação/regimes) e MULTIVERSE (distribuição/incerteza).
- **Erros:** desempenho **não verificado**. Por leitura, a função só calcula o teste-t; distribuição, volatilidade e regimes prometidos não têm implementação.
- **Ablação:** retirar EINSTEIN; medir decisões tomadas com |t| < 1,96 e o seu desempenho. **Critério:** manter se funcionar como travão (decisões sem significância com pior retorno fora da amostra); se nunca travar nada, é decorativo.

### 12 — CHRONOS
- **Contribuição:** único backtest no ciclo — retorno da estratégia vs. comprar-e-manter e nº de operações.
- **Risco:** **o relatório é tautológico.** Corre um único backtest, dentro da amostra, da mesma regra SMA 10/30 que TREND usa para sinalizar — e a função admite “dentro da amostra; não prevê o futuro”. Taxas, slippage, latência, crises e fora da amostra, prometidos no YAML, não estão nesta função (existem em parte em `research.py:evaluate()`, que não é chamada aqui).
- **Redundância:** **alta e circular** com TREND e MULTIVERSE.
- **Erros:** desempenho **não verificado**; erro de desenho com evidência: backtest dentro da amostra apresentado como teste de hipótese, sem holdout. (O código correto para isto — `research.evaluate()` com holdout de 30% e walk-forward — existe no repositório, mas não é usado por esta função.)
- **Ablação:** retirar CHRONOS; medir se alguma decisão muda (esperado: nenhuma direta, porque não emite sinal). **Critério:** manter **apenas** se passar a usar `research.evaluate()` (fora da amostra + walk-forward); na forma atual, fundir em MULTIVERSE ou reescrever.

### 13 — MULTIVERSE
- **Contribuição:** único quantificador de cauda — Monte Carlo com 10 000 simulações (`seed=0`) sobre retornos de operações: probabilidade de perda, p5, drawdown p95; ou cenários de preço (p1/p99) quando há poucas operações.
- **Risco:** a simulação alimenta-se das operações do backtest SMA 10/30 — se a estratégia de base for má, o Monte Carlo quantifica com precisão a distribuição de uma má estratégia. E `seed=0` fixo significa uma única realização do sorteio.
- **Redundância:** com CHRONOS (mesma fonte) e EINSTEIN (distribuição/incerteza).
- **Erros:** desempenho **não verificado**. Nenhum erro de cálculo encontrado por leitura; as limitações são propagadas do módulo (`assumptions/limitations`).
- **Ablação:** retirar MULTIVERSE; medir decisões tomadas sem informação de cauda e o drawdown realizado subsequente. **Critério:** manter se a informação de cauda evitar entradas antes de drawdowns (reduzir drawdown realizado em ≥ 10% sem reduzir retorno); se nunca travar uma decisão, ligar a saída a um travão explícito ou fundir em CHRONOS.

### 14 — NEURAL
- **Contribuição:** único modelo preditivo treinado — regressão logística de base, com acerto no teste vs. referência da maioria e probabilidade de alta.
- **Risco:** a probabilidade devolvida é **não calibrada** (o próprio relatório o declara) e a função admite “não supera a referência; não usar” quando não há vantagem. Sem calibração, a probabilidade não pode dimensionar posições nem decidir.
- **Redundância:** com TREND (direção) e EINSTEIN (significância).
- **Erros:** desempenho **não verificado** — não há registo histórico de acerto fora da amostra. Por leitura, não há comparação simples-vs-avançado, monitorização de degradação nem treino contínuo, apesar de prometidos no YAML.
- **Ablação:** retirar NEURAL; medir decisões em que a probabilidade de alta divergia do sinal TREND. **Critério:** manter só se a acurácia fora da amostra superar a referência de forma estável em janelas sucessivas; se `edge` for falso na maioria dos ciclos, confirmar que o agente responde “não usar” — e que ninguém usa na mesma.

### 15 — GUARDIAN
- **Contribuição:** controlo de risco central — património, drawdown vs. pico, objeção quando o drawdown atinge `limits.max_drawdown_pct`.
- **Risco:** **a objeção pode não travar nada.** A função reporta; a ferramenta declarada `risk_halt` não é invocada nela; nos arquivos lidos, nada prova que a objeção vire `HALT`/`WAIT` fora do ciclo mínimo (onde o travão é outro). Um travão que só escreve é um relatório, não um travão.
- **Redundância:** **alta** com CAPITAL e SHIELD (mesmo `portfolio_read`, mesmo património).
- **Erros:** desempenho **não verificado** — não há registo de nenhum bloqueio solicitado ou executado. Erro de desenho com evidência: função de reporte sem ação associada.
- **Ablação:** **não retirar sem substituto.** Teste de cobertura: simular drawdown no limite e confirmar que a objeção aparece **e** que a decisão vira `HALT`/`WAIT`. **Critério:** se a objeção nunca travar uma decisão, o travão está desligado — defeito a corrigir, não redundância a podar.

### 16 — CAPITAL
- **Contribuição:** exposição % do património e nº de ativos — a fotografia mais curta do portfólio.
- **Risco:** a função tem uma linha; distribuição por ativo e concentração, prometidas no YAML, não têm implementação. Uma concentração perigosa num único ativo é invisível a este agente.
- **Redundância:** **alta** com GUARDIAN e SHIELD.
- **Erros:** desempenho **não verificado**. Erro de desenho com evidência: mandato (concentração) sem código.
- **Ablação:** retirar CAPITAL; medir decisões de dimensionamento (quantidade por ordem). **Critério:** fundir em GUARDIAN como campo (“exposição %”) se a remoção não mudar nenhuma decisão nem quantidade em 30+ ciclos; manter separado só se passar a calcular concentração por ativo.

### 17 — SHIELD
- **Contribuição:** PnL % da posição aberta sobre o custo médio — o único olhar por posição (os outros olham o portfólio todo).
- **Risco:** sem posição, responde “sem posição” (correto); com posição, só reporta o PnL — perdas, limites e mecanismos de proteção, prometidos no YAML, não têm implementação.
- **Redundância:** **alta** com GUARDIAN (drawdown/limites) e CAPITAL (exposição).
- **Erros:** desempenho **não verificado** — não há registo de nenhuma saída acionada por PnL.
- **Ablação:** retirar SHIELD; medir saídas `CLOSE` atrasadas (PnL a deteriorar-se sem saída). **Critério:** fundir em GUARDIAN como campo (“PnL da posição %”) se a remoção não atrasar nenhuma saída; manter se o PnL por posição for gatilho de alguma saída.

### 18 — SENTINEL
- **Contribuição:** único alarme de integridade — lacunas nos últimos 200 candles e cotações atrasadas.
- **Risco:** cobertura parcial — APIs, saldos divergentes, ordens duplicadas e comportamentos anormais, prometidos no YAML, não são verificados nesta função. Um sistema pode estar a decidir sobre saldos errados com o SENTINEL a dizer “dados íntegros”.
- **Redundância:** baixa hoje; sobreposição futura com ARGUS (27).
- **Erros:** desempenho **não verificado** — não há registo de nenhum alarme emitido. Por leitura, a verificação existente é correta (lacunas + idade da cotação vs. `max_data_age_seconds`).
- **Ablação:** **não retirar sem substituto.** Teste de cobertura: injetar lacunas e atraso e confirmar que a decisão vira `WAIT`/`HALT`. **Critério:** se decisões sobre dados estragados continuarem, o alarme não está ligado à decisão — defeito a corrigir.

### 19 — SUPERVISOR
- **Contribuição (desenho):** consolidar relatórios — qualidade, atualidade, divergências, confiabilidade, lacunas, evidências duplicadas.
- **Risco:** **não há implementação lida.** Sem `pipeline.py`, não se sabe como consolida, como pondera, nem se deteta duplicados. O risco específico é a “lavagem de consenso”: a mesma evidência, repetida por vários analistas, parecer mais forte do que é — o próprio YAML avisa “não confunda consenso com certeza”, mas nada no código lido impõe isso.
- **Redundância:** com STRATEGIST, MAGNUS (três camadas LLM) e AUDITOR (qualidade).
- **Erros:** desempenho **não verificado**; implementação **não verificada**. Não é possível afirmar que o SUPERVISOR alguma vez tenha detetado uma divergência.
- **Ablação:** retirar SUPERVISOR (STRATEGIST lê os relatórios brutos); medir qualidade das decisões e nº de divergências detetadas. **Critério:** manter só se a consolidação detetar divergências/duplicados que mudem ≥ 5% das decisões; senão, fundir em STRATEGIST.

### 20 — CHALLENGER
- **Contribuição (desenho):** único contrapeso — procurar motivos pelos quais a conclusão predominante está errada. Sem ele, o executivo é uma câmara de eco.
- **Risco:** **duas versões divergentes.** Por desenho LLM (Sonnet 5.5), contesta riscos ocultos/manipulação/correlações falsas; no ciclo mínimo lido, é uma lista determinística de 2 objeções (SMA100, volume). Não se sabe qual versão decide em produção — **não verificado**.
- **Redundância:** parcial com EINSTEIN (correlações falsas/significância). É anti-redundante por função: existe para discordar.
- **Erros:** desempenho **não verificado** — não há registo de nenhuma contestação aceite ou rejeitada, nem do seu efeito.
- **Ablação:** **não retirar sem substituto.** Retirar CHALLENGER; medir taxa de `BUY` sem objeções e o desempenho dessas entradas. **Critério:** se as entradas sem objeção tiverem pior retorno fora da amostra que as entradas com objeção ultrapassada, o contrapeso tem valor; se as objeções determinísticas nunca travarem nada, ligar o LLM ou redefinir o papel.

### 21 — STRATEGIST
- **Contribuição (desenho):** comparar oportunidades e recomendar ao CEO, incluindo a opção de não operar.
- **Risco:** **não há implementação lida** — é a camada intermédia de três (SUPERVISOR → STRATEGIST → MAGNUS) sem evidência de que acrescente uma decisão distinta. Cada camada LLM custa tokens, latência e um ponto de falha de formato.
- **Redundância:** **alta** com SUPERVISOR e MAGNUS.
- **Erros:** desempenho **não verificado**; implementação **não verificada**.
- **Ablação:** retirar STRATEGIST (MAGNUS lê SUPERVISOR + CHALLENGER); medir mudança de decisão e qualidade. **Critério:** fundir em MAGNUS se mudar < 3% das decisões; manter só se a recomendação divergir de MAGNUS em casos documentados e essas divergências melhorarem o resultado fora da amostra.

### 22 — MAGNUS
- **Contribuição (desenho):** autoridade única de decisão (`BUY, SELL, HOLD, WAIT, CLOSE, CANCEL, HALT`), com justificativa, evidências, incertezas e validade; `WAIT` sem evidência; sem chaves de corretora; sem ultrapassar o motor de risco.
- **Risco:** **a decisão por LLM não tem implementação lida** — a decisão lida de ponta a ponta é por regras em `cycle.py`. O custo da camada LLM (Sonnet 5.5, 700 tokens de saída, 120 000/dia) não tem retorno demonstrado. O gateway mitiga um risco (números inventados → `WAIT`), mas não prova valor.
- **Redundância:** em *papel*, nenhuma (só ele decide); em *camadas*, alta com SUPERVISOR/STRATEGIST.
- **Erros:** desempenho **não verificado** — não há registo de decisões, justificativas ou taxas de `WAIT`/`HALT`.
- **Ablação:** não aplicável como remoção. Teste equivalente: **substituir** a decisão LLM pela decisão por regras de `cycle.py` e comparar taxa de `WAIT`, retorno fora da amostra, drawdown e nº de `HALT`. **Critério:** manter o LLM só se superar as regras fora da amostra com margem que justifique custo + latência + risco de formato inválido.

### 23 — EXECUTOR
- **Contribuição (desenho):** único envio ao simulador — só decisões aprovadas pelo risco; gestão de ordens, cancelamentos, execuções parciais, identificadores, conciliação e histórico.
- **Risco:** **não há implementação lida** (`simulation/broker.py` e `pipeline.py` fora do âmbito). Sem conciliação verificada, nada garante que cada decisão aprovada gere exatamente uma ordem — o risco de ordem duplicada é precisamente o que SENTINEL deveria detetar e AUDITOR rever.
- **Redundância:** baixa; único com `simulated_broker`.
- **Erros:** desempenho **não verificado** — não há registo de nenhuma ordem, execução parcial ou duplicado.
- **Ablação:** não retirar. Teste equivalente: **auditoria de conciliação** — em 100 ciclos simulados, verificar se cada decisão aprovada gera exatamente uma ordem, com identificador e histórico. **Critério:** falha se houver 1 ordem duplicada, sem identificador ou sem registo.

### 24 — AUDITOR
- **Contribuição (desenho):** investigar operações concluídas — causas de perdas/ganhos, erros, desempenho por agente e estratégia, custo de APIs, eficiência — e produzir relatórios diários/semanais/mensais com melhorias.
- **Risco:** **é o papel mais importante para este documento e o que menos existe.** Sem implementação nos arquivos lidos, não há medição de desempenho de nenhum agente — é por isso que todas as fichas acima dizem “não verificado”. Um sistema que não se audita não aprende; apenas repete.
- **Redundância:** com SUPERVISOR (qualidade) e com os futuros SHERLOCK (25) e JUDGE (32) — sobreposição de mandato, não de implementação, porque nenhuma existe ainda.
- **Erros:** desempenho **não verificado**; não há nenhum relatório lido. Não é possível afirmar que alguma perda tenha sido investigada.
- **Ablação:** não aplicável como remoção de ciclo (não participa da decisão). Teste de cobertura: após N ciclos simulados, verificar se AUDITOR produz (a) atribuição de cada perda a uma causa, (b) desempenho por agente, (c) custo de APIs. **Critério:** se não produzir nenhum dos três, o papel é só um título — implementar (ou delegar a SHERLOCK/JUDGE) antes de falar em “melhoria contínua”.

## 3. Os 8 novos especialistas — já existe vs. novo (resumo da Fase 05)

Verificação por API do GitHub em 13/12/2026: `search_code` devolveu `total_count: 0` para SHERLOCK, DARWIN, ARGUS, TEMPEST, REGIME, VALIDATOR, COST e JUDGE (com `incomplete_results: true` — evidência indicativa); os 8 YAMLs `config/agents/25_sherlock.yaml` … `32_judge.yaml` deram “ficheiro não existe”; `config/agents/` tem exatamente 24 arquivos (01–24); nenhuma das 18 funções de `analysts.py` tem estes nomes. **Veredito: os 8 são novos.** Sobreposições parciais já existentes (não confundir com “já existe”): SHERLOCK ← AUDITOR (mandato, sem implementação) + `research.evaluate()`; DARWIN ← `research.py:GRIDS` + `evaluate()` (só escolha em grelha, sem evolução); ARGUS ← SENTINEL + `find_gaps`; TEMPEST ← MULTIVERSE + CHRONOS; REGIME ← ATLAS/EINSTEIN (menção, sem classificador); VALIDATOR ← `research.evaluate()` (holdout 30%, walk-forward) + EINSTEIN; COST ← `gateway._cost/usage()` + `cost_sensitivity`; JUDGE ← SUPERVISOR + CHALLENGER + MAGNUS + AUDITOR (sem pontuação). Desenho completo de cada um (missão, entradas, saídas, métricas, guardrails, dependências) em `AGENT_AUDIT.md` § 6.3. Guardrails comuns: só pesquisa/simulação, sem alterar o motor de risco oficial, sem executar ordens reais, sem acesso a credenciais. Nota de implementação: `registry.py:AgentConfig` limita `number` a 1–24 — numerar 25–32 exige alterar o código.

## 4. Protocolo de ablação (resumo operacional)

1. Congelar símbolo, intervalo, janela, limites e `seed`.
2. Retirar **um agente por vez** (controlos de risco e execução: teste de cobertura, nunca remoção sem substituto).
3. Medir sempre: taxa de mudança de decisão, nº de ordens simuladas, retorno fora da amostra (holdout 30%), drawdown máximo, taxa de `WAIT` justificado, tokens/custo de IA, latência, taxa de `sem_dados`.
4. Decidir: **manter** se a remoção piorar retorno/drawdown fora da amostra ou mudar > 5% das decisões; **fundir** se mudar < 3% das decisões em ≥ 100 ciclos; **remover/suspender** se responder `sem_dados` em > 50% dos ciclos.
5. Registar tudo. Sem registo, a ablação é opinião — e é exatamente essa a lacuna que o AUDITOR (24) devia preencher.

## 5. Prioridades de medição

1. **TREND (07)** — teste de ablação prioritário: o sistema inteiro depende de uma regra.
2. **GUARDIAN/SHIELD/SENTINEL (15/17/18) + CHALLENGER (20)** — testes de cobertura: confirmar que os travões travam.
3. **MAGNUS (22) vs. regras** — o LLM justifica o seu custo?
4. **EXECUTOR (23)** — auditoria de conciliação antes de mais simulações em volume.
5. **AUDITOR (24)** — implementar a medição; sem ela, este documento continuará a dizer “não verificado” em todas as linhas.

---
*Documento de staging em `~/workspace/quant-research-lab/AGENTS_PERFORMANCE.md`. Não foi feito push. Fontes: arquivos listados em `AGENT_AUDIT.md` § 1, lidos via API do GitHub em 13/12/2026, `main b1ca974`.*
