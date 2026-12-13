# Pesquisa de Mercado — Projetos Open-Source de IA Aplicada ao Mercado Financeiro

**Data da pesquisa:** 13 de dezembro de 2026  
**Escopo:** 10 projetos open-source — TradingAgents, FinRL, AI Hedge Fund (virattt/ai-hedge-fund), Freqtrade, Microsoft Qlib, QuantConnect LEAN, Hummingbot, TensorTrade, NautilusTrader e Jesse (jesse-ai)  
**Idioma:** português brasileiro  
**Método:** consulta ao GitHub (README, LICENSE e metadados do repositório), documentação oficial e artigos/papers indicados nas Fontes. Quando uma informação não pôde ser verificada nas fontes consultadas, isso é dito explicitamente com a marca **[Não verificado nas fontes consultadas]**.

> **Aviso fundamental sobre resultados:** nenhum resultado histórico, de backtest ou de simulação citado neste documento constitui promessa, garantia ou comprovação de rentabilidade futura. Backtests são resultados *históricos divulgados* em condições específicas (período, ativos, custos, dados e modelos). Rentabilidade futura comprovada não existe para nenhum dos projetos analisados. Todos os projetos sérios consultados trazem avisos equivalentes nos seus próprios READMEs.

---

## Sumário

1. [Como ler este documento](#1-como-ler-este-documento)
2. [Tabela comparativa resumida](#2-tabela-comparativa-resumida)
3. [Licenças — quadro geral](#3-licenças--quadro-geral)
4. [Análise detalhada por projeto](#4-análise-detalhada-por-projeto)
   - 4.1 TradingAgents
   - 4.2 FinRL
   - 4.3 AI Hedge Fund (virattt/ai-hedge-fund)
   - 4.4 Freqtrade (+ FreqAI)
   - 4.5 Microsoft Qlib
   - 4.6 QuantConnect LEAN
   - 4.7 Hummingbot
   - 4.8 TensorTrade
   - 4.9 NautilusTrader
   - 4.10 Jesse (jesse-ai)
5. [Lições aplicáveis a um sistema multiagente de simulação financeira (24 agentes, motor de risco independente, dados Binance, sem dinheiro real)](#5-lições-aplicáveis-a-um-sistema-multiagente-de-simulação-financeira-24-agentes-motor-de-risco-independente-dados-binance-sem-dinheiro-real)
6. [O que não foi possível verificar](#6-o-que-não-foi-possível-verificar)
7. [Fontes](#7-fontes)

---

## 1. Como ler este documento

Para cada projeto são documentados, nesta ordem:

- **Arquitetura**
- **Métodos de aprendizagem**
- **Sistema multiagentes (se houver)**
- **Modelos matemáticos**
- **Sistema de memória**
- **Validação estatística**
- **Gestão de risco**
- **Limitações conhecidas**
- **Resultados reproduzíveis** — distinguindo resultados históricos divulgados de qualquer alegação de rentabilidade futura
- **Licença de utilização comercial** — nome exato e implicações práticas

Os 10 projetos se dividem em três famílias, e essa divisão explica quase todas as diferenças:

| Família | Projetos | Ideia central |
|---|---|---|
| **A. Agentes LLM que “pensam” como uma firma** | TradingAgents, AI Hedge Fund | LLMs assumem papéis (analista, pesquisador, trader, risco) e debatem; a decisão é texto/raciocínio convertido em sinal |
| **B. Aprendizagem por reforço / ML quantitativo clássico** | FinRL, TensorTrade, Qlib (+ FreqAI dentro do Freqtrade, ML do Jesse) | Modelos numéricos aprendem com dados históricos; validação por backtest e métricas estatísticas |
| **C. Motores de execução/backtest profissionais** | Freqtrade, LEAN, Hummingbot, NautilusTrader, Jesse | Infraestrutura determinística para simular e executar estratégias com custos, ordens, risco e reconciliação — a “inteligência” é plugável |

Um sistema multiagente de simulação bem desenhado normalmente combina as três famílias: A para gerar hipóteses, B para testar hipóteses com números e C para executar/simular com fidelidade e risco controlado. Essa é a tese da seção 5.

---

## 2. Tabela comparativa resumida

| Projeto | Família | Linguagem principal | Multiagentes? | Aprendizagem | Backtest | Live/paper | Licença (código principal) | Uso comercial do código* |
|---|---|---|---|---|---|---|---|---|
| **TradingAgents** | A | Python (LangGraph) | Sim — analistas, bull/bear, trader, risco, PM | LLM (sem treino próprio; prompting + debate) | Limitado; paper com 3 meses | Não executa ordens (simulado no paper) | Apache License 2.0 | Permitido, com avisos e sem garantia |
| **FinRL** | B | Python | Não como firma; DRL com agente único (há MADDPG citado) | DRL: A2C, DDPG, PPO, SAC, TD3, DQN | Sim (train-test-trade) | Básico via Alpaca (repo clássico) | MIT License | Permitido, com aviso de copyright |
| **AI Hedge Fund** | A | Python | Sim — personas de investidores + camadas de fundo | LLM forma “views”; código determinístico decide | Sim + paper trading com ledger | Não faz trades reais por desenho | MIT License | Permitido, com aviso de copyright |
| **Freqtrade** | C (+B via FreqAI) | Python | Não | Regras + FreqAI (LightGBM/XGBoost/PyTorch/RL) + Hyperopt | Sim, candle a candle | Sim (dry-run e live via CCXT) | GNU GPL v3.0 | Permitido; distribuição de derivados exige mesma licença |
| **Microsoft Qlib** | B | Python | Não no núcleo; RD-Agent é multiagente externo acoplado | Supervisionado, dinâmica de mercado, RL | Sim (workflow completo) | Online serving limitado; sem broker nativo | MIT License | Permitido, com aviso de copyright |
| **QuantConnect LEAN** | C | C# (núcleo) + Python | Não; módulos plugáveis do Algorithm Framework | Plugável (ML em Python/C#) | Sim, orientado a eventos | Sim (nuvem e local; CLI com condições próprias) | Apache License 2.0 | Permitido, com avisos; dados/nuvem são separados |
| **Hummingbot** | C | Python/Cython (+ Gateway em TypeScript) | Não no núcleo; Condor é harness de IA externo | Regras/market making; IA via Condor | Sim (V2 controllers backtestáveis) | Sim (CEX/DEX, paper e live) | Apache License 2.0 | Permitido, com avisos |
| **TensorTrade** | B | Python | Não (agente RL único por ambiente) | RL (PPO via Ray RLlib nos exemplos atuais) | Sim (ambiente Gym/Gymnasium) | Limitado/experimental **[Não verificado como produção]** | Apache License 2.0 | Permitido, com avisos |
| **NautilusTrader** | C | Rust (núcleo) + Python | Não; atores/estratégias múltiplas no mesmo nó | Plugável; foco em execução determinística | Sim, com paridade backtest/live | Sim (backtest, sandbox, live) | GNU LGPL v3.0 | Permitido; modificações na biblioteca exigem abertura sob LGPL |
| **Jesse** | C (+B) | Python (+ indicadores em Rust) | Não; MCP conecta assistentes de IA externos | Regras + ML scikit-learn + Optuna; RL anunciado como futuro | Sim, minuto a minuto | Paper/live via plugin oficial separado e licenciado | MIT License (núcleo) | Núcleo permitido; plugin live tem licença comercial separada |

\* “Uso comercial do código” resume a licença de software. Não inclui dados de mercado, APIs de LLM, corretoras/exchanges, nuvem ou plugins pagos, que têm termos próprios. Isto não é aconselhamento jurídico.

---

## 3. Licenças — quadro geral

| Licença (nome exato) | Projetos | Implicação prática resumida |
|---|---|---|
| **MIT License** | FinRL, AI Hedge Fund, Qlib, Jesse (núcleo) | Permissiva: uso comercial, modificação e redistribuição permitidos, mantendo o aviso de copyright e o texto da licença. Sem garantia. Não concede direitos sobre marcas. |
| **Apache License 2.0** | TradingAgents, LEAN, Hummingbot, TensorTrade | Permissiva: uso comercial permitido, mantendo avisos e arquivo NOTICE quando houver; inclui concessão expressa de patentes dos contribuidores e encerra essa concessão se houver litígio de patente. Sem garantia. |
| **GNU General Public License v3.0 (GPL-3.0)** | Freqtrade | Copyleft forte: uso comercial e uso interno privado são permitidos sem publicar nada; porém, ao **distribuir** uma versão modificada/derivada, é preciso fornecer o código-fonte sob GPL-3.0. Produto fechado que incorpore código GPL distribuído é incompatível sem outra licença do autor. |
| **GNU Lesser General Public License v3.0 (LGPL-3.0)** | NautilusTrader | Copyleft fraco: pode ser usado/ligado por software comercial, inclusive proprietário, desde que a biblioteca LGPL em si (e suas modificações) permaneça aberta sob LGPL e o usuário possa substituí-la/relinkar conforme a licença. Contribuições ao projeto exigem CLA, segundo o README. Há componente opcional de terceiros sob MPL-2.0 em builds com `hypersync`, conforme o próprio projeto. |

**Atenção a fronteiras comerciais fora do código principal:**

- **Jesse:** o núcleo é MIT, mas paper/live trading usa plugin oficial separado (`jesse_live`) com licença ativa da jesse.trade. Tratar “Jesse é MIT” como “live trading é livre” seria incorreto.
- **LEAN:** o motor é Apache 2.0 e pode rodar localmente; QuantConnect Cloud, dados e o LEAN CLI têm termos/planos próprios (a documentação do CLI exige organização em plano pago, segundo as fontes consultadas).
- **Qlib:** o código é MIT; o dataset oficial foi temporariamente desativado por política de dados, segundo o README — dados precisam vir de outra fonte, com termos próprios.
- **TradingAgents / AI Hedge Fund:** o código é livre, mas LLMs e dados (OpenAI/Anthropic/etc., Alpha Vantage, Financial Datasets) são pagos/termos próprios e dominam o custo por decisão.
- **Freqtrade/Hummingbot/NautilusTrader:** o código é livre, mas exchanges, dados e infraestrutura têm custos e termos próprios; chaves de API e fundos são do usuário.


---

## 4. Análise detalhada por projeto

### 4.1 TradingAgents — Tauric Research

**Repositório:** `TauricResearch/TradingAgents` · **Paper:** Xiao, Sun, Luo & Wang, arXiv:2412.20138 (2025) · **Licença:** Apache License 2.0

#### Arquitetura
Framework Python construído sobre **LangGraph**, que espelha uma firma de trading: uma equipa de analistas produz relatórios, pesquisadores debatem, um trader propõe a operação, uma equipa de risco contesta e um Portfolio Manager aprova/rejeita. O README descreve a ordem como Analyst Team → Researcher Team → Trader Agent → Risk Management and Portfolio Manager; se aprovado, “the order will be sent to the simulated exchange and executed” — ou seja, no desenho original a execução é **simulada**. Fontes independentes consultadas indicam que a versão atual não contém integração com corretora nem código que coloque ordens reais; a saída é uma decisão/rating e o seu raciocínio. **[A ausência de broker foi verificada em análise independente da v0.7.0, não por auditoria linha a linha nesta pesquisa.]**

Fontes de dados padrão no README: `yfinance` para preços e indicadores técnicos e Alpha Vantage para fundamentais e notícias, com fornecedores configuráveis (`data_vendors`) e opção local ainda em desenvolvimento (Tauric TradingDB).

#### Métodos de aprendizagem
Não há treino de modelo próprio. A “aprendizagem” é **inferência de LLMs pré-treinados** com papéis especializados (prompts distintos), uso de ferramentas de dados e debate estruturado. O README cita `o1-preview`/`gpt-4o` nos experimentos originais e recomenda modelos menores para testes por custo; versões posteriores suportam múltiplos provedores. O desempenho varia com modelo, temperatura, período e qualidade dos dados — o próprio README avisa isso.

#### Sistema multiagentes
Sim, é o núcleo do projeto:

- **Analistas:** Fundamentals, Sentiment, News e Technical (MACD, RSI etc.).
- **Pesquisadores:** um *bullish* e um *bearish* debatem os relatórios e equilibram ganho potencial vs. risco.
- **Trader:** compõe os relatórios e decide timing e magnitude.
- **Risco + Portfolio Manager:** avaliam volatilidade, liquidez e outros fatores; o PM aprova/rejeita a proposta.

Configuração típica: `max_debate_rounds`, modelos “deep think” e “quick think” separados.

#### Modelos matemáticos
Predominantemente **qualitativos via LLM**, com indicadores técnicos clássicos (MACD, RSI) como entrada do analista técnico e *sentiment scoring* no analista de sentimento. No paper, as métricas de avaliação são retorno acumulado (CR), retorno anualizado (ARR), Sharpe Ratio (SR = (R̄ − Rf)/σ) e maximum drawdown (MDD). Não há, nas fontes consultadas, um modelo matemático de otimização de carteira (ex.: média-variância) como componente central verificável. **[Não verificado: otimização formal de carteira no núcleo.]**

#### Sistema de memória
O estado flui pelo grafo LangGraph (relatórios e debate dentro de uma execução). Análises independentes descrevem, em versões recentes, um *decision-log memory* com reflexão sobre alpha realizado e correções point-in-time/look-ahead. Nesta pesquisa, a memória persistente entre execuções **não foi verificada diretamente no código**; deve ser tratada como recurso de versão, a confirmar no commit exato a ser usado. **[Parcialmente verificado via fontes secundárias.]**

#### Validação estatística
A validação do paper é um backtest de **1 jan a 29 mar 2024** (≈3 meses) em ações de tecnologia, com tabela para AAPL, GOOGL e AMZN, contra baselines baseados em regras e buy-and-hold. Os autores reconhecem explicitamente que o período é curto “due to intensive LLM and tool use (11 LLM calls & 20+ tool calls/prediction)” e que o maior Sharpe “exceeds our expected empirical range”, atribuindo-o a poucos pullbacks no período. Críticas independentes consultadas apontam ausência de replicação independente publicada da Tabela 1, custo por predição não documentado e risco de contaminação (LLMs podem ter memorizado preços/notícias do período de teste).

#### Gestão de risco
Há uma **equipa de risco em linguagem natural**: avalia volatilidade/liquidez, debate a proposta e reporta ao PM, que pode rejeitar. Não foram verificadas, nas fontes consultadas, barreiras duras determinísticas equivalentes a limites de posição, stop-loss automático, kill switch ou pré-checagem de ordens executada por código independente do LLM. O risco é, portanto, **deliberativo**, não um motor de risco independente no sentido de engenharia. **[Não verificado: limites duros de risco em código.]**

#### Limitações conhecidas
- Não determinístico: duas execuções podem divergir (temperatura/modelo/dados).
- Custo alto por decisão (muitas chamadas LLM/ferramentas).
- Backtest curto, em regime favorável (rally de tech no 1T/2024), sem menção verificada a custos de transação/slippage/impacto no paper.
- Risco de look-ahead/contaminação de LLM e de dados de sentimento/notícias.
- Sem execução real; não é recomendação de investimento (aviso do projeto).

#### Resultados reproduzíveis
**Resultados históricos divulgados (paper, 1T/2024):** AAPL CR 26,62%, ARR 30,5%, SR 8,21, MDD 0,91%; GOOGL CR 24,36%, ARR 27,58%, SR 6,39, MDD 1,69%; AMZN CR 23,21%, ARR 24,90%, SR 5,60, MDD 2,11%; buy-and-hold entre −5,23% e 17,1% no mesmo recorte. Estes números são **do paper**, com as ressalvas dos próprios autores sobre Sharpe excepcionalmente alto. **Não constituem rentabilidade futura comprovada.** A reprodutibilidade exata é limitada por modelos LLM proprietários, versões e não determinismo; o código que gerou a Tabela 1 não foi publicado, segundo pré-registro de replicação consultado.

#### Licença de utilização comercial
**Apache License 2.0.** Uso comercial do código permitido, mantendo avisos de copyright/licença e NOTICE se houver; concessão de patentes incluída; sem garantia. Custos e termos de LLMs/dados são separados. Não é aconselhamento jurídico.

---

### 4.2 FinRL — AI4Finance Foundation

**Repositório:** `AI4Finance-Foundation/FinRL` · **Paper:** arXiv:2011.09607 · **Licença:** MIT License

#### Arquitetura
Framework clássico em **três camadas**: (1) *Market Environments* (ambientes estilo Gym), (2) *DRL Agents* e (3) *Financial Applications*, com pipeline **train-test-trade** (`train.py`, `test.py`, `trade.py`). Estrutura `finrl/{applications, agents, meta}`; aplicações incluem stock trading, portfolio allocation, cryptocurrency trading e high-frequency trading. O README atual posiciona este repositório como o framework **original/educacional** e direciona produção/live para o FinRL-X/FinRL-Trading (repositório separado, fora do escopo detalhado aqui).

#### Métodos de aprendizagem
**Deep Reinforcement Learning (DRL)** com algoritmos ajustados para finanças: DQN, DDPG, Multi-Agent DDPG (citado no paper), PPO, SAC, A2C e TD3, via backends ElegantRL, Stable Baselines 3 e RLlib. O agente aprende uma política de decisão sequencial interagindo com o ambiente de mercado.

#### Sistema multiagentes
Não é um sistema multiagente “de firma”. Há um agente DRL por tarefa (com variantes multi-agente como MADDPG citadas na literatura do projeto), mas não há debate entre papéis LLM, nem orquestração analista→risco→PM.

#### Modelos matemáticos
Formulação como **Processo de Decisão de Markov (MDP)**: estado (preços, indicadores como MACD, RSI, Bollinger, SMA, VIX/turbulência nos tutoriais), ação (comprar/vender/manter ou alocação), recompensa (variação de portfólio, com funções de recompensa configuráveis) e fricções de mercado incorporáveis (custos). Baselines de avaliação incluem, no tutorial 2026, Mean-Variance Optimization (MVO) e o índice DJIA.

#### Sistema de memória
A “memória” é a do agente DRL: redes de política/valor e, conforme o algoritmo, buffers de experiência (ex.: replay em métodos off-policy) e checkpoints de modelos treinados (`trained_models/`). Não há memória episódica textual/reflexiva como nos sistemas LLM.

#### Validação estatística
Backtesting extensivo por desenho: treino em período histórico, teste em período posterior e comparação com baselines. O tutorial 2026 treina 5 agentes (A2C, DDPG, PPO, TD3, SAC) em 2014–2025 e testa de 2026-01-01 a 2026-03-20 contra MVO e DJIA. Análise independente consultada apontou um problema histórico de **survivorship bias** no tutorial (usar membros atuais do Dow para anos passados), corrigido posteriormente para constituintes point-in-time — um lembrete de que resultados antigos devem ser relidos com essa ressalva.

#### Gestão de risco
No repositório clássico, o risco está sobretudo **dentro do ambiente** (restrições do Gym, custos, turbulência) e na função de recompensa. A tabela comparativa do próprio README diz, para o FinRL clássico, “Gym environment constraints only”, enquanto o FinRL-X promete controles em nível de ordem/portfólio/estratégia. Live trading clássico é descrito como suporte básico via Alpaca, sem controles de ordem completos. **[Verificado na tabela FinRL vs. FinRL-X do README.]**

#### Limitações conhecidas
- Repositório clássico mantido para educação/pesquisa; produção é direcionada ao FinRL-X.
- Sensível a hiperparâmetros, recompensa mal desenhada e overfitting ao período de treino.
- Fontes de dados com limites (ex.: Yahoo Finance) e qualidade variável.
- Risco de survivorship/look-ahead se o universo não for point-in-time.

#### Resultados reproduzíveis
O projeto enfatiza tutoriais reproduzíveis e benchmarks em múltiplos mercados (NASDAQ-100, DJIA, S&P 500, HSI, SSE 50, CSI 300, citados no paper). Os resultados são **backtests históricos** dependentes de dados/algoritmo/seed; não há alegação verificada de rentabilidade futura. Para reproduzir, é preciso fixar dados (idealmente point-in-time), algoritmo, hiperparâmetros e custos.

#### Licença de utilização comercial
**MIT License.** Uso comercial permitido com manutenção do aviso de copyright/licença; sem garantia. Dados e corretoras têm termos próprios.

---

### 4.3 AI Hedge Fund — virattt/ai-hedge-fund

**Repositório:** `virattt/ai-hedge-fund` (Virat Singh) · **Licença:** MIT License

#### Arquitetura
Prova de conceito de um “hedge fund” de IA. A versão atual (v2, pacote `aihf`) organiza-se como um fundo persistente: mandatos de fundo definem estratégias, capital, cadência e universo; um pipeline único `run_cycle` é usado em backtest, paper e (futuro) live, para que pesquisa e produção não divirjam. Há app interativa de terminal com dois modos: **paper trading** (ledger de dias reais de mercado com dinheiro fictício) e **backtesting** (replay histórico com curva de capital vs. benchmark). O README é explícito: “the system does not actually make any trades” e é para fins educacionais/pesquisa.

#### Métodos de aprendizagem
LLMs **formam views** (teses/opiniões) a partir de dados financeiros; não há treino de modelo próprio verificável. A aprendizagem, se houver, é indireta: scorecards por analista (hit rate, slugging, information coefficient, citados em análise da v2.6.0) medem desempenho passado das views. **[Scorecard verificado via fonte secundária; não auditado no código nesta pesquisa.]**

#### Sistema multiagentes
Sim. Na v1, agentes-persona inspirados em investidores famosos (ex.: Ben Graham e outros) analisavam tickers, com Risk Manager e Portfolio Manager. Na v2, a estrutura imita um fundo multi-estratégia: analistas/modelos alpha (incluindo personas estilizadas — “not the actual individuals, and not endorsements”, segundo o VISION.md), construção de portfólio determinística e camada de risco. O princípio central, citado no VISION.md, é: **“The LLM never touches the trade.”**

#### Modelos matemáticos
Views de LLM são convertidas por **código determinístico** em pesos/posições. Fontes consultadas descrevem, no mandato de exemplo: teto de 25% por ação, sem alavancagem, meia posição após queda de 10% do pico, caixa após 20%, custo de meio-spread de 5 bps e US$ 0,005/ação por fill simulado; decisão no fechamento T executa em T+1 para evitar julgar e preencher ao mesmo preço. **[Valores do mandato de exemplo segundo fonte secundária que leu o repositório; tratar como exemplo, não como garantia do motor.]** Métricas de avaliação de analistas incluem IC quando aplicável.

#### Sistema de memória
Há persistência operacional forte para paper trading: cada sessão é anexada a um **ledger encadeado por hash** em `~/.hedge-fund/paper/<name>/`, de modo que o NAV é um histórico, não um reset. Mandatos ficam em `~/.hedge-fund/mandates/` e resultados de backtest em `~/.hedge-fund/research/`. Correção relevante da v2.4.1 (fonte secundária): ticker, setor e datas passaram a ser ocultados dos prompts dos investidores para evitar que o LLM pontue a própria memória da empresa — mitigação anti-contaminação. Não foi verificada uma memória reflexiva de longo prazo comparável a “diário de decisões com aprendizado” além do ledger/scorecards. **[Parcialmente verificado.]**

#### Validação estatística
Backtest e paper trading com o mesmo `run_cycle`. O VISION.md prevê um **portão de validação** para autoaperfeiçoamento (checagens de overfitting como CPCV/PBO) e promoção a live com aprovação humana por padrão; fontes secundárias indicam CPCV/PBO ainda como planejado/aspiracional em parte. Portanto: a intenção de validação rigorosa está documentada, mas a implementação completa do portão **não foi verificada como concluída** nesta pesquisa. **[Não verificado como implementado integralmente.]**

#### Gestão de risco
É o ponto forte conceitual: **limites duros determinísticos** (hard gates) que agentes não podem exceder, separando “LLM propõe/narra” de “código dimensiona/executa”. Há kill switch na interface de paper trading (`h`/`r`, segundo o README) e etapa de aprovação mostrando a decisão exata antes de executar no paper. Isto é muito mais próximo de um motor de risco independente do que o risco deliberativo do TradingAgents — embora, aqui, o risco viva dentro do mesmo pipeline do fundo.

#### Limitações conhecidas
- Prova de conceito educacional; não é fundo registrado, corretora ou produto de investimento.
- Depende de APIs pagas: Financial Datasets (empresa do próprio autor, segundo fonte consultada — conflito de interesse a conhecer) e provedor de LLM.
- Personas famosas são aproximações estilizadas; opinião de LLM não é edge testado.
- Live trading descrito como “a broker away”/não entregue nas fontes consultadas; paper/backtest são o escopo real.
- Concentração de manutenção (um autor com ~92% dos commits, segundo fonte consultada).

#### Resultados reproduzíveis
Não foram verificados resultados históricos oficiais de desempenho com metodologia completa (período, custos, universo point-in-time) que permitam reprodução independente nesta pesquisa. O projeto fornece ferramentas para o usuário gerar os próprios backtests/paper; qualquer curva gerada é **resultado histórico simulado nas condições escolhidas**, não rentabilidade futura. **[Sem benchmark oficial reproduzível verificado.]**

#### Licença de utilização comercial
**MIT License.** Uso comercial do código permitido com aviso de copyright/licença; sem garantia. Dados (Financial Datasets) e LLMs têm custos/termos próprios; o nome/uso das personas não é endosso dos investidores citados.

---

### 4.4 Freqtrade (+ FreqAI)

**Repositório:** `freqtrade/freqtrade` · **Licença:** GNU General Public License v3.0

#### Arquitetura
Bot/framework Python maduro para trading automatizado de **criptomoedas** via CCXT (exchanges suportadas/testadas), com backtesting candle a candle, dry-run (paper), live trading, FreqUI (web) e controle por Telegram. O usuário escreve uma estratégia (classe Python com `populate_indicators`, `populate_entry_trend`, `populate_exit_trend`), baixa candles da exchange configurada e roda backtest/hyperopt/dry/live com o mesmo código de estratégia. Não embute dados próprios.

#### Métodos de aprendizagem
Duas vias:
1. **Regras + Hyperopt:** otimização de hiperparâmetros (Optuna/scikit-optimize conforme a versão; sampler NSGAIII citado na documentação atual) minimizando funções de perda (Sharpe, Sortino, Calmar, MaxDrawdown etc.).
2. **FreqAI:** módulo de ML que treina modelos preditivos por par a partir de indicadores-base e labels definidos pelo usuário, com **retreino auto-adaptativo** durante dry/live (thread separada/GPU), engenharia rápida de features (10k+), remoção de outliers, normalização, PCA opcional e backtest que emula retreinos periódicos. Modelos de exemplo incluem LightGBM/XGBoost (regressores/classificadores), PyTorch/CNN e RL em imagens dedicadas.

#### Sistema multiagentes
Não. É um bot de estratégia única (podem-se rodar múltiplas instâncias/frotas — inclusive um bot que treina e “follower bots” que inferem no FreqAI), mas não há agentes LLM debatendo nem papéis de firma.

#### Modelos matemáticos
Indicadores técnicos definidos pelo usuário; no FreqAI, modelos supervisionados de classificação/regressão que preveem labels futuros (ex.: preço médio N candles à frente). No Hyperopt, busca bayesiana/evolutiva sobre o espaço de parâmetros. Funções de perda de hyperopt incluem Sharpe/Sortino (diários ou por trade), Calmar e penalizações de drawdown — ou seja, a otimização pode mirar risco ajustado, não só lucro bruto.

#### Sistema de memória
Persistência operacional: trades e estado em banco (SQLite por padrão), modelos FreqAI salvos em disco com `identifier`, previsões históricas (`historical_predictions.pkl`) e purga opcional de modelos antigos. É memória de **estado/modelo**, não memória reflexiva.

#### Validação estatística
Backtesting com dados históricos, dry-run e Hyperopt com resultados reproduzíveis mediante seed/configuração. Limitação importante apontada em análise consultada: **não há módulo nativo de walk-forward**; o usuário precisa fatiar períodos manualmente (ou usar o retreino deslizante do FreqAI, que emula adaptação). O maior risco estatístico é o próprio Hyperopt: buscas muito precisas geram **overfitting** — parâmetros que brilham no passado e falham fora da amostra. Protections podem ser incluídas no backtest com `--enable-protections`.

#### Gestão de risco
Controles práticos e configuráveis: stoploss (incl. trailing/custom), ROI mínimo, `max_open_trades`, stake sizing, e **Protections** em beta: `StoplossGuard` (para após N stoplosses numa janela), `MaxDrawdown` (para ao atingir drawdown), `LowProfitPairs` (trava pares ruins) e `CooldownPeriod`. São regras determinísticas aplicadas pelo bot — boas, mas acopladas à estratégia/configuração, não um motor de risco organizacional independente com veto sobre múltiplas estratégias.

#### Limitações conhecidas
- Só cripto; qualidade depende dos candles da exchange.
- Overfitting via Hyperopt/FreqAI é o risco central; feature engineering massivo (10k+) agrava.
- FreqAI não combina com pairlists dinâmicas que adicionam/removem pares (limitação documentada).
- Estratégia de exemplo do FreqAI é para showcase/benchmark, “not designed to be run in production” (documentação).
- Avisos do projeto: software educacional, use por sua conta e risco; não há token nem venda de sinais (sites que alegam isso são fraude, segundo o projeto).

#### Resultados reproduzíveis
Não há “resultado do Freqtrade” único: cada estratégia tem o seu backtest. O reproduzível é o **processo** (mesmos candles + mesma config + mesma seed ⇒ mesmo backtest). Qualquer lucro de backtest é histórico simulado, sensível a taxas, slippage assumido, timeframe e overfitting. Não há rentabilidade futura comprovada.

#### Licença de utilização comercial
**GNU General Public License v3.0 (GPL-3.0).** Uso comercial e uso interno privado permitidos sem publicar código; **distribuir** versão modificada exige fornecer fonte sob GPL-3.0. Para um produto fechado distribuído que incorpore Freqtrade, seria necessária outra licença do autor. Não é aconselhamento jurídico.

---

### 4.5 Microsoft Qlib

**Repositório:** `microsoft/qlib` · **Paper:** Yang et al., arXiv:2009.11189 · **Licença:** MIT License

#### Arquitetura
Plataforma Python de pesquisa quantitativa orientada a IA, em módulos fracamente acoplados (cada componente pode ser usado sozinho): infraestrutura de dados (DataServer em formato binário compacto próprio), handlers de features, modelos, backtest, análise e *online serving*. Cobre a cadeia: busca de alpha → modelagem de risco → otimização de portfólio → execução de ordens (em simulação). O fluxo típico é: dados históricos → fatores → treino → scores/ranking cross-sectional → portfólio → backtest → relatório. O comando `qrun` automatiza o workflow a partir de YAML. Há *nested decision framework* (estratégias/executores aninhados em granularidades distintas) e base point-in-time (desde 2022).

#### Métodos de aprendizagem
Três paradigmas declarados: (1) **aprendizagem supervisionada** em features tabulares/sequências; (2) **modelagem de dinâmica de mercado** (adaptação a concept drift — ex.: DDG-DA, TRA, ADARNN, ADD); (3) **reinforcement learning** para decisões contínuas e execução de ordens. O “model zoo” reúne 20+ modelos comparáveis sob os mesmos datasets/backtest: LightGBM/XGBoost/CatBoost, MLP, LSTM/GRU/ALSTM, Transformer/Localformer, TCN, TabNet, DoubleEnsemble, HIST, IGMTF, KRNN, Sandwich, TCTS, SFM/TFT, entre outros (lista varia por versão).

#### Sistema multiagentes
O núcleo Qlib não é multiagente. O ecossistema inclui o **RD-Agent** (repositório separado da Microsoft), descrito como agentes LLM autônomos para mineração de fatores e otimização de modelos usando Qlib como ambiente de execução, com paper “R&D-Agent-Quant: A Multi-Agent Framework…”. Nesta pesquisa, o RD-Agent é tratado como **acoplamento externo**, não como parte do núcleo avaliado.

#### Modelos matemáticos
Predição cross-sectional: em cada dia, o modelo pontua todos os ativos do universo e só o ranking importa. Conjuntos de features prontos:
- **Alpha158:** 158 fatores desenhados à mão (expressões sobre OHLCV: médias, desvios, beta, correlações etc.), adequados a GBDT.
- **Alpha360:** 360 colunas = 6 séries (open, high, low, close, VWAP, volume) × 60 dias, normalizadas, para modelos sequenciais.
Label típico: `Ref($close,-2)/Ref($close,-1)-1` (retorno de t+1 a t+2 para predição feita com dados até t) — desenho anti-look-ahead. Métricas: **IC** (correlação de Pearson entre score e retorno realizado, por dia), **Rank IC** (Spearman), ICIR/Rank ICIR (média/desvio), retorno anualizado, Information Ratio e Max Drawdown, com custos no backtest.

#### Sistema de memória
Memória de experimento: *recorder* salva modelos/datasets/predições e permite recarregar (com endurecimento de segurança recente: carregamento restrito e `trusted=True` explícito em builds novos). Online serving mantém modelos rolando (rolling retraining). Não há memória episódica de agente.

#### Validação estatística
É dos mais rigorosos em desenho de benchmark: mesmos datasets (Alpha158/Alpha360), universos (CSI300/CSI500 etc.), splits treino/validação/teste e médias com desvio em **20 execuções com seeds diferentes** na página de benchmarks. Exemplo verificado (CSI300, Alpha158): LightGBM IC 0,0448, Rank IC 0,0469, retorno anualizado 0,0901, IR 1,0164, MDD −0,1038; em Alpha360, LightGBM IC 0,0400, IR 0,7632, MDD −0,0659; Transformer em Alpha360 com retorno anualizado negativo (−0,0270) — ou seja, a tabela também mostra modelos que perdem, o que aumenta a credibilidade. Trabalhos posteriores sobre os mesmos universos mostram ICs bem menores fora do recorte original, reforçando que benchmark ≠ promessa.

#### Gestão de risco
Modelagem de risco e otimização de portfólio fazem parte da cadeia (ex.: *planning-based portfolio optimization*, estratégias top-k com custos), mas Qlib é **camada de pesquisa**, não sistema de trading: análises consultadas e a própria documentação indicam ausência de conectividade nativa com broker e limitação do online serving para gerar ordens do dia seguinte com dados públicos. O risco de produção (limites, kill switch, reconciliação) teria de ser construído fora.

#### Limitações conhecidas
- Dataset oficial temporariamente desativado (política de dados); usuário traz os próprios dados.
- Foco histórico em ações (China A-shares/CSI, S&P 500 etc.); cripto/Binance exige adaptador próprio.
- Modelos profundos são instáveis entre seeds; julgar por uma única execução é estatisticamente frágil (a própria comunidade recomenda 20+ repetições).
- Mudanças de segurança recentes (expressões restritas, `trusted`) quebram configs antigas.

#### Resultados reproduzíveis
Benchmarks oficiais reproduzíveis via `qrun` e YAMLs em `examples/benchmarks/`, com métricas médias ± desvio em 20 seeds. São **resultados históricos em universos/períodos específicos**, úteis para comparar modelos entre si — não para prometer retorno. O exemplo LightGBM+Alpha158 acima é o tipo de número que deve ser citado sempre com universo, período, custos e desvio.

#### Licença de utilização comercial
**MIT License** (copyright Microsoft Corporation). Uso comercial do código permitido com aviso; sem garantia. A licença cobre o código, não os dados.


---

### 4.6 QuantConnect LEAN

**Repositório:** `QuantConnect/Lean` · **Licença do motor:** Apache License 2.0

#### Arquitetura
Motor de trading algorítmico **orientado a eventos**, núcleo em C# com estratégias em Python ou C#, que roda pesquisa, backtest, otimização e live a partir do mesmo código de estratégia. Características centrais: dados point-in-time sem survivorship bias (splits, dividendos, listagens/delistagens tratados), seleção de universo algorítmica, portfólio multiativos (ações, forex, opções, futuros, índices, cripto, CFDs), eventos agendados, dados customizados e modelos plugáveis de slippage, fill, taxas, margem/settlement e brokerage. O **Algorithm Framework** estrutura a estratégia em cinco modelos plugáveis em sequência: Universe Selection → Alpha Creation → Portfolio Construction → Execution → Risk Management.

#### Métodos de aprendizagem
O motor é agnóstico: o modelo Alpha pode ser regra, indicador (100+ embutidos) ou ML (Python é o caminho natural para ML; C# para velocidade). LEAN não treina modelos por si; fornece o ambiente onde modelos são pesquisados (Jupyter), backtestados e executados sem reescrever a estratégia.

#### Sistema multiagentes
Não há agentes LLM nativos. A modularidade é por **modelos** (universo, alpha, portfólio, execução, risco), não por agentes que debatem. Um sistema multiagente externo poderia emitir *insights* para o modelo Alpha, mas isso seria construção do usuário. **[Não verificado como recurso nativo.]**

#### Modelos matemáticos
Construção de portfólio com modelos prontos: Equal Weighting, **Mean-Variance** e **Black-Litterman**, além de modelos customizados. Execução com modelos de fill/slippage/impacto e taxas configuráveis. Risco com modelos plugáveis (ver abaixo). A matemática financeira é clássica e explícita — o oposto de “caixa-preta de LLM”.

#### Sistema de memória
Estado do portfólio/ordens mantido pelo motor (posições, PnL, buying power, margem) e *Insight Manager* para insights de alpha. Persistência/recuperação de estado em live depende da implantação (nuvem vs. local). Não há memória de aprendizado entre backtests além dos artefatos que o usuário salva.

#### Validação estatística
Backtest orientado a eventos com dados point-in-time e contabilidade de eventos corporativos reduz vieses clássicos (survivorship, look-ahead de universo). Otimização de parâmetros é suportada (com o risco usual de overfitting — o motor não elimina esse risco, apenas o torna mensurável). A validação estatística formal (testes de significância, CPCV etc.) não é o foco do motor; é responsabilidade do pesquisador. **[Não verificado: testes de significância embutidos equivalentes aos do Jesse.]**

#### Gestão de risco
Modelos de risco plugáveis, combináveis, passivos ou ativos (hedge): `MaximumDrawdownPercentPerSecurity` (liquida e cancela insights ao atingir drawdown por ativo; padrão 5%), `MaximumDrawdownPercentPortfolio`, `MaximumUnrealizedProfitPercentPerSecurity`, `MaximumSectorExposureRiskManagementModel` (padrão 20% por setor) e `TrailingStopRiskManagementModel`, além de modelo nulo padrão. O brokerage model valida ordens (tipos suportados, taxas, alavancagem) antes do envio. É gestão de risco **em código, pré e pós-trade**, embora dentro do algoritmo — um motor de risco organizacional independente exigiria camada externa de supervisão.

#### Limitações conhecidas
- Ecossistema comercial ao redor: nuvem, dados e LEAN CLI têm planos/termos próprios; rodar bem localmente exige montar dados e infraestrutura.
- Curva de aprendizagem alta (C#/Python, conceitos do framework).
- Releases no GitHub não refletem o ritmo (builds contínuos); é preciso acompanhar tags/builds.
- Números de marketing da página (“$100B/mo”, “300+ hedge funds”) são alegações do fornecedor, **não verificadas independentemente** nesta pesquisa.

#### Resultados reproduzíveis
Não há resultado único do LEAN: ele é o motor. O reproduzível é o backtest de cada algoritmo com dados point-in-time e modelos de custo declarados. Qualquer performance é do algoritmo+dados+custos, histórica e simulada.

#### Licença de utilização comercial
**Apache License 2.0** para o motor LEAN: uso comercial, modificação e distribuição permitidos sem royalties, mantendo avisos; concessão de patentes incluída. QuantConnect Cloud, dados baixados via QuantConnect e o CLI seguem termos separados (a documentação do CLI exige organização em plano pago, segundo fontes consultadas). Rodar o motor a partir do fonte/Docker é o caminho livre de conta.

---

### 4.7 Hummingbot

**Repositório:** `hummingbot/hummingbot` · **Licença:** Apache License 2.0 (Gateway também Apache 2.0; API/Condor MIT, segundo fontes consultadas)

#### Arquitetura
Framework Python/Cython para bots em exchanges centralizadas e descentralizadas, com **conectores padronizados** (50+; categorias CLOB CEX, CLOB DEX e AMM DEX via Gateway em TypeScript). Estratégias em três gerações: **Scripts** (arquivo único), **Controllers V2** (reutilizáveis, backtestáveis, ajustáveis ao vivo) e **Executors** (blocos que gerenciam o ciclo de vida de ordens: position, DCA, grid, arbitragem, XEMM, TWAP, LP), além das estratégias V1 legadas (Pure Market Making, Avellaneda, Cross-Exchange). O cliente roda um bot por instalação (`hbot` CLI/TUI/Docker); Hummingbot API + Condor permitem orquestrar múltiplos bots e conectar LLMs.

#### Métodos de aprendizagem
O núcleo é **determinístico/paramétrico** (market making, arbitragem), sem ML embutido verificável como padrão. A camada de IA é externa: **Condor**, descrito como “AI harness” que conecta decisão via LLM à execução determinística via API (Telegram/web). Quants Lab oferece notebooks para pesquisa/backtest. Ou seja: IA propõe, executores determinísticos executam — desenho semelhante ao princípio do AI Hedge Fund.

#### Sistema multiagentes
Não no núcleo. Condor pode operar múltiplas instâncias/agentes, mas o sistema de trading em si é bot+controllers+executors. Múltiplos bots coordenados exigiriam orquestração externa (API/Condor).

#### Modelos matemáticos
Market making com modelos explícitos. O exemplo clássico é **Avellaneda–Stoikov**: preço de reserva `r(s,q,t,σ) = s − q·γ·σ²·(T−t)` e spread ótimo `δᵃ+δᵇ = γσ²(T−t) + (2/γ)·ln(1+γ/κ)`, onde γ é aversão ao risco de inventário, σ volatilidade e κ liquidez do livro. A adaptação do Hummingbot adiciona `order_amount_shape_factor`, limiar de volatilidade para recalibrar e tempo de fechamento finito recorrente. Executores de posição usam o **Triple Barrier Method** (take profit, stop loss, limite de tempo, + trailing stop opcional), popularizado por López de Prado para rotulagem em ML e aqui usado como regra de saída ao vivo.

#### Sistema de memória
Estado operacional do bot (ordens, posições, inventário), configs versionáveis e logs; paper trading é um conector (`*_paper_trade`) que lê dados públicos e simula ordens. Não há memória de aprendizado entre sessões além de configs/relatórios que o usuário mantém.

#### Validação estatística
Controllers V2 são backtestáveis e o Quants Lab apoia pesquisa em notebooks. A validação estatística formal (significância, Monte Carlo) **não foi verificada como recurso central embutido**; o foco é execução e backtest de estratégias de liquidez/arbitragem, onde o risco dominante é inventário e seleção adversa, não apenas “acertar a direção”. **[Não verificado: suíte estatística embutida.]**

#### Gestão de risco
Risco em nível de executor/estratégia: triple barrier em cada posição, spreads mínimos/máximos, controle de inventário (preço de reserva desloca cotações contra o inventário acumulado), refresh de executores e cooldowns. Não há, nas fontes consultadas, um motor de risco de portfólio independente com veto sobre todos os bots — isso ficaria para a camada API/Condor ou supervisão externa. **[Não verificado: risco de portfólio central nativo.]**

#### Limitações conhecidas
- Voltado a desenvolvedores; operar market making exige entender inventário, taxas, latência e seleção adversa.
- Estratégias V1 legadas sem manutenção ativa; documentação de algumas estratégias antigas pode estar defasada.
- Volume reportado pela rede (“$34 bilhões em 140+ venues no último ano”, README) é métrica de uso, não de lucro — market making pode perder dinheiro mesmo com volume alto.
- Chaves de API/carteiras ficam com o usuário; risco operacional é real em live.

#### Resultados reproduzíveis
Não há benchmark oficial de rentabilidade reproduzível: resultados dependem de venue, par, spread, inventário, taxas e regime. O reproduzível são configs e backtests V2 nas condições declaradas. Volume agregado reportado não é evidência de lucro.

#### Licença de utilização comercial
**Apache License 2.0** para o codebase principal: uso comercial permitido com avisos; sem garantia. Componentes do ecossistema têm licenças próprias (API/Condor MIT segundo fontes consultadas) — verificar por componente antes de redistribuir.

---

### 4.8 TensorTrade

**Repositório:** `tensortrade-org/tensortrade` · **Licença:** Apache License 2.0

#### Arquitetura
Framework Python de RL com componentes componíveis: `TradingEnv` (Gym/Gymnasium) montado a partir de **Observer** (features em janela), **ActionScheme** (padrão BSH — Buy/Sell/Hold), **RewardScheme** (padrão PBR — Position-Based Returns), **Portfolio** (carteiras/posições), **DataFeed**, **Exchange** simulada (comissão configurável), Broker/OMS com modelagem de slippage. Versões recentes organizam o repositório como workspace com núcleo `tensortrade` e pacote opcional `tensortrade-platform` (dashboard, API, live) — o núcleo não depende da plataforma. **[Estrutura de dois pacotes verificada via fonte do repositório espelhado; confirmar no commit alvo.]**

#### Métodos de aprendizagem
Reinforcement learning profundo. Nos experimentos atuais documentados, agentes **PPO** treinados com Ray RLlib; há scripts de treino simples, treino distribuído (Ray), otimização com Optuna e configuração “best”. Historicamente o framework usava Keras/TensorFlow e agentes próprios; a documentação atual recomenda RLlib.

#### Sistema multiagentes
Não. Um agente RL por ambiente; múltiplos agentes exigiriam ambientes/coordenação customizados.

#### Modelos matemáticos
MDP de trading: observação = janela de features de preço; ação discreta BSH (ou esquemas alternativos); recompensa PBR (retorno baseado na posição, desenhada para ser mais estável que variação bruta de caixa). O OMS modela ordens, comissões e slippage. A matemática é a de RL (política, valor, otimização de recompensa acumulada), não otimização de portfólio clássica.

#### Sistema de memória
A memória é a do algoritmo RL (política/rede de valor, buffers conforme o algoritmo) e checkpoints de treino. Não há memória textual/episódica de decisões.

#### Validação estatística
A documentação atual inclui tutoriais de **walk-forward validation**, detecção de overfitting e análise de comissões — sinal de maturidade metodológica. O log de experimentos (`EXPERIMENTS.md`) registra treino walk-forward, Optuna (20 trials) e análise de impacto de comissão em BTC/USD.

#### Gestão de risco
Risco sobretudo via desenho de recompensa/ação e custos no ambiente (comissão configurável, slippage no OMS). Não foram verificados limites duros de portfólio, kill switch ou motor de risco independente como componentes centrais. **[Não verificado: gestão de risco de portfólio embutida.]** As prioridades de contribuição listadas pelo projeto são justamente reduzir frequência de trading e recompensas cientes de comissão.

#### Limitações conhecidas
- Histórico de status beta/alpha em versões antigas (“use very cautiously in production”); verificar maturidade do commit alvo.
- Resultado central dos experimentos é um alerta: o agente só “acerta a direção” sem comissão; com comissão realista, perde para o buy-and-hold no recorte testado (ver abaixo).
- Overtrading destrói o edge via custos — limitação estrutural de RL com recompensa mal calibrada.
- Dependências pesadas (Ray, TensorFlow) e conflitos de versão documentados.

#### Resultados reproduzíveis
**Resultados históricos divulgados pelo projeto (PPO em BTC/USD, teste de 30 dias, 16 set–16 out 2025; BTC −3,55% no período):** agente com 0% de comissão +US$ 239 (+US$ 594 vs. buy-and-hold); agente com 0,1% de comissão −US$ 650 (−US$ 295 vs. buy-and-hold); buy-and-hold −US$ 355. A leitura correta é: há sinal direcional fraco no recorte, **insuficiente para pagar os custos de transação**. É um dos exemplos mais honestos e reproduzíveis desta pesquisa — e prova o contrário de uma promessa de lucro.

#### Licença de utilização comercial
**Apache License 2.0.** Uso comercial permitido com avisos; sem garantia.

---

### 4.9 NautilusTrader

**Repositório:** `nautechsystems/nautilus_trader` · **Licença:** GNU Lesser General Public License v3.0

#### Arquitetura
Plataforma de trading **nativa em Rust** com Python como plano de controle (estratégias/configuração em Python; núcleo compilado para matching, cache, relógios e barramento de mensagens). Arquitetura orientada a eventos com DDD, mensageria (pub/sub, request/response, ponto a ponto), *ports and adapters* e *crash-only design*. Componentes centrais: `NautilusKernel` (orquestra o núcleo compartilhado), `MessageBus`, `Cache` (estado em memória), `DataEngine`, `ExecutionEngine`, `RiskEngine`, `Portfolio` e `Trader`. Três contextos compartilham o mesmo kernel: **Backtest** (histórico + execução simulada), **Sandbox** (tempo real + execução simulada) e **Live** (tempo real + venues reais/paper) — paridade backtest/live por desenho, com relógio simulado vs. real como principal diferença. Processamento central em thread única para ordenação determinística de eventos.

#### Métodos de aprendizagem
Agnóstico: estratégias e *actors* em Python podem implementar regras, ML ou RL; o motor fornece indicadores e infraestrutura, não um método de aprendizagem próprio. O foco é **execução determinística de alta fidelidade**, não descoberta de alpha.

#### Sistema multiagentes
Não é multiagente LLM. O `Trader` registra múltiplos *actors*, estratégias e algoritmos de execução no mesmo nó, coordenados pelo barramento — multiestratégia, não multiagente deliberativo. Agentes LLM externos poderiam publicar sinais via adapters, como construção do usuário.

#### Modelos matemáticos
Modelagem de mercado/execução: tipos de valor com precisão fixa, livros de ordens, fills simulados configuráveis (latência, slippage, liquidez), contabilidade de margem/PnL realizado e não realizado, exposição. Algoritmos de execução (ex.: TWAP) são plugáveis. A matemática é de microestrutura e contabilidade, não de predição.

#### Sistema de memória
`Cache` em memória com backing opcional em banco para persistir estado configurado entre reinicializações; backing externo do barramento (ex.: Redis) para transporte ao vivo, com recuperação durável atribuída ao cache/event store. Componentes seguem máquina de estados finita (READY, RUNNING, DEGRADED, FAULTED etc.) com transições controladas — memória operacional rigorosa, sem “aprendizado” entre sessões.

#### Validação estatística
A validação é por **fidelidade de replay**: backtests reproduzem a mesma sequência de eventos (catálogos de dados, relógio simulado, mesmo código de estratégia/risco/execução), permitindo depurar produção reexecutando sessões históricas. Testes de significância/Monte Carlo não são o foco embutido verificado; a estatística fica para a camada de pesquisa do usuário. **[Não verificado: suíte estatística embutida.]**

#### Gestão de risco
`RiskEngine` dedicado, **antes** da venue: valida campos da ordem, saldo, quantidades, notionais, comportamento reduce-only e estado de trading; aplica limites configuráveis de taxa de submissão/modificação; monitora eventos de ordem/posição. Se uma checagem falha, a estratégia recebe `OrderDenied` e a ordem nunca chega à venue. O `ExecutionEngine` coordena com o risco e trata reconciliação de relatórios da venue. É o desenho de risco pré-trade mais “motor independente” entre os motores analisados — ainda assim, limites de portfólio/drawdown organizacionais precisariam ser configurados/estendidos pelo usuário.

#### Limitações conhecidas
- Rigidez: precisão fixa, configuração imutável e ciclo de vida estrito aumentam a curva de aprendizagem.
- Transição de versões (1.x com Cython vs. 2.0 Rust/PyO3) pode gerar divergência entre documentação “latest” e pacote estável — fixar versão é essencial.
- LGPL + CLA podem importar para empresas que queiram contribuir ou fechar modificações da biblioteca.
- Não descobre estratégias: sem alpha próprio, é infraestrutura (excelente, mas infraestrutura).

#### Resultados reproduzíveis
Não há benchmark de rentabilidade do motor (ele não promete alpha). O reproduzível é a **reexecução determinística** de backtests/sessões com os mesmos dados e config. Qualquer PnL é da estratégia do usuário, histórico e simulado até prova em paper/live.

#### Licença de utilização comercial
**GNU Lesser General Public License v3.0 (LGPL-3.0; o projeto usa LGPL-3.0-only).** Uso comercial permitido, inclusive ligado a software proprietário, mantendo a biblioteca (e suas modificações) aberta sob LGPL e preservando a capacidade de substituição/relink exigida pela licença. Contribuições exigem CLA. Builds com `hypersync` incluem código MPL-2.0 de terceiro, conforme o projeto. Não é aconselhamento jurídico.

---

### 4.10 Jesse (jesse-ai)

**Repositório:** `jesse-ai/jesse` · **Licença do núcleo:** MIT License · **Paper/live:** plugin oficial separado com licença comercial

#### Arquitetura
Framework Python para pesquisar, backtestar, otimizar e (via plugin) operar estratégias próprias, principalmente cripto. Motor de backtest **minuto a minuto** sem look-ahead bias (por desenho), múltiplos símbolos/timeframes simultâneos, ordens market/limit/stop com escolha inteligente, fills parciais, alavancagem/short, dashboard web com editor de código, gráficos interativos sincronizados (candles, indicadores, ordens, trades) e Research API/Jupyter. Indicadores (300+ anunciados) com implementações nativas em Rust para velocidade. Requer PostgreSQL e Redis na implantação típica, segundo fontes consultadas.

#### Métodos de aprendizagem
Principalmente **regras** escritas pelo usuário (`should_long/short`, `go_long/short`, `update_position`), com:
- **Otimização** de hiperparâmetros via Optuna + Ray (paralelismo), com cross-validation mencionada no README.
- **Pipeline de ML embutido:** coletar features/labels em backtest (`record_features`/`record_label`), treinar qualquer estimador compatível com scikit-learn (binário, multiclasse, regressão) com relatório de importância/calibração, e implantar com `ml_predict()`/`ml_predict_proba()` dentro da estratégia.
- **RL:** anunciado como “Coming Soon” no README — não tratar como disponível. **[Verificado como futuro, não como recurso atual.]**
- **Jesse MCP:** servidor local Model Context Protocol para assistentes de IA (Claude, Codex, Cursor etc.) escreverem estratégias e rodarem backtests/testes — IA como copiloto de pesquisa, não como trader autônomo embutido.

#### Sistema multiagentes
Não. É framework de estratégia única (múltiplas rotas símbolo/timeframe). O MCP conecta um assistente externo; não há firma de agentes debatendo.

#### Modelos matemáticos
Indicadores técnicos, sizing (ex.: `size_to_qty` com fração do saldo), take profit/stop loss percentuais e métricas de performance abrangentes. Na validação: **Rule Significance Testing** por bootstrap estacionário (distribuição nula por reamostragem de blocos contíguos da série de retornos centrada em zero; p-valor = fração de médias simuladas ≥ média observada) e **Monte Carlo** em dois métodos (ver abaixo). Retorno anualizado do teste de significância é escalonamento grosseiro do retorno médio por barra — a documentação manda tratá-lo como sinal direcional, não previsão de PnL.

#### Sistema de memória
Persistência em PostgreSQL (candles, sessões, resultados), modelos ML salvos e sessões de testes de significância/Monte Carlo consultáveis no dashboard. Memória operacional/de experimento, sem reflexão de agente.

#### Validação estatística
É o ponto mais forte do Jesse entre os motores:
- **Rule Significance Test:** testa se o timing de entrada tem edge histórico ou poderia surgir por acaso; interpreta p ≤ 0,05 como significativo, com aviso explícito de que significância **não garante lucros futuros**. Exemplos documentados: EMA crossover com ADX em BTC-USDT 4h (2023–2024) com p = 0,047 (significativo) vs. estratégia aleatória com p = 0,112 (sem edge, apesar de média positiva por drift).
- **Monte Carlo — trade-order shuffling:** embaralha a ordem dos trades e reconstrói a curva; intervalos de confiança 90%/95%, percentis e p-valores por métrica.
- **Monte Carlo — candles-based:** roda backtests em candles levemente perturbados (ex.: ruído gaussiano) para testar robustez a outros caminhos de mercado.
- Benchmark em lote comparando timeframes/símbolos/estratégias.
Em conjunto, é uma defesa explícita contra overfitting e contra confundir sorte com habilidade.

#### Gestão de risco
Helpers de risco embutidos, stop loss/take profit por posição, sizing por fração de capital, suporte a alavancagem/short com controles de margem do framework e alertas (Telegram/Slack/Discord). Porém, auditoria independente consultada observou que a execução live/paper real vive no plugin fechado `jesse_live`, não inspecionável no repositório público — logo, controles de execução ao vivo (caps de ordem, circuit breakers, reconciliação) **não puderam ser verificados** nessa auditoria. Para simulação/backtest, o risco é verificável; para live, depende do plugin licenciado.

#### Limitações conhecidas
- **Fronteira comercial:** núcleo MIT livre, mas paper/live exigem plugin oficial com licença ativa (`LICENSE_API_TOKEN`); preços/planos na jesse.trade (fonte consultada citou planos lifetime a partir de US$ 899 em out/2026 — verificar preço atual antes de qualquer decisão).
- Sem releases no GitHub (tags/commits); fixar commit/versão PyPI.
- RL ainda futuro; ML depende de labels/features bem desenhados pelo usuário (risco de leakage se labels usarem futuro indevidamente fora do desenho previsto).
- Otimização com Optuna também pode overfittar se não for combinada com significância/Monte Carlo fora da amostra.

#### Resultados reproduzíveis
Não há estratégia oficial com rentabilidade prometida. O reproduzível são os **testes**: dado o mesmo dataset de candles e config, backtest, significância e Monte Carlo devem reproduzir métricas/p-valores (Monte Carlo com seed/paralelismo pode variar em detalhes — registrar seed e nº de simulações). Exemplos da documentação são ilustrativos e históricos.

#### Licença de utilização comercial
**MIT License** para o repositório `jesse-ai/jesse` (copyright Jesse.Trade): uso comercial do núcleo permitido com aviso. **O plugin de live/paper trading tem licença comercial separada** e exige licença ativa; a MIT do núcleo não cobre esse plugin. Não é aconselhamento jurídico.


---

## 5. Lições aplicáveis a um sistema multiagente de simulação financeira (24 agentes, motor de risco independente, dados Binance, sem dinheiro real)

Contexto-alvo: simulação com 24 agentes, motor de risco independente, dados públicos da Binance, **sem dinheiro real**. As lições abaixo traduzem os achados para esse desenho. Nenhuma lição autoriza prometer rentabilidade; todas tratam de engenharia, validação e governança da simulação.

### 5.1 Princípio-mestre: LLM propõe, código dispõe (AI Hedge Fund + Hummingbot/Condor)

Adotar como regra não negociável: **o LLM nunca toca na ordem**. Agentes produzem objetos tipados e limitados (ex.: `Signal{ativo, direção, horizonte, confiança, tese, evidências[], invalidação}`), nunca ordens. Código determinístico converte sinais em intenções, o motor de risco independente aprova/corta/veta, e só então o simulador executa. Isto separa três falhas distintas: raciocínio ruim (LLM), dimensionamento ruim (código) e risco inaceitável (veto) — cada uma auditável separadamente.

### 5.2 Arquitetura em camadas com contratos (LEAN + Qlib + NautilusTrader)

Estruturar os 24 agentes sobre um pipeline com contratos explícitos, inspirado no Algorithm Framework do LEAN:

1. **Universo/Dados:** seleção point-in-time dos pares Binance (evitar survivorship: usar pares listados na data simulada, tratar delistings/suspensões).
2. **Alpha/Hipóteses:** agentes analistas/pesquisadores geram sinais com evidências e prazo de validade.
3. **Portfólio:** construção determinística de pesos-alvo (equal weight, volatility targeting, caps por ativo/setor) — nunca “o LLM decidiu 37,4%”.
4. **Risco independente:** motor separado, sem acesso aos prompts, que recebe apenas intenções + estado e devolve aprova/reduz/veta com motivo codificado.
5. **Execução simulada:** fills com taxas Binance, spread, slippage e latência modelados; decisão em T executa em T+1 (ou próximo candle) para eliminar o viés de julgar e preencher ao mesmo preço.
6. **Contabilidade:** ledger append-only encadeado por hash (lição do AI Hedge Fund) — NAV é histórico, não reset.

A paridade backtest/paper do NautilusTrader deve ser a meta: o mesmo código de estratégia/risco roda em replay histórico e em simulação ao vivo (sandbox), mudando só relógio e fonte de dados.

### 5.3 Papéis dos 24 agentes: especialização com debate contido (TradingAgents, com correções)

O debate bull/bear e a revisão de risco do TradingAgents são úteis como **gerador de hipóteses e de contra-argumentos**, mas precisam de três correções:

- **Orçamento de debate:** rondas fixas e baratas (ex.: 1 ronda bull/bear + 1 ronda de risco), com modelos “quick” para triagem e “deep” só para casos que passarem filtros numéricos. Registrar custo por decisão (tokens, chamadas, tempo) como métrica de primeira classe — o paper do TradingAgents mostra que custo inviabiliza backtests longos se não for controlado.
- **Evidência obrigatória:** cada agente cita dados point-in-time (candle fechado, livro, funding, notícias com timestamp ≤ decisão). Sem evidência verificável, o sinal nasce com confiança zero.
- **Anti-contaminação:** ocultar do prompt informações que o LLM pode ter memorizado quando isso enviesar o teste (lição da correção v2.4.1 do AI Hedge Fund: ocultar ticker/setor/datas em certos prompts), e preferir avaliação *forward* (paper ao vivo) para LLMs, porque backtest em período dentro do treino do modelo é contaminado por desenho.

Sugestão de agrupamento dos 24 (ilustrativo, a adaptar): 6 agentes de dados/regime (tendência, volatilidade, liquidez/spread, funding, fluxo, macro-notícias), 8 agentes de alpha (momentum, reversão, breakout, pares relativos, volatilidade, microestrutura, sentimento, eventos), 4 agentes de debate/qualidade (bull, bear, cético estatístico, auditor de evidências), 3 agentes de portfólio (construtor, otimizador de custos, gestor de caixa), 3 agentes de supervisão (risco deliberativo — apenas aconselha; o veto é do motor determinístico —, compliance de simulação, relator/auditor). O motor de risco independente **não é um dos 24**: é código determinístico fora do enxame.

### 5.4 Motor de risco independente: limites duros, pré-trade e pós-trade (NautilusTrader + LEAN + Freqtrade Protections)

Implementar como serviço separado, com autoridade de veto e sem dependência de LLM:

- **Pré-trade (estilo RiskEngine do NautilusTrader):** validar campos, saldo virtual, quantidade, notional, estado (dados frescos? conexão ok? relógio ok?), rate limits de submissão/modificação e reduce-only quando aplicável. Falha ⇒ `OrderDenied` com código de motivo; a intenção nunca chega ao simulador.
- **Limites de portfólio (estilo LEAN):** exposição bruta/líquida, cap por ativo (ex.: 25% como teto inicial de simulação), cap por “setor” cripto (L1, DeFi, memes etc.), drawdown máximo por ativo e de portfólio com liquidação simulada e cancelamento de sinais.
- **Protections (estilo Freqtrade):** StoplossGuard (pausa após N stops numa janela), MaxDrawdown (pausa geral), LowProfitPairs (quarentena de pares), CooldownPeriod (sem reentrada imediata).
- **Degradação por drawdown (exemplo do AI Hedge Fund):** reduzir tamanho após −10% do pico e ir a caixa após −20% — como regra de simulação a calibrar, não como verdade financeira.
- **Kill switch e estado seguro:** parada manual/automática que cancela intenções pendentes e congela novas entradas, mantendo saídas redutoras de risco. Em simulação sem dinheiro real, o kill switch protege a integridade do experimento e treina o procedimento.
- **Bloqueio por dados velhos:** se WebSocket/REST da Binance falhar ou candles estiverem atrasados além do limiar, nenhuma nova operação simulada — apenas gestão de posições existentes. Dados desatualizados = estado `DEGRADED/FAULTED` (vocabulário útil do NautilusTrader).

### 5.5 Execução simulada realista: custos decidem (TensorTrade + Hummingbot)

A lição mais cara do TensorTrade deve virar regra: **toda estratégia é avaliada líquida de custos desde o primeiro dia**. Modelar na Binance simulada:

- Taxas maker/taker por nível, spread bid-ask observado, slippage por tamanho vs. profundidade do livro, latência e fills parciais.
- Saídas por **triple barrier** (take profit, stop loss, limite de tempo + trailing opcional) definidas na entrada — posição sem saída definida não nasce.
- Para agentes de liquidez/market making simulados, usar preço de reserva e spread à la Avellaneda–Stoikov como modelo de referência, com controle de inventário explícito.
- Penalizar overtrading na função objetivo: turnover, custo por trade e tempo médio de posição são métricas de portão, não curiosidades.

### 5.6 Validação estatística como portão, não como relatório (Jesse + Qlib + FreqAI)

Nenhum agente/estratégia ganha “capital virtual” sem passar por um portão em camadas:

1. **Significância da regra (Jesse):** bootstrap estacionário sobre o sinal de entrada; p > 0,10 ⇒ ideia arquivada sem backtest completo. Lembrar: significância histórica não garante futuro.
2. **Backtest líquido de custos** com dados point-in-time, decisão T → execução T+1, e comparação obrigatória com baselines simples (buy-and-hold do par, média móvel, portfólio equal-weight rebalanceado).
3. **Monte Carlo duplo (Jesse):** embaralhar ordem dos trades e perturbar candles; se o resultado original for outlier otimista, é overfitting até prova em contrário.
4. **Walk-forward / retreino deslizante (FreqAI/TensorTrade):** treinar em janela passada, testar na seguinte, rolar — nunca otimizar no período de teste. Hyperopt/Optuna só dentro da janela de treino, com perda ajustada a risco (Sharpe/Sortino/Calmar com penalidade de drawdown), e orçamento de tentativas registrado (cada tentativa conta contra a credibilidade estatística).
5. **Métricas de sinal estilo Qlib:** IC/Rank IC por dia, ICIR, retorno em excesso líquido, IR, MDD e turnover, com média ± desvio em múltiplas seeds quando houver aleatoriedade. Julgar modelo por uma única execução é proibido pelo protocolo.
6. **Paper forward:** só após 1–5, a estratégia roda em simulação ao vivo (dados Binance em tempo real, dinheiro fictício) por período pré-registrado. Promoção entre estágios exige aprovação humana registrada — autoaperfeiçoamento sem portão é proibido (princípio do VISION.md do AI Hedge Fund: CPCV/PBO como checagens de overfitting antes de capital, ainda que aqui o “capital” seja virtual).

Pré-registrar cada experimento (hipótese, universo, período, custos, métricas, critério de sucesso/falha) antes de rodar — a cultura de pré-registro vista nas críticas ao TradingAgents é o antídoto contra “pescar” resultados.

### 5.7 Memória: ledger, scorecards e reflexão auditável (AI Hedge Fund + TradingAgents corrigido)

Três memórias distintas, sem misturar:

- **Memória contábil (imutável):** ledger encadeado por hash com cada decisão, intenção, veto do risco, fill simulado, custos e PnL. É a fonte da verdade.
- **Memória de desempenho (scorecards):** por agente e por estratégia — hit rate, slugging (ganho médio/perda média), IC, turnover, custo por decisão, taxa de veto do risco e motivos. Agentes com scorecard persistentemente ruim perdem peso/voto por regra determinística, não por “impressão” de outro LLM.
- **Memória reflexiva (texto, com quarentena):** resumos pós-trade (“o que esperávamos, o que aconteceu, o que mudaria”) podem alimentar prompts futuros, mas entram com data, escopo e expiração, e nunca sobrescrevem o ledger. Reflexão sem evidência vira narrativa — e narrativa não dimensiona posição.

### 5.8 Dados Binance: point-in-time, relógios e qualidade (LEAN + Qlib + FinRL)

- Guardar candles/trades/livro com timestamp de evento e de recepção; decisões só podem usar dados com timestamp ≤ instante da decisão (anti-look-ahead).
- Universo point-in-time: pares que existiam e eram líquidos na data simulada; registrar listagens, delistings, suspensões e mudanças de tick/lot size.
- Indicadores calculados só com candles fechados; features com janela exigem warm-up explícito.
- Qualidade: detectar gaps, candles duplicados, outliers e divergência REST vs. WebSocket; dado suspeito ⇒ agente de dados marca o par como não operável naquele ciclo.
- Respeitar rate limits/cache/reconexão e registrar a origem de cada dado (REST, WebSocket, arquivo) — proveniência faz parte do resultado.

### 5.9 Aprendizagem: onde cada método entra (e onde não entra)

- **LLMs (família A):** gerar hipóteses, ler notícias/fundamentais, debater e narrar. Não dimensionam, não executam, não vetam.
- **ML supervisionado (Qlib/FreqAI/Jesse ML):** pontuar pares cross-sectionalmente (ranking) e filtrar sinais; labels com horizonte e purga anti-leakage; retreino deslizante com expiração de modelo (modelo velho não opera).
- **RL (FinRL/TensorTrade):** apenas em sandbox de pesquisa, com recompensa líquida de custos e penalidade de turnover; nenhum agente RL entra no portfólio simulado principal sem passar pelo mesmo portão estatístico — o resultado do TensorTrade (lucro só sem comissão) é o padrão a superar, não a exceção.
- **Regras clássicas:** baselines permanentes. Se um agente complexo não bate uma média móvel simples líquida de custos fora da amostra, o complexo volta para a prancheta.

### 5.10 Governança da simulação e comunicação de resultados

- **Sem dinheiro real, sem exceção:** chaves apenas de leitura/dados públicos; nenhuma chave com permissão de trade conectada ao simulador. Separar credenciais de dados de qualquer credencial futura por desenho.
- **Resultados sempre com contexto:** período, universo point-in-time, custos assumidos, slippage, nº de trades, turnover, MDD, comparação com baselines e intervalos (Monte Carlo). Proibido divulgar “retorno” sem drawdown e sem custos.
- **Linguagem honesta:** “a simulação rendeu X% no período Y nas condições Z” — nunca “o sistema rende X%” ou qualquer promessa. Resultados históricos simulados não comprovam rentabilidade futura.
- **Custo de IA no P&L do experimento:** tokens/chamadas por decisão entram no relatório de desempenho por estratégia; uma estratégia “lucrativa” que gasta mais em LLM do que o ganho simulado é, economicamente, perdedora.
- **Licenças no desenho:** preferir componentes MIT/Apache para o núcleo próprio; tratar GPL (Freqtrade) como inspiração de desenho ou uso interno sem distribuição derivada, e LGPL (NautilusTrader) com atenção às obrigações da biblioteca. Registrar a licença de cada dependência num manifesto — decidir depois é caro.

### 5.11 Anti-padrões a evitar (síntese das limitações encontradas)

1. Backtest curto em regime favorável apresentado como prova (TradingAgents 1T/2024).
2. Sharpe extraordinário sem desconfiar do período/cálculo.
3. Otimizar parâmetros até o passado “funcionar” (Hyperopt sem fora-da-amostra).
4. Features massivas sem controle de leakage/overfitting (FreqAI 10k+ sem portão).
5. Universo com survivorship bias (membros atuais projetados no passado).
6. LLM avaliando a própria memória da empresa/ativo sem cegamento.
7. Recompensa de RL que ignora comissão e premia overtrading.
8. Risco apenas deliberativo (“o agente de risco achou ok”) sem veto determinístico.
9. Misturar código de pesquisa e de execução a ponto de o paper divergir do backtest.
10. Divulgar volume/atividade como se fosse lucro.

---

## 6. O que não foi possível verificar

- **TradingAgents:** código exato que gerou a Tabela 1 do paper (não publicado, segundo pré-registro consultado); memória persistente entre execuções e limites duros de risco em código na versão atual — verificados apenas via fontes secundárias.
- **AI Hedge Fund:** benchmark oficial de desempenho reproduzível; implementação integral do portão CPCV/PBO (documentado como princípio/planejado); valores do mandato de exemplo via fonte secundária.
- **FinRL:** desempenho do FinRL-X (repositório separado, fora do escopo detalhado); resultados atuais pós-correção de survivorship no tutorial.
- **Qlib:** desempenho em cripto/Binance (universos oficiais são ações); comportamento do online serving em produção real.
- **LEAN:** alegações comerciais da página (“$100B/mo”, “300+ hedge funds”) — não verificadas independentemente; testes de significância embutidos equivalentes aos do Jesse.
- **Hummingbot:** suíte estatística embutida e motor de risco de portfólio central nativo; lucratividade típica de estratégias de market making (volume reportado não é lucro).
- **TensorTrade:** maturidade de produção do pacote platform/live; gestão de risco de portfólio embutida.
- **NautilusTrader:** suíte estatística embutida; equivalência exata entre documentação “latest” (2.0) e pacote estável 1.x em cada API citada.
- **Jesse:** controles de risco do plugin fechado `jesse_live` (não inspecionável publicamente); preço atual dos planos (valor citado é de fonte de out/2026).
- **Todos:** rentabilidade futura — não verificável por natureza e não prometida por nenhum projeto sério consultado. Licenças resumidas não substituem leitura do texto integral nem aconselhamento jurídico.

Nenhum dos 10 projetos ficou sem verificação básica: todos tiveram repositório, licença e documentação oficial consultados. As lacunas acima são de profundidade (código interno, benchmarks oficiais ou componentes fechados), não de existência.

---

## 7. Fontes

Todas as URLs abaixo foram consultadas nesta pesquisa (busca e/ou abertura de página). URLs são reproduzidas como retornadas pelas ferramentas de busca/abertura.

### TradingAgents
- https://raw.githubusercontent.com/sf3dcom/TradingAgents/main/README.md
- https://www.skillopedia.ai/skills/trading-agents
- https://www.diego-rodriguez.work/blog/tradingagents-multi-agent-llm-trading-2026-guide
- https://www.devpik.com/open-source/tradingagents
- https://bichengwang.github.io/RL-pricing/reports/r2-tradingagents-replication/preregistration/
- https://baba9811.github.io/en/papers/0002-tradingagents-multi-agents-llm-financial-trading-framework/
- https://quantbrainai.net/blog/tradingagents-multi-agent-llm-trading-framework-python/
- https://aitoaihub.com/guides/multi-agent-debate-trading
- https://arxiv.org/abs/2412.20138

### FinRL
- https://github.com/AI4Finance-Foundation/FinRL
- https://ar5iv.labs.arxiv.org/html/2011.09607
- https://www.reviewramble.com/github-repos/finrl
- https://docsearch.algolia.com/mcp/docs/repo/ai4finance-foundation/finrl

### AI Hedge Fund
- https://github.com/virattt/ai-hedge-fund
- https://github.com/virattt/ai-hedge-fund/blob/HEAD/VISION.md
- https://www.ethyai.app/blog/ai-hedge-fund
- https://aistocktradingbots.com/blog/ai-hedge-fund-github/
- https://openpick.ing/r/ai-hedge-fund
- https://docsearch.algolia.com/mcp/docs/repo/virattt/ai-hedge-fund

### Freqtrade
- https://www.freqtrade.io/en/2022.10/freqai/
- https://www.freqtrade.io/en/2022.9.1/freqai-running/
- https://raw.githubusercontent.com/freqtrade/freqtrade/develop/docs/hyperopt.md
- https://www.freqtrade.io/en/2021.9/includes/protections/
- https://www.backtestscore.com/tools/freqtrade
- https://cryptomarkets.tools/tools/freqtrade
- https://openpick.ing/r/freqtrade
- https://freqtradestrategy.com/guides/freqai-guide/

### Microsoft Qlib
- https://github.com/microsoft/qlib
- https://github.com/microsoft/qlib/blob/main/examples/benchmarks/README.md
- https://consultance.ai/blog/qlib-review-2026
- https://rya-sge.github.io/access-denied/2026/11/18/microsoft-qlib-quant-research-platform/
- https://coriva.eu.org/en/qlib-tutorial/

### QuantConnect LEAN
- https://www.lean.io/
- https://consultance.ai/blog/quantconnect-lean-review-2026
- https://fincodelabs.com/en/blog/quantconnect-lean-tutorial
- https://www.quantconnect.com/docs/v2/writing-algorithms/algorithm-framework/risk-management/supported-models
- https://www.northstarcapital.ch/knowledge/quantconnect-and-lean
- https://stockmarketstack.com/tools/lean

### Hummingbot
- https://github.com/hummingbot/hummingbot/blob/HEAD/README.md
- https://hummingbot.org/strategies/v2-strategies/executors/positionexecutor/
- https://hummingbot.org/blog/technical-deep-dive-into-the-avellaneda--stoikov-strategy/
- https://hummingbot.org/blog/dashboard-tutorial-pmm-simple-v2/
- https://fincodelabs.com/en/blog/hummingbot-tutorial
- https://www.exploreai.directory/open-source-alternatives/hummingbot

### TensorTrade
- https://github.com/tensortrade-org/tensortrade
- https://github.com/tensortrade-org/tensortrade/blob/master/docs/EXPERIMENTS.md
- https://github.com/tensortrade-org/tensortrade/blob/master/docs/source/index.rst
- https://docsearch.algolia.com/mcp/docs/repo/tensortrade-org/tensortrade

### NautilusTrader
- https://nautilustrader.io/docs/latest/concepts/architecture/
- https://pypi.org/project/nautilus-trader/
- https://nautilustrader.io/llms.txt
- https://pythonparatrading.com/en/python-trading-course/level-2/nautilustrader-architecture-and-strategies/

### Jesse
- https://github.com/jesse-ai/jesse
- https://docs.jesse.trade/docs/research/monte_carlo
- https://docs.jesse.trade/docs/rule-significance-testing/interpreting-results
- https://docs.jesse.trade/docs/research/rule-significance-testing/usage
- https://fincodelabs.com/en/blog/jesse-trading-framework
- https://python.financial/tools/jesse/
- https://saasfactoryagents.com/bots/jesse-ai-jesse/

---

*Documento de pesquisa para fins de estudo e desenho de sistema de simulação. Não é recomendação de investimento, não promete rentabilidade e não substitui análise jurídica das licenças nem validação independente dos resultados.*
