# MARKET_RESEARCH — Pesquisa Internacional: 10 Projetos de Trading Quantitativo / Multiagente

**Projeto:** Palácio Quant AI — Palácio Digital / Isaac Ariel (GitHub: zaacariel222)
**Programa:** QUANT RESEARCH LAB
**Data da consulta:** 13/12/2026
**Idioma:** pt-BR
**Âmbito:** somente leitura web (`browser.search` / `browser.open`). Nenhum código externo foi executado, nenhum serviço foi contratado, nenhum dinheiro real foi usado.
**Destino:** staging em `~/workspace/quant-research-lab/` — NÃO fazer push a partir daqui sem decisão do orquestrador. Branch `muse/quant-research-lab` criada em 13/12/2026 a partir de `main b1ca974` (informação da FASE 05).

## Contexto verificado do Palácio Quant AI (13/12/2026)

- Backend: `zaacariel222/palacio-quant-ai`, público, `main b1ca974`.
- Sistema multiagente financeiro, 24 agentes, backend Python/FastAPI, simulação, dados Binance.
- Frontend informado `zaacariel222/palacio-quant-ai-9174984f`: API retornou 404 — não acessível / não verificado.
- Quant Arena prevista com 10.000 USDT virtual; pesquisa em branch independente, sem modificar `main`.

## Aviso — como ler este documento

1. **Resultado divulgado ≠ resultado comprovado.** Um número publicado num README, artigo ou blog é um relato dos autores, não uma garantia. Só é tratado aqui como "reproduzível" quando há código, dados, versão, sementes e procedimento suficientes para outra pessoa repetir — e, idealmente, uma reprodução independente.
2. **Nenhum projeto abaixo promete rentabilidade futura.** Todos os que têm aviso explícito dizem que são para pesquisa/educação. Sharpe, retorno acumulado e drawdown citados são históricos, de janelas específicas, e não devem ser extrapolados.
3. **"Não verificado" significa exatamente isso:** o ponto foi procurado nas fontes consultadas em 13/12/2026 e não foi confirmado — não é uma afirmação de que não exista.
4. **Licença ≠ custo total.** Licença de código não inclui custos de dados de mercado, API de LLM, corretora/exchange, servidor e taxas. Licenças copyleft (GPL/LGPL) têm obrigações diferentes das permissivas (MIT/Apache-2.0) — ver §11 e a tabela comparativa.
5. Versões e estrelas citadas são fotografias de 13/12/2026, a partir das fontes secundárias/oficiais consultadas; podem já ter mudado. Verificar a versão pinada antes de qualquer adoção.

## Metodologia

- Fontes primárias preferidas: repositório GitHub, documentação oficial, artigo no arXiv.
- Fontes secundárias usadas quando a primária não bastava para licença, limitação ou reprodução: revisões independentes datadas (ex.: `python.financial`, `backtestscore.com`, `fincodelabs.com`, `stockmarketstack.com`, `cryptomarkets.tools`), sempre identificadas como tal.
- Para cada projeto foram cobertos, quando aplicável: arquitetura, métodos de aprendizagem, sistemas multiagentes, modelos matemáticos, sistemas de memória, validação estatística, gestão de risco, limitações conhecidas, resultados reproduzíveis vs. apenas divulgados, licença de utilização comercial.
- Quando um item não se aplica (ex.: "memória" num motor de execução), isso é dito explicitamente em vez de inventar um equivalente.

---

## 1. TradingAgents — Tauric Research / UCLA

**Repositório:** https://github.com/TauricResearch/TradingAgents
**Artigo:** Xiao, Sun, Luo & Wang, *TradingAgents: Multi-Agents LLM Financial Trading Framework*, arXiv:2412.20138 (v1 28/12/2024; v7 03/06/2025; apresentado como oral em Multi-Agent AI in the Real World / AAAI 2025, segundo revisões consultadas).
**Licença:** Apache-2.0 (segundo revisão independente; confirmar no ficheiro `LICENSE` do commit pinado antes de usar).

### Arquitetura utilizada
Firma de trading simulada em pipeline LangGraph, em 4 etapas, com 2 debates limitados:
1. **Analistas (paralelo):** Market (preço + indicadores técnicos), Sentiment (headlines, StockTwits, Reddit), News (empresa, global, macro) e Fundamentals (demonstrações, insider trades). Cada um com histórico de mensagens próprio e ferramentas próprias.
2. **Debate bull vs. bear:** investigadores bull e bear alternam por `max_debate_rounds` (predefinição: 1); Research Manager julga e escreve um plano de investimento com rating.
3. **Trader:** transforma o plano numa proposta concreta de transação (timing e magnitude).
4. **Equipa de risco + Portfolio Manager:** três analistas de risco (Aggressive, Conservative, Neutral) debatem; o Portfolio Manager decide o rating final (em versões recentes: escala de 5 níveis — Buy, Overweight, Hold, Underweight, Sell).
- **Dois níveis de modelo:** `deep_think_llm` (modelo de fronteira/raciocínio, para Research Manager e Portfolio Manager) e `quick_think_llm` (modelo barato, para recolha/resumo). Suporta 15+ fornecedores de LLM, incluindo Ollama local, segundo a documentação/revisões.
- Comunicação por **documentos estruturados** (relatórios) no estado global, não por diálogo livre ilimitado — diálogo livre só nos dois debates, com número fixo de rondas, colapsado depois pelo facilitador. É o padrão "especialização por papéis + funil hierárquico de decisão".

### Métodos de aprendizagem
- **Não há treino de modelo próprio.** É um sistema de *prompting* / orquestração de LLMs pré-treinados (no artigo: `gpt-4o-mini`, `gpt-4o`, `o1-preview`; versões mais recentes usam modelos GPT-6 por predefinição, segundo revisão de outubro/2026 — não verificado diretamente no repositório nesta tarefa). Padrão ReAct (raciocinar, depois agir com ferramentas) por agente.
- Não há RL, gradient boosting ou rede neural treinada no projeto — a "aprendizagem" é por reflexão textual sobre decisões passadas (ver Memória).

### Sistemas multiagentes
- Sim — é o caso de referência. 7 papéis especializados no artigo (4 analistas, investigador, trader, gestor de risco) + gestor de fundo/facilitadores; contagens de 11 agentes nomeados em revisões de versões mais recentes, conforme a decomposição bull/bear e risco triplo. O valor está na decomposição e no debate adversarial como porta de qualidade, não num consenso ingénuo.

### Modelos matemáticos
- Indicadores técnicos clássicos (ex.: 60 indicadores por ativo no dataset do artigo), análise fundamentalista e de sentimento via ferramentas. Não há modelo matemático proprietário de preço/risco no núcleo: a decisão final é textual/qualitativa do LLM, convertida em rating.
- Métricas de avaliação: retorno acumulado (CR), retorno anualizado (ARR), Sharpe Ratio (SR) e Maximum Drawdown (MDD).

### Sistemas de memória
- Sim — e é um dos pontos mais aproveitáveis. Cinco agentes (Bull, Bear, Trader, Research Manager, Portfolio Manager) têm memória persistente própria, com índice **BM25** (não embeddings). Após cada decisão, o resultado realizado (retorno bruto e alfa vs. SPY) é registado em `~/.tradingagents/memory/trading_memory.md`; na corrida seguinte, decisões recentes e lições entre tickers são injetadas no prompt do Portfolio Manager, com reflexão gerada.
- Limite: memória textual/BM25 por palavras-chave, sem memória vetorial semântica, sem versionamento formal de lições nem teste de que a reflexão melhora de facto o desempenho fora da amostra.

### Validação estatística
- Fraca, pelos próprios critérios do artigo. Backtest de **01/01/2024 a 29/03/2024 (~3 meses, ~60 dias de negociação por ticker)**, apenas 3 tickers reportados na Tabela 1 (AAPL, GOOGL, AMZN), contra baselines buy-and-hold, MACD, KDJ+RSI, Zero Mean Reversion e SMA.
- **Não há, no artigo, teste de significância, intervalo de confiança, walk-forward, validação fora da amostra multi-regime, nem modelação explícita de custos de transação/slippage/impacto** — segundo as revisões críticas consultadas; o texto do artigo não menciona custos, slippage ou impacto de mercado na Tabela 1.
- Os próprios autores colocam nota de rodapé: o Sharpe mais alto excede o intervalo empírico esperado (SR > 2 muito bom, > 3 excelente) e atribuem-no a poucos pullbacks no período; dizem reportar fielmente após verificar as sequências de decisão.
- Contaminação/look-ahead por LLM: um LLM pré-treinado pode já "conhecer" o período 2024 — risco real, não quantificado no artigo. Uma pré-registração de replicação (dez/2026) nota ainda que **o código que produziu a Tabela 1 nunca foi publicado**, pelo que a Tabela 1, por si só, não é diretamente reproduzível a partir do repositório.

### Gestão de risco
- Debate de risco triplo (agressivo/conservador/neutro) + Portfolio Manager. É risco **discursivo/qualitativo** (argumentos, níveis de risco, sizing orientativo no sumário), não um motor de risco com limites rígidos codificados (ex.: sem prova de hard stop, limite de exposição ou kill-switch no núcleo descrito).
- Não há gestão de carteira multi-ativo com otimização formal no artigo original.

### Limitações conhecidas
- Custo: **11 chamadas LLM + 20+ chamadas de ferramentas por previsão, por ativo, por dia** — foi isso que limitou o backtest a 3 meses. Custo e latência inviabilizam, sem otimização, backtests longos.
- Não-determinismo: desempenho varia com modelo backbone, temperatura, período e qualidade dos dados (aviso do próprio README).
- Janela curta, um só regime (rally de tech no 1T2024), 3 ativos — não generaliza.
- Não é um bot de trading: não executa ordens; é framework de pesquisa. O README diz explicitamente que não é aconselhamento financeiro/investimento.

### Resultados reproduzíveis vs. apenas divulgados
- **Apenas divulgado (não reproduzível a partir do que foi publicado):** Tabela 1 do artigo — AAPL CR 26,62% / ARR 30,50% / SR 8,21 / MDD 0,91%; GOOGL 24,36% / 27,58% / 6,39 / 1,69%; AMZN 23,21% / 24,90% / 5,60 / 2,11%; buy-and-hold AAPL −5,23%. Estes números são históricos, de uma janela favorável, e o Sharpe 5,60–8,21 deve ser lido como **artefacto de janela curta/regime**, não como alfa estável — os próprios autores sinalizam isso.
- **Reproduzível (em princípio):** a arquitetura/orquestração (o repositório permite correr o pipeline e obter decisões/relatórios), o formato de memória e o protocolo de debate. Mas reproduzir a *decisão* exige mesmo modelo, mesma temperatura, mesmas ferramentas/dados e mesmo custo — e mesmo assim o LLM é não-determinístico. Não foi encontrada, até 13/12/2026, uma replicação independente publicada da Tabela 1.
- **Veredito:** aproveitar o desenho; não citar os retornos/Sharpe como evidência de rentabilidade.

### Licença de utilização comercial
- **Apache-2.0** (permissiva: uso, modificação e distribuição comercial permitidos, com aviso de copyright e sem garantia; inclui concessão de patente). Atenção: a licença cobre o código, não os modelos LLM (OpenAI/Anthropic/etc. têm termos e custos próprios), nem os dados (Yahoo/financeiros/notícias têm termos próprios). Uso comercial do *framework* é permitido; uso comercial como "consultoria de investimento" é outra questão regulatória e não é coberta pela licença.

---

## 2. FinRL — AI4Finance Foundation

**Repositório:** https://github.com/AI4Finance-Foundation/FinRL (antes AI4Finance-LLC/FinRL-Library)
**Artigo:** Liu et al., *FinRL: A Deep Reinforcement Learning Library for Automated Stock Trading in Quantitative Finance*, NeurIPS 2020 DRL Workshop, arXiv:2011.09607.
**Sucessor:** FinRL-X / FinRL-Trading (Apache-2.0, segundo o README atual) — o README do FinRL original redireciona novos utilizadores para o FinRL-X para produção.
**Licença:** MIT.

### Arquitetura utilizada
- **Três camadas:** (1) ambientes de mercado, (2) agentes DRL, (3) aplicações financeiras (stock trading, portfolio allocation, crypto, high-frequency).
- Pipeline **train–test–trade** (`train.py`, `test.py`, `trade.py`). Ambientes estilo OpenAI Gym/Gymnasium: estado = preços, posições, indicadores técnicos; ação = quantidade a comprar/vender por ticker; recompensa = variação do valor da conta (com penalizações configuráveis).
- Dados: Yahoo Finance (predefinição), Alpaca, WRDS, etc.; mercados no artigo: NASDAQ-100, DJIA, S&P 500, HSI, SSE 50, CSI 300.

### Métodos de aprendizagem
- **Deep Reinforcement Learning:** DQN, DDPG (incl. Adaptive/Multi-Agent DDPG), PPO, SAC, A2C, TD3 — via Stable-Baselines3, ElegantRL e RLlib, com hiperparâmetros afinados. Não há LLM.
- O agente aprende por exploração/explotação contra o simulador. Recompensas comuns: variação do valor da conta, com aversão ao risco e custos incorporados no ambiente.

### Sistemas multiagentes
- Parcial: Multi-Agent DDPG está listado no artigo; não é um sistema multiagente organizacional como TradingAgents (sem debate, papéis ou gestor). A maior parte dos tutoriais usa **um** agente por carteira. Não verificado um sistema multiagente maduro/produtivo no repositório clássico.

### Modelos matemáticos
- Simulador time-driven com fricções: custo de transação, liquidez e grau de aversão ao risco do investidor. Índice de turbulência (turbulence index) e indicadores MACD, RSI, VIX no tutorial 2026.
- Baseline de comparação: otimização média-variância (Markowitz) e índice (DJIA).

### Sistemas de memória
- **Não há sistema de memória episódica/semântica próprio.** A "memória" é a do algoritmo RL: replay buffer / rede neural (pesos) e, em alguns algoritmos, memória de transições. Não há log de reflexões textuais nem BM25/vetorial. É preciso não confundir replay buffer com memória de decisões auditável.

### Validação estatística
- O artigo e os tutoriais usam divisão treino/teste e backtest com métricas (retorno, Sharpe, drawdown). **Mas:** o tutorial clássico usava a lista atual do Dow 30 aplicada retroativamente a 2014 — **viés de sobrevivência**, só corrigido por fix de constituintes point-in-time em outubro/2026, segundo revisões independentes. Isso mostra que resultados anteriores devem ser relidos com cautela.
- O modelo de execução do tutorial é simples: ordem executada ao fecho da barra observada, custo fixo de 0,1% por lado, **sem atraso de próxima barra, sem spread, sem slippage, sem impacto e sem fills parciais**. É um simulador de aprendizagem, não um simulador de execução realista.
- Reprodutibilidade exige: commit/versão, lockfile, snapshot de dados, universo point-in-time, timestamps das features, parâmetros do ambiente, recompensa, hiperparâmetros e sementes — e várias sementes, não só a melhor corrida. A documentação/revisões recomendam exatamente isso.

### Gestão de risco
- No ambiente: custo, liquidez, aversão ao risco, índice de turbulência como sinal de regime. Não há, no FinRL clássico, controlos de risco ao nível da ordem/carteira (limites de posição, drawdown kill-switch) como produto — revisões notam que o live trading é suporte básico Alpaca sem controlos de risco ao nível da ordem. O risco é, sobretudo, um termo da recompensa/ambiente.

### Limitações conhecidas
- Projeto de educação/benchmarking/prototipagem, não de produção (declaração do próprio README). Desenvolvimento novo no FinRL-X.
- Empacotamento com problemas (wheel PyPI sem dependências declaradas; pins antigos de yfinance/ccxt), 300+ issues/PRs abertos (segundo revisões de 2026), docs ainda em 0.3.1 em parte do site.
- RL financeiro é propenso a overfitting, instabilidade entre sementes e sensibilidade à recompensa/escala de ação (`hmax`, conversão para ações inteiras, regras de caixa/short).
- Yahoo Finance limitado (2.000 pedidos/hora, segundo revisões).

### Resultados reproduzíveis vs. apenas divulgados
- **Reproduzível (procedimento):** o tutorial 2026 (v0.3.8, 20/03/2026) — descarrega Dow 30 do Yahoo, treina 5 agentes (A2C, DDPG, PPO, TD3, SAC) por 20.000 timesteps cada em 2014–2025 e faz backtest de 01/01 a 20/03/2026 vs. média-variância e DJIA — é um procedimento repetível, com código e dados públicos. Os números exatos desse tutorial não são citados aqui como resultado do Palácio, porque dependem de sementes/versão de dados.
- **Apenas divulgado:** retornos/Sharpe de artigos/tutoriais antigos sem sementes, sem universo point-in-time e sem custos realistas — devem ser tratados como demonstração de que o pipeline corre, não como evidência de estratégia lucrativa.
- **Veredito:** bom para aprender RL financeiro e comparar algoritmos no mesmo ambiente; mau como prova de rentabilidade.

### Licença de utilização comercial
- **MIT** (permissiva; uso comercial permitido, manter aviso de copyright). O FAQ do projeto, segundo revisões, confirma uso comercial. Atenção: a licença MIT cobre o código, não o nome/logo "FinRL" (marca registada, segundo revisões) nem os dados. O FinRL-X sucessor é Apache-2.0.

---

## 3. Freqtrade — freqtrade/freqtrade

**Repositório:** https://github.com/freqtrade/freqtrade
**Site/docs:** https://www.freqtrade.io
**Licença:** GPL-3.0.

### Arquitetura utilizada
- Bot de crypto em **Python (3.11+)**, CLI única com 30+ subcomandos (`trade`, `backtesting`, `hyperopt`, `download-data`, `webserver`, `edge`, etc.). Uma mesma classe de estratégia (`IStrategy`, com `populate_indicators()` / sinais de entrada/saída) serve para backtest, dry-run e live.
- Execução via **CCXT** (14+ exchanges testadas oficialmente, spot e futuros). Estado operacional em SQLite; controlo por Telegram, API REST e FreqUI (dashboard web).
- **FreqAI:** submódulo de ML adaptativo que retreina modelos em janela deslizante durante a execução.

### Métodos de aprendizagem
- Base: estratégias por regras/indicadores (pandas, TA-Lib) — sem ML obrigatório.
- **Hyperopt:** otimização de hiperparâmetros (Optuna, sampler NSGA-III) sobre o espaço da estratégia, com funções de perda personalizáveis (Sharpe, MaxDrawDown, Calmar).
- **FreqAI:** LightGBM, CatBoost, PyTorch (incl. CNN) e agentes RL, com retreino periódico (`train_period_days`). Emite previsões como colunas extra; a estratégia decide o que fazer com elas. Não é um "sinal pronto".

### Sistemas multiagentes
- **Não.** Um bot, uma estratégia (multi-par, com `max_open_trades` partilhado). Não há debate, papéis ou coordenação multiagente. Multi-par não é multiagente.

### Modelos matemáticos
- Indicadores técnicos, ROI table, stoploss / trailing stoploss, position sizing. Métricas de backtest: Sharpe, Sortino, Calmar, max drawdown, win rate, profit factor, etc.
- Modelo de execução do backtest (documentado e honesto): entradas ao **open da próxima vela**, saídas ao open seguinte, **slippage zero** se o preço estiver dentro do high-low da vela, stops executados exatamente ao preço do stop (mesmo com gap).

### Sistemas de memória
- **Não há sistema de memória de decisões.** Há persistência de trades/estado em SQLite e logs. FreqAI retreina com dados recentes (janela), mas não há memória episódica, reflexão ou BM25. Não verificado qualquer módulo de memória de longo prazo.

### Validação estatística
- Pontos fortes raros no retalho: publica a lista explícita de pressupostos do backtest, impõe fills no open da próxima vela, corta janela de arranque declarada, e tem dois comandos de deteção de viés — **`lookahead-analysis` e `recursive-analysis`** — que a maioria dos motores não tem.
- Pontos fracos: o backtest entrega o intervalo inteiro a `populate_*()` de uma só vez — **não impõe a fronteira de informação**; a fuga de look-ahead depende da disciplina do autor. O `lookahead-analysis` só verifica sinais acionados (falsos negativos possíveis) e pode ter falsos positivos. **Não há módulo nativo de walk-forward**; tem de ser feito por script. Hyperopt com 1.000–2.000 avaliações sem penalização por nº de testes, sem validação cruzada e sem Sharpe deflacionado é uma armadilha de overfitting — a própria documentação avisa que parâmetros mais precisos que 0,001 "geralmente resultam em overfitting".
- Pairlists automáticas (`VolumePairList`, etc.) usam os pares de **hoje** — backtest de 2021 com pares de hoje perde tokens que foram a zero (**viés de sobrevivência**).

### Gestão de risco
- Stoploss (incl. `stoploss_on_exchange`, desligado por predefinição — se ligado, o stop sobrevive a queda do processo), trailing stop, ROI, `max_open_trades`, stake por trade, proteções/cooldowns. Gestão de risco é por estratégia/configuração, não um Risk Engine independente com hard gates.

### Limitações conhecidas
- **Só crypto.** Sem ações, forex ou futuros tradicionais. Sem dados próprios: é preciso descarregar velas da exchange; profundidade histórica limitada pela API.
- Modelo de execução otimista: slippage zero, impacto zero, sem cap de participação, stops com gap executados ao preço do stop.
- Live e backtest não selecionam pares da mesma forma.
- Margin documentado como indisponível (segundo revisões); alavancagem assume conta exclusiva.
- Exemplos de estratégias servem para mostrar a API, não para lucrar. README: "for educational purposes only; USE AT YOUR OWN RISK; always start with Dry-Run".

### Resultados reproduzíveis vs. apenas divulgados
- **Reproduzível:** o procedimento de backtest/dry-run (dados descarregados, estratégia pinada, config pinada, `backtesting --strategy ... --timeframe ...`) é repetível e gera JSON + gráficos em `backtest_results/`. É o projeto mais honesto desta lista sobre os seus próprios pressupostos.
- **Apenas divulgado / não é resultado:** não há estratégia oficial lucrativa publicada; qualquer retorno divulgado por terceiros com Freqtrade é da estratégia do autor, não do Freqtrade. Não citar "Freqtrade lucra X%" — não existe tal número oficial.
- **Veredito:** melhor referência desta lista para *higiene de backtest* (análise de look-ahead, fills explícitos). Não copiar o modelo de execução otimista.

### Licença de utilização comercial
- **GPL-3.0 (copyleft forte).** Uso privado/interno (correr o seu bot no seu servidor, sem distribuir) não obriga a publicar nada. **Mas distribuir** software que inclua/modifique Freqtrade obriga a libertar o código-fonte sob a mesma licença. Para um produto proprietário fechado (ex.: Palácio Quant AI distribuído como SaaS/produto com código Freqtrade embutido), isto é um bloqueio jurídico — é preciso análise jurídica antes de qualquer incorporação. Não há licença comercial alternativa nem tier pago; FreqAI "não vende sinais e não tem token".

---

## 4. Hummingbot — Hummingbot Foundation

**Repositório:** https://github.com/hummingbot/hummingbot
**Site/docs:** https://hummingbot.org
**Licença:** Apache-2.0 (cliente e Gateway). Condor (harness de IA) MIT; API MIT — segundo revisões de 2026; confirmar por repositório.

### Arquitetura utilizada
- Framework Python (com Cython) para market-making / trading algorítmico em CEX e DEX. Duas gerações em simultâneo:
  - **V1 (legado):** templates — Pure Market Making, Avellaneda Market Making, Cross-Exchange Market Making, Perpetual MM, AMM arbitrage, spot-perpetual arbitrage, hedge, liquidity mining.
  - **V2 (atual):** estratégias componíveis — **Controller** (decide) + **Executor** (gere ciclo de vida da ordem: position, DCA, grid, order, TWAP, XEMM, arbitrage, LP). Controladores reutilizáveis, configuráveis e ajustáveis em live.
- **Scripts:** ficheiros Python únicos para prototipagem.
- **Conectores padronizados:** 50+ conectores (26 spot + 20 perpétuos no repo, segundo revisões; CLOB CEX, CLOB DEX, AMM DEX). **Gateway** (TypeScript) é middleware para DEX. **Hummingbot API** (REST + Dashboard) e **Condor** (harness LLM/agentic via Telegram/web) são repositórios separados. **Quants Lab:** notebooks de pesquisa/backtest.
- Execução por **clock tick, 1 segundo por tick por predefinição**.

### Métodos de aprendizagem
- Base: market-making quantitativo clássico, não ML. O modelo central da V1 é **Avellaneda–Stoikov** (reserva de preço + spread ótimo em função de inventário, volatilidade e aversão ao risco).
- **Não há ML nativo no núcleo.** Condor liga decisão LLM a execução determinística via API; Quants Lab permite pesquisa, mas o ML é trazido pelo utilizador. Não verificado um módulo de RL/ML oficial no cliente.

### Sistemas multiagentes
- Parcial / emergente: Condor é descrito como harness para construir/correr **estratégias agentic** e muitas instâncias de bots; um bot pode correr vários controladores. Não é um sistema multiagente com debate/papéis como TradingAgents. Não verificado um protocolo multiagente formal no núcleo.

### Modelos matemáticos
- **Avellaneda–Stoikov:** preço de reserva `r = s − q·γ·σ²·(T−t)` (intuição: ajusta o mid-price pelo inventário `q`, aversão ao risco `γ`, volatilidade `σ`) e spread ótimo em função de `γ`, `σ` e intensidade de chegada de ordens. É o modelo académico padrão de market-making.
- Outros: grelhas, DCA, TWAP, arbitragem cross-exchange, AMM/LP (concentrated liquidity). Controlo de inventário e de posição via executores.

### Sistemas de memória
- **Não há sistema de memória de decisões.** Estado em SQLite (fills), logs, configs. Não verificado BM25/vetorial/reflexão. A "memória" é a posição/inventário atual e o histórico de trades — não uma memória de aprendizagem.

### Validação estatística
- V2 tem **backtester** para controladores (componível, multi-venue, multi-timeframe). **Não verificado:** walk-forward nativo, teste de significância, Monte Carlo ou Sharpe deflacionado no núcleo. O backtest usa velas da própria exchange, puxadas em runtime — sem dados próprios.
- O risco de validação aqui é diferente: market-making vive de **microestrutura** (fila, latência, taxas maker/taker, inventário) — um backtest por velas esconde quase tudo. Não foi encontrada validação estatística publicada de estratégias oficiais com números de rentabilidade.

### Gestão de risco
- **Position Executor com triple-barrier** (take-profit / stop-loss / time exit), controlos de inventário no Avellaneda, limites por controlador. É gestão de risco ao nível da execução, não um Risk Engine de carteira com hard gates globais documentado como tal.
- Risco de inventário é o risco central de market-making: ficar com o ativo que cai. O modelo Avellaneda gere-o, mas não o elimina.

### Limitações conhecidas
- Complexidade operacional: chaves API/wallet, Gateway, Docker/WSL, telemetria (o bot envia volume agregado USD, connector id, versão, specs e UUID aleatório a cada 15 min, segundo revisões).
- Dashboard já não é ativamente mantido (recomenda-se Condor); API com último release tagueado em out/2024 (segundo revisões de nov/2026).
- Sem dados de mercado próprios; sem ML nativo; curva de aprendizagem alta; market-making em crypto é competitivo e sensível a taxas/latência.
- **Não prometer rentabilidade:** o exemplo do README é um script de market-making, não uma estratégia lucrativa validada.

### Resultados reproduzíveis vs. apenas divulgados
- **Reproduzível:** correr um controlador em paper-trade (`*_paper_trade`) ou backtest V2 com config pinada — procedimento repetível.
- **Apenas divulgado:** não há retorno/Sharpe oficial de estratégias Hummingbot publicado como resultado validado. Qualquer "lucro com Hummingbot" divulgado por terceiros é da configuração do autor, não do projeto.
- **Veredito:** referência para separação Controller/Executor e para Avellaneda; não é referência para validação estatística.

### Licença de utilização comercial
- **Apache-2.0** (cliente/Gateway) — uso comercial permissivo. Condor/API MIT. Atenção: conectores enviam, por predefinição, broker IDs / builder/referral codes em algumas venues (segundo revisões) — verificar e documentar antes de uso comercial; a Fundação tem receita de exchanges (volume) e governança/bounties pagos, o que não afeta a licença do código mas afeta incentivos.

---

## 5. TensorTrade — tensortrade-org/tensortrade

**Repositório:** https://github.com/tensortrade-org/tensortrade
**Docs:** https://www.tensortrade.org
**Licença:** Apache-2.0.
**Estado:** Beta (o próprio README avisa: usar com muita cautela em produção, pode conter bugs).

### Arquitetura utilizada
- Framework Python para RL em trading, **altamente componível**, em torno de um ambiente `gym`/`gymnasium` (`TradingEnv` / `TradingEnvironment`).
- Componentes componíveis: **Exchange** (simulada), **FeaturePipeline**, **ActionScheme** (ex.: BSH — Buy/Sell/Hold), **RewardScheme** (ex.: PBR — Position-Based Returns), **Portfolio** (wallets/posições, ex.: USD + BTC), **DataFeed**.
- Stack: `numpy`, `pandas`, `gymnasium`, `keras`, `tensorflow`; integração com **Ray/RLlib** (treino distribuído) e **Optuna** (otimização de hiperparâmetros). Python 3.11/3.12 nas versões recentes.

### Métodos de aprendizagem
- **Deep RL:** PPO (o mais documentado nos exemplos), com suporte a LSTM e redes de atenção; integração Ray/RLlib. Não há LLM nativo.
- A ideia é experimentar rápido: trocar ActionScheme/RewardScheme sem reescrever o ambiente.

### Sistemas multiagentes
- **Não.** Um agente por ambiente. Não há debate, papéis ou coordenação. "Reward Agents" (conceito em tutoriais) é uma extensão do reward, não multiagente.

### Modelos matemáticos
- Reward schemes (PBR e outros), action schemes (BSH, gestão de tamanho), comissões configuráveis. Sem modelo matemático proprietário de preço/risco — o "modelo" é a política neural aprendida.

### Sistemas de memória
- **Não há sistema de memória próprio.** A memória é a da rede (LSTM/atenção) e do replay buffer do RLlib. Não há memória episódica auditável, BM25 ou reflexão textual. Não verificado qualquer módulo de memória de longo prazo.

### Validação estatística
- **Fraca / não padronizada no README.** Não foi encontrada, nas fontes consultadas, uma bateria de validação (walk-forward, significância, multi-seed, Sharpe deflacionado) como parte do framework. A validação é a do utilizador (treino/avaliação com ambientes separados, Ray Tune).
- O framework é Beta; a reprodutibilidade depende de sementes, versões de TF/Ray e dados — nenhum dos quais é fixado num benchmark oficial único.

### Gestão de risco
- Via RewardScheme e ActionScheme (ex.: penalizar drawdown/volatilidade, limitar posição). Não há Risk Engine independente com hard gates documentado. O risco é um termo de aprendizagem, não um travão.

### Limitações conhecidas
- Beta, com histórico de manutenção irregular (o projeto original de 2019–2020 teve longos períodos sem releases estáveis; a versão atualizada exige Python 3.12+ e Ray).
- Sem dados próprios, sem execução live madura documentada como produto, sem validação estatística embutida.
- RL em trading com poucos dados e recompensa mal desenhada aprende facilmente a explorar artefactos do simulador (ex.: lucrar com comissão zero).

### Resultados reproduzíveis vs. apenas divulgados
- **Apenas divulgado (e instrutivo):** o README reporta experiências com PPO em BTC/USD — agente com **0% de comissão: +$239 (vs. buy-and-hold +$594, na leitura da tabela)** e **0,1% de comissão: −$650 (vs. −$295)**. Ou seja: **o agente só "demonstra capacidade direcional" com comissão zero; com comissão realista de 0,1%, perde.** A tabela, tal como apresentada, não traz período, sementes, nº de corridas, Sharpe/drawdown nem custos completos — **não é um resultado reproduzível nem uma prova de rentabilidade; é uma demonstração de que custos destroem o alfa aparente.** É o exemplo mais honesto desta lista de como um resultado "positivo" desaparece com fricção realista.
- **Reproduzível (procedimento):** montar `TradingEnv` com os mesmos componentes e treinar PPO com Ray/RLlib — mas sem snapshot de dados/sementes, o número exato não é reproduzível.
- **Veredito:** aproveitar a componibilidade (Action/RewardScheme) como ideia de desenho; não usar os números do README como evidência.

### Licença de utilização comercial
- **Apache-2.0** — uso comercial permissivo. Atenção: Beta + sem garantia; uso comercial de um framework Beta em produção exige testes próprios extensivos. A licença não cobre dados nem custos de computação (Ray/TF).

---

## 6. Microsoft Qlib — microsoft/qlib

**Repositório:** https://github.com/microsoft/qlib
**Artigo:** Yang et al., *Qlib: An AI-oriented Quantitative Investment Platform*, arXiv:2009.11189 (2020), Microsoft Research Asia.
**Licença:** MIT.
**Versão consultada nas revisões:** v0.9.7 (ago/2025) / v0.9.8 (out/2026, tag lida por revisão independente).

### Arquitetura utilizada
- Plataforma Python de **investigação quantitativa orientada a IA**, em 4 camadas desacopladas (cada uma usável isoladamente, configurável por dicionário/YAML e corrida por `qrun`):
  1. **Infrastructure:** `DataServer` (dados em formato binário colunar próprio, slicing rápido), `Trainer`.
  2. **Learning Framework:** modelos supervisionados + RL.
  3. **Workflow:** `Information Extractor` → `Forecast Model` → `Portfolio Generator` → `Order Executor` (Nested Decision Framework: estratégia diária + execução por minuto na mesma árvore de decisão).
  4. **Interface:** `Analyser` (relatórios de sinal, carteira e execução), registo MLflow.
- **Expression Engine:** fatores declarados como fórmulas (`$close`, `Ref($close,1)`, `Mean($close,3)`, `$high-$low`).
- **DataHandlers:** **Alpha158** (158 fatores) e **Alpha360** são os conjuntos-padrão.

### Métodos de aprendizagem
- **Supervisionado (cross-sectional):** em cada dia, o modelo pontua todos os ativos do universo; só o ranking importa. Model Zoo com 20–40+ modelos: LightGBM, XGBoost, CatBoost, MLP, LSTM, GRU, ALSTM, GATs, Transformer/Localformer, TCN, TabNet, DoubleEnsemble, HIST, IGMTF, TRA (Temporal Routing Adaptor), TCTS, ADARNN, ADD, KRNN/Sandwich, SFM, TFT.
- **Dinâmica de mercado / concept drift:** DDG-DA (meta-learning), TRA, ADARNN.
- **RL:** módulo de execução de ordens (v0.9.0+) com PPO e OPDS — RL para **execução**, não para seleção de ativos.
- **RD-Agent (Microsoft, 2024):** agente LLM autónomo para evoluir fatores/modelos sobre o Qlib — é um projeto relacionado, não o núcleo do Qlib; não confundir.

### Sistemas multiagentes
- **Não no núcleo.** O Qlib é um pipeline ML, não um sistema multiagente. O RD-Agent é agentic, mas é uma camada de investigação separada. Não verificado debate/papéis no Qlib.

### Modelos matemáticos
- Previsão cross-sectional de retorno, **Information Coefficient (IC)** e **Rank IC** (Pearson/Spearman), **ICIR** (IC / desvio-padrão do IC).
- Portfolio: **TopkDropoutStrategy** (top-k com dropout/rebalanceamento), otimização de carteira, modelação de risco.
- Execução: simulador com custos, TWAP, Nested Executor.
- Label padrão Alpha158: `Ref($close,-2)/Ref($close,-1) − 1` (retorno de T+1 para T+2) — o trade mais cedo é ao fecho de T+1, nunca intraday em T; usar features de T para fill em T é look-ahead.

### Sistemas de memória
- **Não há sistema de memória de decisões.** Há registo de experiências via MLflow (`mlruns/`, `pred.pkl`, `portfolio_analysis/`, `report.html`) e *online serving* com rolling de modelos. Isso é rastreabilidade de experiências, não memória episódica/reflexiva. Não verificado BM25/vetorial.

### Validação estatística
- **A mais madura desta lista para investigação ML.** O workflow `qrun` + YAML torna a experiência repetível; o Analyser reporta IC, Rank IC, retorno anualizado, excesso vs. benchmark, Information Ratio, Sharpe rolling e max drawdown.
- **Reprodução independente (2026-09-05):** LightGBM + Alpha158 em CSI300, com o workflow oficial, produziu **IC 0,0464, Rank IC 0,0486, 10,6% de excesso anualizado após custos, Information Ratio 1,19, max drawdown −10,0%** — números modestos e credíveis (IC ~0,05, não 0,5), com artefactos em disco. É um benchmark reproduzível, não uma promessa.
- **Limites de validação:** IC ~0,04–0,06 no CSI300 é "melhor que aleatório, longe de instantaneamente lucrativo" (segundo tutoriais). O Qlib não impõe, por si só, walk-forward, correção para múltiplos testes ou Sharpe deflacionado — isso é responsabilidade do investigador. Atenção ao label: é fácil introduzir look-ahead se o label/efeito for mal interpretado.
- **Dados:** os datasets em bundle param em 2020; o dataset oficial esteve temporariamente desativado por política de segurança de dados (banner no README, 2026) e foi substituído por mirror comunitário — **qualquer estudo sério precisa de ingestão própria e point-in-time**.

### Gestão de risco
- Modelação de risco, otimização de carteira e execução com custos no pipeline. TopkDropout limita concentração (top-k). Não há um Risk Engine com hard gates/kill-switch como produto isolado — o risco é modelado na construção da carteira e na execução.

### Limitações conhecidas
- **Investigação, não produção:** "premier platform for ML-driven quant research, but not production-ready trading infrastructure" (revisão independente). Não executa ordens live por si só; não é um bot.
- Foco em ações (sobretudo China A-shares / CSI300 nos benchmarks); transferência para crypto com universo pequeno falha — um estudo com Qlib 0.9.7 em 15 criptos obteve **IC do sinal −0,052 (ICIR −0,197)**, mostrando que modelos calibrados para ações não transferem diretamente para crypto.
- Instalação com atritos (MLflow file store: é preciso `MLFLOW_ALLOW_FILE_STORE=true` em versões recentes; PyPI `pyqlib` parou em 0.9.7 enquanto o GitHub ia em 0.9.8).
- Segurança: ficheiros de config/modelo/dataset podem executar código; o parser de expressões foi restringido e há flag `trusted` — não carregar configs não confiáveis.

### Resultados reproduzíveis vs. apenas divulgados
- **Reproduzível:** benchmarks do Model Zoo (ex.: LightGBM/Alpha158/CSI300 acima) com `qrun` + YAML + dados do bundle (até 2020) ou ingestão própria — procedimento, métricas e artefactos são públicos e já foram reproduzidos por terceiros.
- **Apenas divulgado:** qualquer retorno "com Qlib" fora do benchmark oficial, sem universo, datas, custos e sementes — é do autor, não do Qlib.
- **Veredito:** a melhor referência desta lista para *pipeline de investigação ML* (fatores → modelo → IC → backtest → relatório). Adotar o desenho, não os números.

### Licença de utilização comercial
- **MIT** — uso comercial permissivo. Atenção: a licença cobre o código; os dados (Yahoo, Tushare, etc.) e os modelos têm termos próprios. O Qlib é classificado `Development Status :: 3 - Alpha` no PyPI — uso comercial exige validação própria.

---

## 7. QuantConnect LEAN — QuantConnect/Lean

**Repositório:** https://github.com/QuantConnect/Lean
**Site:** https://www.lean.io / https://www.quantconnect.com
**Licença:** Apache-2.0 (motor LEAN). QuantConnect Cloud, CLI, compute hospedado e datasets têm termos comerciais separados.

### Arquitetura utilizada
- **Motor event-driven em C# (.NET)**, com algoritmos em **Python (3.11, via Python.NET) ou C#**. O mesmo código de algoritmo corre em backtest e em live — a promessa central.
- Montagem por **handlers plugáveis** escolhidos por `config.json`: DataFeed, TransactionHandler, SetupHandler, RealTime clock, ResultHandler, etc. — cada um com implementação de backtest e de live, com a mesma interface para o algoritmo.
- Loop principal por time-slice: relógio → preços/carteira → fills de ordens abertas → eventos agendados → consolidators/indicadores → `on_data` + framework → processamento de ordens. Em backtest, tudo numa thread, em tempo de dados; em live, eventos/fills chegam por threads/broker.
- Projetos: `Engine`, `Launcher`, `Algorithm` (CSharp/Python/Framework), `Brokerages`, `Indicators`, `Optimizer`, `Research` (Jupyter), `Report`, `ToolBox`, `Api`, `Messaging`, `Queues`, `Configuration`, `Compression`, `Logging`, `Tests`.

### Métodos de aprendizagem
- **Não há ML nativo no motor.** O LEAN é um motor de execução/backtest; o ML é trazido pelo utilizador (Python: scikit-learn, PyTorch, etc., no Research). Não há LLM nativo.
- **Algorithm Framework (5 modelos plugáveis, em sequência):** Universe Selection → Alpha Model (emite *Insights* direcionais) → Portfolio Construction → Execution Model → Risk Management Model. É a decomposição mais limpa desta lista para um sistema quant.

### Sistemas multiagentes
- **Não como sistema multiagente LLM.** O Framework é modular por *modelos*, não por *agentes* que debatem. Vários Alphas podem coexistir, mas não há debate, papéis LLM ou gestor. É "multi-modelo", não "multiagente" no sentido desta pesquisa.

### Modelos matemáticos
- **Portfolio Construction:** Equal Weighting, Mean-Variance, Black-Litterman, etc. (modelos pré-feitos).
- **Indicadores:** 100+ indicadores técnicos testados.
- **Modelos de transação realistas:** fill models (`ImmediateFillModel`, `PartialMarketFillModel`, impacto), slippage models (incl. lei da raiz quadrada / estimativas proprietárias via `ISlippageModel`), fee models, margem, liquidação, contas de caixa.
- **Risk Management:** modelos de drawdown, concentração, exposição setorial.

### Sistemas de memória
- **Não há sistema de memória de decisões.** Há persistência de resultados, logs e estado do algoritmo (o algoritmo pode guardar estado). Não verificado BM25/vetorial/reflexão. A "memória" é o estado da carteira/posições e os dados — não uma memória de aprendizagem.

### Validação estatística
- **A mais madura desta lista para execução/backtest.** O mesmo código em backtest e live elimina uma classe inteira de divergências (a reescrita entre notebook e produção). O Optimizer faz sweep de parâmetros; o Research (Jupyter) permite análise; o Report gera relatório de backtest.
- **Limites:** o LEAN não impõe, por si só, walk-forward, correção para múltiplos testes, teste de significância ou Sharpe deflacionado — o investigador tem de os fazer. Dados alternativos são cidadãos de primeira classe (`BaseData`), mas a qualidade point-in-time depende da fonte (40 fontes de preço/fundamental/alternativo, pré-formatadas, segundo o site).
- O motor é honesto sobre a diferença backtest/live: em live, eventos podem disparar e posições mudar **entre** slices — o backtest de uma thread não captura isso.

### Gestão de risco
- **A mais completa desta lista como framework:** `RiskManagementModel` com circuit breakers de drawdown, limites de concentração, caps de exposição setorial, além de modelos de margem/liquidação. É risco **codificado e executado**, não discursivo.

### Limitações conhecidas
- Curva de aprendizagem alta (C#, .NET, arquitetura modular extensa); Python tem particularidades (nomes PEP 8 desde 2024, colisões de atributos).
- Sem dados próprios gratuitos ilimitados: dados QuantConnect Cloud têm termos comerciais; dados locais exigem aquisição/conversão (ToolBox).
- Sem ML/LLM nativo; sem memória; sem validação estatística automática.
- Open-source desde 12/01/2015 (3 anos de desenvolvimento antes), mas a plataforma hospedada é o modelo de negócio — o motor é livre, o ecossistema nem sempre.

### Resultados reproduzíveis vs. apenas divulgados
- **Reproduzível:** qualquer algoritmo LEAN com `lean backtest` (CLI) e dados pinados — o procedimento é determinístico (para o mesmo código/dados) e o mesmo código corre em live. Não há "resultado oficial lucrativo" do LEAN — o LEAN não publica estratégia lucrativa; publica o motor.
- **Apenas divulgado:** retornos de algoritmos de exemplo/comunidade — são dos autores, não do motor.
- **Veredito:** a melhor referência desta lista para *motor de execução e paridade backtest/live* e para a decomposição em 5 modelos (Universo → Alpha → Carteira → Execução → Risco).

### Licença de utilização comercial
- **Apache-2.0** — uso comercial permissivo do motor, incluindo on-premises e modificação. QuantConnect Cloud/CLI/datasets têm termos separados — ler antes de usar dados/serviços hospedados. A licença permissiva é a razão pela qual o LEAN "passa no compliance mais restrito", segundo o site.

---

## 8. NautilusTrader — Nautech Systems

**Repositório:** https://github.com/nautechsystems/nautilus_trader
**Docs:** https://nautilustrader.io
**Licença:** LGPL-3.0-or-later (v1.231.0) / LGPL-3.0-only (árvore v2) — ver § Licença.
**Estado em 13/12/2026:** transição v1 → v2. Estável PyPI 1.231.0 (02/08/2026, última feature release da linha Cython v1); v2.0.0rc5–rc7 (set–out/2026) — **os mantenedores dizem para não usar RC em live com capital real**.

### Arquitetura utilizada
- Plataforma **event-driven, de alta performance, production-grade**, "AI-first", Python-native.
- **Núcleo em Rust** (tokio, async) + bindings Python via **Cython (v1) / PyO3 (v2)**; o utilizador não precisa de toolchain Rust para instalar (wheels pré-compilados).
- **Ports & Adapters / Kernel + Message Bus:** `NautilusKernel` cria e liga componentes, escolhe relógio (simulado/real) e gere ciclo de vida. Nenhum componente chama outro diretamente — tudo passa pelo **MessageBus** (pub/sub, request/response, comandos).
  - `DataEngine` (quotes, trades, bars, books; subscrições), `Cache` (instrumentos, contas, ordens, posições, últimos dados, em memória), `RiskEngine` (valida cada ordem: quantidades, notionais, saldo, rate limits, antes de enviar), `ExecutionEngine` (roteia ordens para o cliente da venue), `Trader` (regista estratégias/atores, ciclo de vida).
- **Uma só thread** processa todas as mensagens do kernel, por ordem — sem races entre componentes. Cada objeto tem dois timestamps em nanossegundos: `ts_event` (quando aconteceu) e `ts_init` (quando foi processado).
- Dados: catálogo Parquet (histórico, em chunks), persistência opcional em Redis. Adaptadores: Binance, Bybit, Coinbase, Deribit, Kraken, OKX, dYdX, Hyperliquid, Polymarket, Interactive Brokers, Databento, Tardis, Betfair, etc.

### Métodos de aprendizagem
- **Não há ML/RL/LLM nativo no motor.** É um motor de execução/backtest; o ML é trazido pelo utilizador (estratégias/atores em Python/Cython). "AI-first" refere-se ao desenho Python-native para estratégias de IA, não a um algoritmo incluído.

### Sistemas multiagentes
- **Não como sistema multiagente LLM.** Várias estratégias/atores podem correr em simultâneo no mesmo kernel (multi-venue, multi-instrumento, multi-estratégia), com o MessageBus como meio de coordenação. Não há debate, papéis ou gestor. É "multi-estratégia", não "multiagente" no sentido desta pesquisa.

### Modelos matemáticos
- Tipos de valor com **precisão fixa** (`Price`, `Quantity`, `Money`) — evita erros de float em dinheiro.
- Modelos de fill, taxas maker/taker por lado de liquidez, financiamento (funding) de perpétuos, margem/liquidação, tipos de ordem avançados (IOC, FOK, GTC, GTD, DAY, AT_THE_OPEN, AT_THE_CLOSE, condicionais).
- Indicadores e estratégias podem ser escritos em Python ou Cython.

### Sistemas de memória
- **Não há sistema de memória de decisões.** Há Cache (estado em memória) e persistência Redis (estado para recuperação). Não verificado BM25/vetorial/reflexão. A "memória" é o estado do sistema, não uma memória de aprendizagem.

### Validação estatística
- **Backtest multi-venue/multi-instrumento/multi-estratégia** com dados tick/bar/order-book em resolução de nanossegundo. O mesmo código corre em backtest e live, sem alterações.
- **Limites honestos (documentados):** fills por predefinição otimistas (todo o limite tocado executa; com consumo de liquidez desligado, o mesmo tamanho exibido pode suportar mais de uma ordem simulada na mesma iteração); **liquidação desligada por predefinição** (`liquidation_enabled=false`); funding só liquida se houver dados de funding com fronteira de liquidação; sem dashboard/monitorização no open-source.
- **Não verificado:** walk-forward nativo, teste de significância, Monte Carlo ou Sharpe deflacionado no núcleo. A validação estatística é do utilizador.

### Gestão de risco
- **RiskEngine pré-trade:** valida quantidades, notionais, saldo e rate limits antes de cada ordem. É um travão real, ao contrário do risco discursivo de TradingAgents/AI Hedge Fund.
- **Limite:** o RiskEngine do open-source é o básico; o Risk Engine Pro (limites de posição, margem, rate limiting avançado) é pago/waitlist (ver abaixo).

### Limitações conhecidas
- **Transição v1→v2:** v1 só recebe backports críticos de segurança (branch `develop_v1`, ~3 meses após o cutover); v2 é RC e "não recomendado para produção/live com capital real"; os dois pacotes importam como `nautilus_trader` e não podem partilhar venv; migração com renomeação de callbacks (`on_quote_tick` → `on_quote`, etc.) e paths movidos.
- Sem dashboard, monitorização ou alertas no open-source — é o que o Pro vende. Sem dados próprios. Curva íngreme; build a partir da fonte exige toolchain Rust.
- Cash equities/futuros listados: execução só via Interactive Brokers (o resto é crypto, sports/prediction markets ou dados).
- **Atenção comercial:** adaptadores Binance/Bybit/OKX/Kraken enviam, por predefinição, broker IDs Nautilus; vários adaptadores DEX enviam builder/referral codes; até mar/2026 o adaptador Hyperliquid cobrava builder fee. Verificar antes de uso comercial.

### Resultados reproduzíveis vs. apenas divulgados
- **Reproduzível:** backtest com catálogo Parquet pinado + estratégia pinada + config pinada — procedimento determinístico (para a mesma versão) e com timestamps em nanossegundo auditáveis.
- **Apenas divulgado:** não há retorno/Sharpe oficial de estratégia NautilusTrader publicado como resultado validado. O projeto vende o motor, não uma estratégia.
- **Veredito:** a melhor referência desta lista para *correção/segurança de software* (tipos, thread única, timestamps duplos, RiskEngine pré-trade) e para performance. Não adotar a v2 RC para capital real.

### Licença de utilização comercial
- **LGPL-3.0-or-later (v1) / LGPL-3.0-only (v2) — copyleft fraco, não permissivo.** Uso comercial é permitido, mas **distribuir um produto que inclua o motor modificado obriga a publicar as modificações do motor** (e a permitir relinking). Ligar como biblioteca é permitido; embutir o motor modificado num produto fechado, sem publicar as alterações, não é. **É preciso revisão jurídica antes de incorporar no Palácio Quant AI como produto fechado.** O nome/logo são marca registada (política de trademark, 2026). Pro/Cloud (dashboard, algos VWAP/POV/Iceberg/Sniper, Risk Engine Pro, IPC zero-copy, multi-node) são pagos, waitlist, sem preços públicos — o motor open-source não tem features retidas, mas o ecossistema Pro é pago.

---

## 9. Jesse — jesse-ai/jesse

**Repositório:** https://github.com/jesse-ai/jesse
**Site/docs:** https://docs.jesse.trade (verificar URL atual antes de usar)
**Licença:** MIT (núcleo) + plugin live comercial separado — ver § Licença. **Este é o ponto mais importante do Jesse.**

### Arquitetura utilizada
- Framework Python para estratégias de crypto por velas, auto-hospedado: **dashboard web + PostgreSQL (velas/sessões) + Redis (progresso/workers)**, servidor Uvicorn na porta 9000.
- **Routes:** ligam estratégias a exchanges/símbolos sem repetir a configuração dentro da estratégia. Uma classe de estratégia serve para backtest e (via plugin) live.
- **Research API + Jupyter:** `research.backtest()`, otimização, testes de significância, Monte Carlo, gestão de velas, indicadores e ML — sem dashboard, base de dados ou chaves.
- **MCP server local:** permite a assistentes de codificação IA correr backtests e editar estratégias.
- Python 3.10–3.13; Docker como atalho documentado. Versão 3.7.0 em 23/11/2026 (segundo revisões).

### Métodos de aprendizagem
- Base: estratégias por regras/indicadores (300+ indicadores).
- **Otimização:** Optuna + Ray.
- **ML pipeline embutido:** recolhe dados de treino rotulados a partir de backtests, treina modelos scikit-learn (binário, multiclasse ou regressão) e usa as previsões dentro das estratégias.
- Não há LLM nativo (o MCP é para assistentes externos).

### Sistemas multiagentes
- **Não.** Uma estratégia por rota; multi-timeframe e multi-símbolo em simultâneo, sem look-ahead bias (segundo o README). Não há debate/papéis.

### Modelos matemáticos
- Backtest por velas sem look-ahead bias (alegado), com logs de debug, gráficos interativos com indicadores e métricas detalhadas.
- **Validação:** Monte Carlo, Rule Significance Testing, otimização, benchmark em lote (comparar timeframes/símbolos/estratégias).

### Sistemas de memória
- **Não há sistema de memória de decisões.** Há base de dados de velas/sessões e logs. Não verificado BM25/vetorial/reflexão. A "memória" é o histórico de backtests — não uma memória de aprendizagem.

### Validação estatística
- **Pontos fortes:** Monte Carlo (ex.: 1.000 cenários com p-values — "skill ou sorte?"), Rule Significance Testing e Research API são as ferramentas de validação mais explícitas desta lista a par do Qlib. É o único projeto desta lista que coloca a pergunta "foi sorte?" no centro.
- **Pontos fracos (verificados por teste independente, nov/2026):** o backtest de Research API correu velas sintéticas sem base de dados/chaves, mas **não rejeitou preços NaN nem colunas trocadas** — validar os dados é responsabilidade do utilizador. Os números de Monte Carlo dependem da qualidade das velas importadas.
- **Não verificado:** walk-forward nativo, Sharpe deflacionado ou correção para múltiplos testes como procedimento padrão.

### Gestão de risco
- Position sizing helper, bracket orders (stop/TP), contabilidade de `self.balance`. Gestão de risco por estratégia, não um Risk Engine independente com hard gates.

### Limitações conhecidas
- **Só crypto (essencialmente).** 12 exchanges para backtest/importação de velas e 17 venues live (listas diferentes — não confundir). Docs 3.2.0 (17/09/2026) adicionam mercados tradicionais em investigação e controlos de horário de negociação, mas o foco continua a ser crypto.
- **Live/paper trading NÃO estão no repositório MIT.** Chegam como **plugin pré-compilado (`jesse-live`)**, instalado por `jesse install-live` com `LICENSE_API_TOKEN` de uma conta jesse.trade. O plugin não está no PyPI e não pode ser lido/auditado.
- Preços do plugin (fontes secundárias, set/2026 — **verificar no site oficial antes de qualquer compra**): Basic $899, Pro $999, Enterprise $1.599 (compra única); no plano gratuito, só testnets, sem paper trading. **Não contratar sem aprovação.**
- Estratégias PREMIUM no marketplace comunitário.

### Resultados reproduzíveis vs. apenas divulgados
- **Reproduzível:** backtest Research API com velas pinadas + estratégia pinada + Monte Carlo — procedimento repetível, com p-values.
- **Apenas divulgado:** qualquer retorno de estratégia Jesse divulgado por terceiros — é da estratégia, não do Jesse. Um exemplo independente (2026) reportou um backtest de 48 trades, +12,18%, com distribuição Monte Carlo de 1.000 cenários — é um exemplo de *procedimento*, não um resultado do projeto.
- **Veredito:** melhor referência desta lista para *pergunta de validação* ("skill ou sorte?") via Monte Carlo + significância. Não adotar o plugin live sem decisão comercial/jurídica.

### Licença de utilização comercial
- **MIT para o repositório (`jesse-ai/jesse`)** — uso comercial do núcleo (backtest/pesquisa) permitido.
- **Live/paper trading: licença comercial separada, plugin fechado.** O MIT não cobre o plugin. Uso comercial live exige conta/licença jesse.trade e aceitação dos termos do plugin. **Não é "MIT, logo tudo livre".** É preciso ler os termos do plugin antes de qualquer uso live/paper.

---

## 10. AI Hedge Fund — virattt/ai-hedge-fund

**Repositório:** https://github.com/virattt/ai-hedge-fund
**Pacote PyPI:** `aihf` (atenção: `ai-hedge-fund` no PyPI é outro projeto não relacionado)
**Licença:** MIT.
**Criação:** 29/11/2024, por Virat Singh (virattt). Proof-of-concept, para educação.

### Arquitetura utilizada
- **V1 (até abr/2026):** 19 agentes, orquestrados com LangGraph, em Python (Poetry). Cada agente é uma *persona* de investidor famoso + agentes de análise (valuation, técnico, etc.) + Portfolio Manager.
- **V2 (rebuild, default desde 02/08/2026; v2.7.2 em 10/11/2026):** reescrita completa, com menos agentes no início e porting progressivo. Três camadas aninhadas e plugáveis:
  - **FUND** = allocator (CIO) sobre STRATEGIES
  - **STRATEGY** = "pod" — conjunto de Analysts + Portfolio Policy + fatia de capital
  - **ANALYST** = alpha model → **Signal (convicção em [−1, +1] + tese escrita)**
  - Analistas em dois tipos, com a mesma interface: **LLM Investor Agents** (Buffett, Munger, Graham, Lynch, Druckenmiller — "aproximações estilizadas" das filosofias públicas, não os indivíduos, não endossos) e **Quant Models** (momentum, deteção de regime, post-earnings drift, etc. — matemática pura).
- **Pipeline único `run_cycle`:** o mesmo pipeline em Backtest, Paper e Live — só muda o relógio, o broker e onde vive o estado (`advance`: reconciliar livros → executar decisão pendente → marcar a carteira → avaliar próxima decisão). TUI interativa (`aihf`) + CLI.
- Princípio central (README/VISION, em negrito): **"The LLM never touches the trade. Agents form views and narrate; deterministic code sizes and places orders; risk limits are hard gates."**

### Métodos de aprendizagem
- **Não há treino.** LLMs pré-treinados (OpenAI, Anthropic, DeepSeek, Google, xAI, Kimi; Ollama local) por prompting de persona + Quant Models matemáticos. Não há RL, gradient boosting treinado no projeto ou fine-tuning.
- A "aprendizagem" é por composição: um *research agent* (no roadmap da VISION) compõe estratégias candidatas a partir de blocos (analistas × políticas × parâmetros), testa-as no mesmo lab e gradua vencedoras — **aspiracional, ver roadmap; não verificado como implementado em 13/12/2026**.

### Sistemas multiagentes
- Sim — é o segundo caso multiagente desta lista, a par de TradingAgents. A diferença: aqui os agentes **não debatem**; cada um emite um Signal independente e um passo de construção de carteira agrega-os. É "agregação de visões", não "debate adversarial".
- O CIO/allocator é plugável (começa com dial humano, depois allocator dinâmico — segundo a VISION).

### Modelos matemáticos
- Quant Models: momentum, deteção de regime, etc. (matemática pura, mesmo formato de Signal que os LLMs).
- Portfolio Policy: transforma Signals em posições-alvo; Risk Model aplica limites rígidos que os analistas não podem anular; Ledger regista cada decisão.
- Convicção [−1, +1] é a interface comum — simples, auditável, mas esconde a incerteza (um −1 "confiante" e um −1 "marginal" são iguais).

### Sistemas de memória
- **Não verificado um sistema de memória episódica/BM25/vetorial no V2.** A VISION fala de um fundo persistente que "explica cada decisão" (cada decisão guarda a tese escrita do analista) — isso é **audit trail / ledger**, não memória de aprendizagem. Não foi encontrado, nas fontes consultadas, um módulo de memória como o do TradingAgents (BM25 + reflexão). Tratar como "não verificado" até leitura do código da versão pinada.

### Validação estatística
- **Fraca / não padronizada.** O projeto é um PoC educacional; não foi encontrada, nas fontes consultadas, uma bateria de validação (walk-forward, significância, multi-seed, custos/slippage modelados) como parte do framework. O backtest usa o mesmo `run_cycle` que paper/live (bom para paridade), mas a validação estatística é do utilizador.
- **Não verificado:** qualquer retorno/Sharpe validado do projeto. O README diz que o sistema **simula decisões, não negoceia de facto** (V1) — e que é para fins educacionais e de investigação apenas.

### Gestão de risco
- **O ponto mais forte do projeto, como princípio:** LLM nunca toca na trade; código determinístico dimensiona e coloca ordens; limites de risco são hard gates que os analistas não podem anular. É o princípio correto — mas **é preciso verificar no código da versão pinada se os gates estão de facto implementados e quais são** (limites de posição, drawdown, exposição), porque a VISION descreve o objetivo, não necessariamente o estado atual.

### Limitações conhecidas
- **PoC, não fundo real.** Não negoceia dinheiro real (V1); o modo Live da V2 é descrito na VISION como "só muda o relógio/broker/estado" — **não verificado se o live real está implementado e testado em 13/12/2026**.
- Personas de investidores famosos: risco de caricatura e de *style drift* — o LLM imita o estilo, não o processo de decisão real do investidor. Não há prova de que a persona melhore a previsão vs. um prompt neutro.
- Custo: dados de mercado (de $20 pontual a $2.000/mês licença comercial, segundo revisões) + chamadas de API LLM. Sem dados próprios.
- Não há validação estatística embutida; não há memória verificada; V2 ainda em porting de agentes.

### Resultados reproduzíveis vs. apenas divulgados
- **Reproduzível:** correr `aihf` com tickers pinados e obter Signals/teses/posições simuladas — procedimento repetível.
- **Apenas divulgado:** não há retorno/Sharpe oficial publicado como resultado validado. Qualquer "o AI Hedge Fund lucrou X%" divulgado por terceiros é da configuração do autor, não do projeto. O projeto tinha 64.530 estrelas e 11.339 forks em 07/11/2026 (segundo revisão) — popularidade não é evidência de rentabilidade.
- **Veredito:** aproveitar o princípio "LLM nunca toca na trade" e a interface Signal [−1,+1] + tese; não aproveitar personas como prova de alfa.

### Licença de utilização comercial
- **MIT** — uso comercial do código permitido (usar, modificar, fork, embutir, manter aviso de copyright). Atenção: a licença cobre o código, não as personas (nomes de investidores reais — risco de imagem/marca), nem os LLMs (termos/custos próprios), nem os dados. O disclaimer do projeto diz que não é para trading real, não é aconselhamento de investimento e o criador não assume responsabilidade por perdas. Uso comercial como produto de investimento exigiria análise jurídica/regulatória separada.

---

## 11. Tabela comparativa

| Projeto | Foco principal | Linguagem / stack | Multiagente? | Aprendizagem | Memória | Validação estatística | Gestão de risco | Licença comercial |
|---|---|---|---|---|---|---|---|---|
| **TradingAgents** | Firma LLM (ações) | Python / LangGraph / LLMs | Sim — debate + funil | Prompting LLM (sem treino) | Sim — BM25 por agente + reflexão | Fraca: 3 meses, 3 tickers, sem custos/significância | Discursiva (debate de risco) | Apache-2.0 |
| **FinRL** | RL financeiro | Python / Gym / SB3 / ElegantRL | Parcial (MADDPG) | DRL: PPO, SAC, TD3, DDPG, A2C, DQN | Não (replay buffer apenas) | Média-fraca: train/test, mas fill simples + viés sobrevivência histórico | Via recompensa/ambiente | MIT |
| **Freqtrade** | Bot crypto (regras/ML) | Python / CCXT / pandas | Não | Regras + Hyperopt (Optuna) + FreqAI (LGBM/CatBoost/PyTorch/RL) | Não | Boa higiene: lookahead-analysis, fills explícitos; sem walk-forward nativo | Stop/ROI/max_open_trades | **GPL-3.0** |
| **Hummingbot** | Market-making crypto | Python/Cython + Gateway TS | Parcial (Condor/agentic) | Avellaneda–Stoikov (sem ML nativo) | Não | Fraca: backtest V2, sem validação padrão | Triple-barrier / inventário | Apache-2.0 (Condor/API MIT) |
| **TensorTrade** | RL componível | Python / TF / Keras / Ray RLlib | Não | DRL: PPO, LSTM/atenção | Não | Fraca: sem bateria padrão; Beta | Via reward/action scheme | Apache-2.0 |
| **Qlib** | Investigação ML quant | Python / PyTorch / LightGBM | Não (RD-Agent separado) | Supervisionado cross-sectional + RL execução | Não (MLflow / registo exp.) | **Melhor p/ ML:** IC/Rank IC, qrun/YAML, benchmarks reproduzidos | Modelação risco + TopkDropout | MIT |
| **LEAN** | Motor backtest/live | C# .NET / Python via Python.NET | Não (multi-modelo) | Nenhum nativo (utilizador traz ML) | Não | **Melhor p/ execução:** mesmo código backtest/live; sem validação automática | **Mais completa:** RiskManagementModel, margem, drawdown | Apache-2.0 |
| **NautilusTrader** | Motor alta performance | Rust + Python/Cython/PyO3 | Não (multi-estratégia) | Nenhum nativo | Não (Cache/Redis = estado) | Boa p/ execução: nanossegundo, fills documentados; sem validação automática | RiskEngine pré-trade | **LGPL-3.0** |
| **Jesse** | Framework crypto (regras/ML) | Python / PG / Redis | Não | Regras + Optuna/Ray + ML sklearn | Não | **Boa p/ pergunta:** Monte Carlo + significância; validar dados | Sizing / bracket orders | **MIT (núcleo) + plugin live comercial** |
| **AI Hedge Fund** | Fundo LLM (ações) | Python / LangGraph (V1) / TUI (V2) | Sim — agregação de visões | Prompting LLM + Quant Models | Não verificado (ledger/teses) | Fraca: PoC, sem bateria padrão | **Princípio forte:** LLM nunca toca na trade; hard gates | MIT |

**Leitura rápida da tabela:**
- **Multiagente LLM de verdade:** só TradingAgents (debate) e AI Hedge Fund (agregação).
- **Validação estatística madura:** Qlib (ML), LEAN/Nautilus (execução), Jesse/Freqtrade (higiene de backtest).
- **Licenças que exigem atenção jurídica antes de incorporar num produto fechado:** Freqtrade (GPL-3.0), NautilusTrader (LGPL-3.0), Jesse (plugin live fechado).

---

## 12. Recomendações de aplicação ao Palácio Quant AI

> Sem prometer rentabilidade. Nenhuma recomendação abaixo é uma garantia de retorno. Todas pressupõem simulação com 10.000 USDT virtual, validação fora da amostra e decisão humana antes de qualquer exposição real — que **não** está autorizada nesta fase.

### 12.1 O que é aproveitável (adotar o desenho, não os números)

1. **De TradingAgents — debate + memória BM25 + relatórios estruturados.**
   - Adotar: analistas paralelos por fonte de evidência → debate bull/bear com rondas fixas → trader → risco triplo → gestor; relatórios estruturados como meio de comunicação (não diálogo livre); memória BM25 por agente com reflexão sobre retorno realizado vs. benchmark; dois níveis de modelo (quick/deep).
   - Adaptar ao Palácio (24 agentes): não copiar 11 agentes tal qual; mapear os 24 agentes existentes para estes papéis e medir se o debate melhora a decisão vs. um baseline sem debate, no mesmo universo/datas.
   - Não adotar: backtest de 3 meses, Sharpe 5–8 como meta, custo de 11 chamadas/dia sem orçamento.

2. **De AI Hedge Fund — "LLM nunca toca na trade" + Signal [−1,+1] + tese.**
   - Adotar como **regra arquitetural obrigatória**: LLMs formam visões e narram; código determinístico dimensiona, valida limites e (em simulação) executa. Hard gates que nenhum agente pode anular. Interface comum Signal (convicção + tese escrita) para misturar agentes LLM e modelos quant — facilita auditoria e comparação.
   - Não adotar: personas de investidores famosos como prova de alfa; PoC sem validação como motor de decisão.

3. **De Qlib — pipeline de investigação ML (o padrão-ouro desta lista para ML).**
   - Adotar: fatores como expressões declarativas (Alpha158 como inspiração, não cópia cega para crypto), `qrun`/YAML para experiências repetíveis, registo MLflow (ou equivalente), métricas IC/Rank IC/ICIR + excesso vs. benchmark + Information Ratio + drawdown, e a disciplina do label point-in-time (nunca usar features de T para fill em T).
   - Adaptar: Alpha158 foi calibrado para ações; para crypto/Binance é preciso validar IC por ativo/regime — um estudo Qlib em crypto obteve IC negativo, ou seja, a transferência não é automática.
   - Não adotar: datasets do bundle (param em 2020) nem o dataset oficial desativado; ingestão própria Binance, com snapshot e versionamento.

4. **De LEAN — decomposição em 5 modelos + paridade backtest/live.**
   - Adotar: Universe → Alpha (Insights) → Portfolio Construction (Equal Weight / Mean-Variance / Black-Litterman) → Execution → Risk Management, como esqueleto do Palácio. E a regra "o mesmo código em simulação e em live (futuro)" — hoje, o mesmo código em backtest e em Quant Arena.
   - Não adotar: reescrever o Palácio em C#; o desenho é aproveitável em Python/FastAPI.

5. **De NautilusTrader — correção de software e RiskEngine pré-trade.**
   - Adotar: tipos de valor com precisão fixa (nunca float para dinheiro), timestamps duplos (`ts_event`/`ts_init`), thread única / ordem determinística de processamento, Cache de estado, RiskEngine que valida cada ordem (quantidade, notional, saldo, rate limit) **antes** de enviar, e catálogo Parquet para replay.
   - Não adotar: v2 RC para capital real; dependência de Pro pago para dashboard/risco avançado.

6. **De Freqtrade + Jesse — higiene de backtest.**
   - Adotar: lista explícita de pressupostos de backtest publicada no repo; `lookahead-analysis` / `recursive-analysis` (ou equivalente próprio); fills no open da próxima vela como predefinição; Monte Carlo (1.000 cenários) + Rule Significance Testing com p-values ("skill ou sorte?"); validação de dados de entrada (Jesse não rejeita NaN — o Palácio deve rejeitar).
   - Não adotar: slippage zero, stops com gap ao preço do stop, pairlists de "hoje" para backtest do passado, Hyperopt sem penalização por nº de testes.

7. **De FinRL + TensorTrade — ambiente Gym e componibilidade.**
   - Adotar: ambiente Gym/Gymnasium com estado/ação/recompensa explícitos e versionados; ActionScheme/RewardScheme componíveis (ex.: BSH, PBR); comparação de vários algoritmos DRL (PPO, SAC, TD3, A2C, DDPG) no **mesmo** ambiente/dados, com várias sementes; índice de turbulência / deteção de regime como feature de contexto.
   - Não adotar: fill ao fecho sem slippage, universo fixo com viés de sobrevivência, recompensa = variação da conta sem penalização de risco/turnover.

8. **De Hummingbot — separação Controller/Executor + Avellaneda.**
   - Adotar: Controller (decide) separado de Executor (gere ciclo de vida da ordem) — permite backtest, tuning live e reutilização. Se o Palácio vier a fazer market-making, estudar Avellaneda–Stoikov com controlo de inventário.
   - Não adotar: market-making como estratégia predefinida sem modelação de microestrutura, taxas e fila; V1 legado como base nova.

### 12.2 O que não se aplica (ou só se aplica com adaptação profunda)

- **Market-making Avellaneda / Hummingbot** — não se aplica a um sistema multiagente de decisão direcional em Binance spot/futuros sem modelação de livro de ordens, latência e taxas maker/taker. Só se aplica se o Palácio criar um módulo de market-making dedicado.
- **Freqtrade/Jesse como base de código** — são crypto-only e, no caso do Freqtrade, GPL-3.0; não são bases para um sistema multiagente de 24 agentes em Python/FastAPI. Aplicam-se como referência de higiene, não como fundação.
- **LEAN em C# / NautilusTrader em Rust** — não se aplica reescrever o backend Python; aplica-se o desenho (framework, RiskEngine, tipos).
- **Qlib como motor de execução** — não é um bot; não se aplica como executor. Aplica-se como pipeline de investigação.
- **Personas de investidores (AI Hedge Fund)** — não se aplica como prova de alfa para crypto; o mercado, o horizonte e os dados são diferentes. Aplica-se a interface Signal + tese.
- **RL puro (FinRL/TensorTrade) como única decisão** — não se aplica sem validação multi-seed, custos realistas e comparação com baselines simples (buy-and-hold, média-variância, regras). RL que só lucra com comissão zero (TensorTrade) é um sinal de alerta, não um modelo.

### 12.3 Riscos — o que pode correr mal se copiar sem validar

| Risco | De onde vem | Mitigação no Palácio |
|---|---|---|
| Look-ahead bias (usar dados futuros) | TradingAgents (LLM conhece 2024), FinRL (features), Freqtrade (populate_* com intervalo inteiro), Qlib (label mal interpretado) | Fronteira point-in-time explícita; `lookahead-analysis`; teste com dados embaralhados/permutados; nunca usar features de T para fill em T |
| Viés de sobrevivência | FinRL (Dow atual no passado), Freqtrade (pairlist de hoje) | Universo point-in-time (constituintes por data, incluindo delistados/zero); documentar universo por data |
| Overfitting / múltiplos testes | Hyperopt (Freqtrade), RL (FinRL), seleção de fatores (Qlib) | Walk-forward, validação fora da amostra intocada, correção para múltiplos testes, Sharpe deflacionado, várias sementes; reportar distribuição, não só a melhor corrida |
| Sharpe inflacionado por janela curta/regime | TradingAgents (SR 5–8 em 3 meses) | Exigir janelas multi-regime (bull/bear/lateral, alta vol), nº mínimo de trades, ICIR e drawdown; desconfiar de SR > 3 sem explicação |
| Custos que destroem o alfa | TensorTrade (0% vs. 0,1% comissão), Freqtrade (slippage zero) | Modelar comissão Binance real, spread, slippage, impacto e funding (perpétuos); fills no open da próxima vela; teste de sensibilidade a custos |
| Não-determinismo LLM | TradingAgents, AI Hedge Fund | Fixar modelo, temperatura, versão, prompts e dados; repetir com várias sementes; registar todas as decisões + teses (ledger) |
| Contaminação do LLM | TradingAgents (período no treino) | Testar em período pós-cutoff do modelo, ou com tickers/regimes que o modelo não viu; declarar cutoff |
| Licença copyleft / plugin fechado | Freqtrade (GPL), Nautilus (LGPL), Jesse (plugin live) | Revisão jurídica antes de incorporar; preferir MIT/Apache para código embutido; não distribuir GPL sem publicar fonte; não comprar plugin sem aprovação |
| Custo LLM/dados | TradingAgents (11 chamadas/dia), AI Hedge Fund (dados + LLM) | Orçamento por decisão; dois níveis de modelo; cache; simulação virtual primeiro |
| Risco discursivo vs. hard gates | TradingAgents (risco por debate) | RiskEngine determinístico com hard gates (posição, exposição, drawdown, kill-switch) que nenhum agente pode anular |
| Execução otimista | Freqtrade, Nautilus (fills), FinRL (fill ao fecho) | Simulador de execução com fills parciais, slippage, gap de stops, liquidação e funding; validar simulador contra dry-run |

### 12.4 Checklist mínimo de validação para o Palácio Quant AI (antes de qualquer conclusão)

1. **Versão pinada:** commit, `requirements.txt`/lockfile, versão de Python e de cada dependência.
2. **Dados pinados:** snapshot Binance (símbolos, timeframe, datas, fonte), universo point-in-time, tratamento de gaps/splits/delistados, NaN rejeitado.
3. **Fronteira temporal:** treino / tuning / teste final separados; teste final intocado até à decisão; walk-forward.
4. **Custos realistas:** comissão, spread, slippage, funding, impacto — com teste de sensibilidade.
5. **Várias sementes:** reportar média, mediana, desvio-padrão e pior caso — não só a melhor corrida.
6. **Baselines:** buy-and-hold, média-variância, regras simples — o agente tem de bater baselines no mesmo universo/datas/custos.
7. **Métricas completas:** retorno, Sharpe, Sortino, Calmar, max drawdown, win rate, profit factor, nº de trades, IC/Rank IC (se aplicável), p-value / Monte Carlo.
8. **Ledger auditável:** cada decisão com tese, Signal, estado, custos e resultado realizado — como o TradingAgents (memória) e o AI Hedge Fund (ledger).
9. **RiskEngine:** hard gates testados (posição, exposição, drawdown, kill-switch) — com testes que provam que o gate dispara.
10. **Sem promessa de rentabilidade:** qualquer número é histórico, daquela janela, daqueles custos — e é reportado como tal.

---

## Fontes

Consultadas em 13/12/2026, por leitura web (`browser.search` / `browser.open`). URLs copiadas verbatim dos resultados de pesquisa. Versões/estrelas são fotografias dessa data.

### TradingAgents
- https://github.com/TauricResearch/TradingAgents
- https://arxiv.org/abs/2412.20138 — Xiao et al., *TradingAgents: Multi-Agents LLM Financial Trading Framework* (arXiv:2412.20138)
- https://www.diego-rodriguez.work/blog/tradingagents-multi-agent-llm-trading-2026-guide
- https://fossengineer.com/selfhosting-tradingagents/
- https://ai-infrastructure.net/multi-agent-collaboration/
- https://www.svrn-alpha.com/research/trading-agents-2026.html
- https://bichengwang.github.io/RL-pricing/reports/r2-tradingagents-replication/preregistration/
- https://baba9811.github.io/en/papers/0002-tradingagents-multi-agents-llm-financial-trading-framework/
- https://quantbrainai.net/blog/tradingagents-multi-agent-llm-trading-framework-python/

### FinRL
- https://github.com/AI4Finance-Foundation/FinRL
- https://github.com/JinChengneng/FinRL-Library (espelho/versão antiga)
- https://kiiiiii123.github.io/2020/06/26/post_93.html — resumo do artigo FinRL
- https://stockmarketstack.com/tools/finrl
- https://python.financial/tools/finrl/
- https://www.reviewramble.com/github-repos/finrl
- https://quantbrainai.net/blog/finrl-vs-finrl-x-2026/

### Freqtrade
- https://github.com/freqtrade/freqtrade
- https://www.freqtrade.io
- https://python.financial/tools/freqtrade/
- https://www.backtestscore.com/tools/freqtrade
- https://cryptomarkets.tools/tools/freqtrade
- https://www.x-cmd.com/install/freqtrade/
- https://ai-crypto.exchange/reviews/freqtrade/

### Hummingbot
- https://github.com/hummingbot/hummingbot/blob/HEAD/README.md
- https://hummingbot.org
- https://cryptomarkets.tools/tools/hummingbot
- https://www.exploreai.directory/open-source-alternatives/hummingbot
- https://fincodelabs.com/en/blog/hummingbot-tutorial

### TensorTrade
- https://github.com/tensortrade-org/tensortrade
- https://www.tensortrade.org
- https://deepwiki.com/tensortrade-org/tensortrade
- https://readmedium.com/trade-smarter-w-reinforcement-learning-a5e91163f315

### Microsoft Qlib
- https://github.com/microsoft/qlib
- https://arxiv.org/abs/2009.11189 — Yang et al., *Qlib: An AI-oriented Quantitative Investment Platform* (arXiv:2009.11189)
- https://pypi.org/project/pyqlib/0.6.1/
- https://rya-sge.github.io/access-denied/2026/11/18/microsoft-qlib-quant-research-platform/
- https://www.hivebook.wiki/wiki/qlib-microsoft-s-ai-quant-investment-platform
- https://ice-ice-bear.github.io/posts/2026-05-10-microsoft-qlib-quant-ai/
- https://tianpan.co/forum/t/microsoft-qlib-a-panoramic-assessment-for-quantitative-trading-infrastructure/167
- https://medium.com/@gwrx2005/measuring-and-managing-blockchain-protocol-health-a-quantitative-framework-using-microsoft-qlib-3f95a437d2f0

### QuantConnect LEAN
- https://github.com/QuantConnect/Lean
- https://www.lean.io/
- https://cdn.quantconnect.com/docs/i/Quantconnect-Lean-Engine-CSharp.pdf
- https://www.northstarcapital.ch/knowledge/quantconnect-and-lean
- https://synopolis.com/lean-open-source-engine-for-backtesting-and-live-algorithmic-trading/

### NautilusTrader
- https://github.com/nautechsystems/nautilus_trader
- https://pypi.org/project/nautilus-trader/1.221.0/
- https://nautilustrader.io
- https://pythonparatrading.com/en/python-trading-course/level-2/nautilustrader-architecture-and-strategies/
- https://www.opensourcedrop.com/tools/nautechsystems/nautilus_trader
- https://cryptomarkets.tools/tools/nautilus-trader
- http://stockmarketstack.com/tools/nautilus-trader
- https://python.financial/comparisons/nautilustrader-vs-lean/

### Jesse
- https://github.com/jesse-ai/jesse
- https://fincodelabs.com/en/blog/jesse-trading-framework
- https://python.financial/tools/jesse/
- https://cryptomarkets.tools/tools/jesse
- http://docs.ccxt.com/docs/comparisons/ccxt-vs-jesse
- https://weltiq.ai/en/blog/jesse-crypto-framework-monte-carlo-trade-chart

### AI Hedge Fund
- https://github.com/virattt/ai-hedge-fund
- https://github.com/virattt/ai-hedge-fund/blob/main/VISION.md
- https://www.ethyai.app/blog/ai-hedge-fund
- https://consultance.ai/blog/ai-hedge-fund-review-2026
- https://docsearch.algolia.com/mcp/docs/repo/virattt/ai-hedge-fund

---

*Documento de pesquisa — não é aconselhamento financeiro, de investimento ou de trading. Não promete rentabilidade. Nenhum código externo foi executado. Verificar licença, versão e termos de dados/LLM no commit pinado antes de qualquer adoção.*
