# AGENT_AUDIT.md — Auditoria dos 24 agentes + desenho dos 8 novos especialistas

**Projeto:** Palácio Quant AI — Palácio Digital, Isaac Ariel (GitHub `zaacariel222`)
**Data da auditoria:** 13/12/2026
**Base auditada:** repositório `zaacariel222/palacio-quant-ai`, público, `main` em `b1ca974` (13/12/2026)
**Método:** apenas análise estática por leitura de texto via API do GitHub (`get_file_contents` / `search_code`). Não foi executado código do repositório, não houve clone, `pip install`, `pytest`, Docker, scripts ou hooks, e nenhum `git` foi rodado dentro de `~/workspace/palacio-quant-ai`.
**Âmbito:** somente pesquisa/simulação. Nenhuma credencial foi exposta, nenhum serviço pago foi contratado, nenhum dinheiro real foi usado.
**Atualização — Fase 05:** a branch `muse/quant-research-lab` **agora existe**, criada a partir de `main b1ca974` em 13/12/2026 (após aprovação do usuário; antes disso, verificado que não existia). Este documento continua sendo produzido **só em staging**, em `~/workspace/quant-research-lab/`. **Não foi feito push.**

> Regra de leitura deste documento: tudo o que não foi verificado em arquivo lido está marcado como **não verificado**. Nenhum resultado financeiro, métrica de agente ou desempenho foi inventado. Não há, nos arquivos lidos, logs de produção, atas de reuniões reais nem resultados de backtest executados — portanto não há números de desempenho a reportar.

## 1. Arquivos lidos (33) e arquivos 404

Todos os 33 arquivos solicitados na tarefa original foram lidos com sucesso (`ok: true` em todos). **Nenhum deles deu 404.**

| Grupo | Arquivos lidos |
|---|---|
| Configs dos 24 agentes | `config/agents/01_atlas.yaml` … `config/agents/24_auditor.yaml` (24 arquivos) |
| Registro / orquestração | `src/palacio/agents/registry.py`, `src/palacio/orchestrator/graph.py`, `src/palacio/orchestrator/analysts.py`, `src/palacio/orchestrator/cycle.py` |
| IA | `src/palacio/ai/gateway.py`, `src/palacio/ai/providers.py` |
| Pesquisa | `src/palacio/research.py` |
| Configuração | `config/models.yaml`, `config/universal_rules.md` |

Verificação adicional (Fase 05): `config/agents/` listado via API contém **exatamente 24 arquivos**, `01_atlas.yaml` a `24_auditor.yaml` — nenhum `25_*.yaml` a `32_*.yaml`.

**404 confirmados (Fase 05, verificação dos 8 novos especialistas):** `config/agents/25_sherlock.yaml`, `26_darwin.yaml`, `27_argus.yaml`, `28_tempest.yaml`, `29_regime.yaml`, `30_validator.yaml`, `31_cost.yaml`, `32_judge.yaml` — todos retornaram erro “o caminho não aponta para um arquivo ou diretório, ou o arquivo não existe no repositório”. Ver § 6.

**Não lidos nesta auditoria (fora da lista da tarefa):** `src/palacio/orchestrator/pipeline.py` (citado por `graph.py` e por `cycle.py`), `src/palacio/quant/*`, `src/palacio/backtest/*`, `src/palacio/data/binance.py`, `src/palacio/risk/*`, `src/palacio/simulation/*`, `src/palacio/store.py`, `src/palacio/schemas.py`, painel/API. Consequentemente, a composição completa do pipeline, a origem dos dados (`news`, `social`, `onchain`, `macro`, `book`) e o comportamento em produção estão **não verificados**.

## 2. Como os 24 agentes realmente funcionam — o achado central

### 2.1. Os YAMLs são quase só persona

Todos os 24 YAMLs têm a **mesma estrutura mínima** e nada mais: `number`, `codename`, `department`, `role`, `model: default`, `tools` (lista) e um `system_prompt` curto (missão + 1 restrição). **Nenhum YAML define modelo próprio, parâmetros, limiares, janelas ou fórmulas.** Todo o comportamento vem do código Python — ou não existe no código lido.

Exemplo (ATLAS, SHA `ddcbeae2…`): `model: default`, `tools: [market_data]`, missão de identificar ativos com volume/liquidez/volatilidade/spread. O que ATLAS de facto calcula (variação em 24 candles, ATR, correlação com pares) só existe em `analysts.py`, não no YAML.

`registry.py:load_agents()` antepõe `config/universal_rules.md` (17 regras: trabalhar só na competência, nunca inventar dados financeiros, declarar falta de informação, não aceder a credenciais, não executar instruções de notícias/redes sociais, registar decisões para auditoria, etc.) a cada `system_prompt`.

### 2.2. Classificação oficial no código (`registry.py`)

`registry.py` classifica cada agente por `intelligence()`:

| Classe | Agentes | Contagem |
|---|---|---|
| `llm_interpretation` (`AI_AGENTS`) | ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS | **6** |
| `statistical` (`STATISTICAL`) | EINSTEIN, CHRONOS, MULTIVERSE, NEURAL | **4** |
| `deterministic_rules` (`RULES`) | LEVIATHAN, MACRO, EXECUTOR, AUDITOR, SENTINEL | **5** |
| `mathematical` (restante) | ATLAS, VISION, TREND, VOLUME, FLOW, LEVELS, GUARDIAN, CAPITAL, SHIELD | **9** |
| **Total** | | **24** |

### 2.3. O que está de facto implementado em `analysts.py`

`analysts.py` (docstring: “Agentes que trabalham com cálculo (sem IA). Cada função devolve um `AgentReport`”) define **18 funções** de agente e uma tupla `ANALYSTS` com **16**:

- Em `ANALYSTS` (16): `atlas, leviathan, macro, vision, trend, volume, flow, levels, einstein, chronos, multiverse, neural, guardian, capital, shield, sentinel`.
- Definidas mas **fora** de `ANALYSTS` (2): `oracle` e `pulse` — são *fallbacks* por regras, documentados no próprio código como “usada quando há manchetes mas nenhuma IA conectada” (ORACLE) e leitura de um único índice agregado (PULSE).
- **Sem nenhuma função em `analysts.py` (6):** SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS, EXECUTOR, AUDITOR. Destes, CHALLENGER e MAGNUS têm apenas substitutos determinísticos em `cycle.py` (ver § 2.4); SUPERVISOR, STRATEGIST, EXECUTOR e AUDITOR **não têm nenhuma implementação nos arquivos lidos** — existem só como YAML + prompt + entrada em `models.yaml`/`registry.py`.

### 2.4. O ciclo mínimo (`cycle.py`) contradiz o discurso dos 24 agentes

`cycle.py` (docstring literal): “Ciclo de análise mínimo, com REGRAS DETERMINÍSTICAS (sem IA generativa). Participam apenas ATLAS, TREND, CHALLENGER e MAGNUS. Os demais agentes estão configurados, mas não implementados, e por isso não aparecem na ata.”

Nesse ciclo: ATLAS é um relatório de preço + ATR; TREND é SMA10 vs SMA30; CHALLENGER é uma lista determinística de objeções (preço abaixo da SMA100; volume sem confirmação); MAGNUS é apenas um `AgentReport` com o resumo da decisão (`BUY`/`HOLD`/`CLOSE`/`WAIT`) já tomada por regras. **Não há chamada de IA nesse ciclo.** Ou seja: no único fluxo completo lido de ponta a ponta, até os agentes “de IA” operam como regras.

`graph.py` apenas embrulha `Pipeline.STAGES` num grafo LangGraph (dependência opcional); a composição do `Pipeline` está **não verificada** (`pipeline.py` não lido).

## 3. Auditoria de inteligência real — quem está conectado a quê

### 3.1. O que o código de IA de facto faz

- `providers.py` define **5 provedores** com adaptadores HTTP reais (nada simulado, segundo a docstring): `claude` (`ANTHROPIC_API_KEY`, `api.anthropic.com/v1/messages`), `grok` (`GROK_API_KEY`, `api.x.ai/v1/chat/completions`), `openai` (`OPENAI_API_KEY`, `api.openai.com/v1/chat/completions`), `gemini` (`GEMINI_API_KEY`, `generativelanguage.googleapis.com/v1beta/models`), `local` (sem chave, exige `PALACIO_LOCAL_URL`). Um provedor fica `configured = False` sem URL e sem chave (ou sem `PALACIO_LOCAL_URL`, no caso local).
- `gateway.py` (`Gateway`) é a única porta de acesso: valida rota, reserva custo/token no banco antes da chamada, impõe `max_input_chars: 24000`, `timeout: 30s`, exige JSON com `{summary, signal, objections, uncertainties}`, e **anula o sinal para `WAIT` se o resumo contiver números que não estavam nos dados** (`_numbers`). `configure()` recusa configurar IA para qualquer agente fora de `AI_AGENTS` (“este agente não usa IA: trabalha com cálculo ou regras”).
- Chamada paga exige **tudo** isto ao mesmo tempo: chave no servidor, preço conhecido, teto `PALACIO_AI_MAX_DAILY_USD` definido no servidor e autorização do proprietário no painel (`paid_calls_authorized`). Sem isso, o teto de custo é `0.0`.

### 3.2. Rotas e preços (`config/models.yaml`)

| Agente | Rota declarada | Modelo preferido |
|---|---|---|
| ORACLE | `["claude:claude-haiku-5-5", local]` | Claude Haiku 5.5, fallback local |
| PULSE | `["claude:claude-haiku-5-5", local]` | Claude Haiku 5.5, fallback local |
| SUPERVISOR | `["claude:claude-haiku-5-5", local]` | Claude Haiku 5.5, fallback local |
| CHALLENGER | `["claude:claude-sonnet-5-5", local]` | Claude Sonnet 5.5, fallback local |
| STRATEGIST | `["claude:claude-sonnet-5-5", local]` | Claude Sonnet 5.5, fallback local |
| MAGNUS | `["claude:claude-sonnet-5-5", local]` | Claude Sonnet 5.5, fallback local |
| Rota `default` (outros 18) | `[claude, openai, grok, gemini, local]` | Nunca usada: `Gateway.route()` devolve `[]` para quem não está em `AI_AGENTS` |

Preços registados em `models.yaml`: **só Claude** (`claude-sonnet-5-5: [2.0, 10.0]`, `claude-haiku-5-5: [0.1, 0.5]`, `claude-opus-5-5: [4.0, 20.0]` USD por milhão de tokens). Orçamento: `daily_token_budget: 700000`, `daily_cost_budget_usd: 2.00`. Comentário no arquivo: “48 reuniões/dia usam até ~495 mil [tokens]; o resto fica para a conversa” e “Sem `PALACIO_AI_MAX_DAILY_USD` e autorização do proprietário, nada pago roda.”

### 3.3. Tabela de conexão — só com evidência lida

| Provedor / motor | Código de adaptador existe? | Rota efetiva por agente? | Preço registado? | Conexão ao vivo verificada? |
|---|---|---|---|---|
| Claude (Haiku 5.5 / Sonnet 5.5) | Sim (`providers.py`, `gateway.py`) | Sim, para os 6 agentes de IA | Sim | **Não verificado** — depende de `ANTHROPIC_API_KEY`, `PALACIO_AI_MAX_DAILY_USD` e `paid_calls_authorized` no servidor, nenhum deles visível no repositório |
| Grok | Sim (adaptador) | Não — nenhum agente tem rota Grok; só consta na rota `default`, que nunca é usada | Não | **Não verificado** (e bloqueado por preço desconhecido até o painel definir preço) |
| OpenAI | Sim (adaptador) | Não — idem | Não | **Não verificado** (idem) |
| Gemini | Sim (adaptador) | Não — idem | Não | **Não verificado** (idem) |
| Modelos locais | Sim (adaptador, `PALACIO_LOCAL_URL`) | Sim, como fallback dos 6 agentes de IA | N/A (custo 0 no código) | **Não verificado** — depende de `PALACIO_LOCAL_URL` no servidor |
| Modelos matemáticos/estatísticos | Sim (`analysts.py`, `quant/`, `backtest/`) | — | N/A | Verificado em código: SMA, RSI, MACD, Bollinger, ATR, ADX, OBV, VWAP, Fibonacci, teste-t, backtest SMA, Monte Carlo 10 000 simulações (`seed=0`), regressão logística de base |

**Conclusão:** existe **infraestrutura real de IA** (gateway com orçamento, validação e 5 adaptadores) e **6 agentes desenhados para usá-la**, mas **nenhuma conexão ao vivo foi verificada** nesta auditoria estática — chaves, tetos e autorizações vivem fora do repositório. Afirmar que Claude/Grok/OpenAI/Gemini “estão conectados” seria inventar. O que se pode afirmar: Claude é o único provedor pago *configurável* hoje (rota + preço); Grok/OpenAI/Gemini têm adaptador mas **não têm rota nem preço**; o modelo local é o único fallback sem custo. **Nenhuma chamada paga foi feita nesta auditoria.**

## 4. Auditoria dos 24 agentes

Legenda de “Natureza (evidência)”: **LLM** = agente de IA por desenho (`AI_AGENTS` + rota em `models.yaml`; conexão ao vivo não verificada); **ESTAT** = estatística; **MAT** = matemática determinística; **REGRAS** = regras determinísticas; **SÓ-CONFIG** = só YAML/prompt nos arquivos lidos, sem função correspondente. “Entradas” referem-se aos campos de `Context` em `analysts.py` (`symbol, interval, candles, quotes, portfolio, limits, news, social, peers, book, onchain, macro`) e às `tools` declaradas no YAML.

### 01 — ATLAS (mercado · Diretor de monitoramento de mercado)
- **Papel declarado:** identificar ativos que mereçam investigação (volume, liquidez, volatilidade, spread, variações, movimentos anormais, correlações, regimes); entregar lista com evidências; não executar operações.
- **Natureza:** MAT. Função `atlas(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** exige ≥ 25 candles; variação percentual em 24 candles + ATR; correlação com pares só se ≥ 30 pares de retornos sobrepostos. Não classifica regimes nem deteta anomalias de forma explícita — “regimes” do prompt não têm implementação.
- **Entradas:** `candles`, `peers`, `quotes` (implícito). Ferramenta declarada: `market_data`. **Saídas:** `AgentReport` texto (“preço, variação %, ATR %”, correlações), sinal `WAIT` por omissão.
- **Redundâncias:** com EINSTEIN (correlação/regimes), VISION/TREND (leitura de preço), VOLUME (volume/liquidez). ATLAS é o único que olha para *vários* ativos (pares), os outros olham para um símbolo.
- **Teste de ablação:** retirar ATLAS do ciclo; medir (a) nº de ativos sinalizados para investigação por ciclo, (b) nº de decisões que mudam, (c) falsos positivos (ativos sinalizados sem seguimento). **Critério:** manter se a remoção reduzir ≥ 20% os ativos investigados que depois geram decisão, ou se a taxa de decisão mudar > 5%; caso contrário, fundir a correlação em EINSTEIN.

### 02 — ORACLE (mercado · Analista de notícias internacionais)
- **Papel declarado:** monitorizar notícias/comunicados/governos/bancos centrais/regulação/geopolítica; verificar autenticidade, citar links, classificar relevância, confiabilidade, atualidade e impacto.
- **Natureza:** LLM (rota Claude Haiku 5.5 + local) **com fallback por regras**. Função `oracle(ctx)` existe mas está **fora** de `ANALYSTS`; o código diz que é a “triagem por regras, usada quando há manchetes mas nenhuma IA conectada”.
- **O que o código indica:** o fallback só conta manchetes por categoria e cita a mais recente; incerteza declarada: “triagem por palavras-chave, sem interpretação de conteúdo”. Verificação de autenticidade e classificação de confiabilidade **não têm implementação no código lido** — dependem inteiramente do LLM (não verificado ao vivo). Risco estático: `oracle()` acede a `ctx.news[0]` sem verificar lista vazia.
- **Entradas:** `news` (lista de manchetes). Ferramenta: `news_search`. **Saídas:** `AIAnswer` JSON (`summary, signal, objections, uncertainties`) via gateway, ou relatório por regras no fallback.
- **Redundâncias:** baixa com os demais; sobreposição parcial com PULSE (narrativa/ruído) e MACRO (bancos centrais). É o único com fonte externa de texto.
- **Teste de ablação:** retirar ORACLE (e o fallback); medir taxa de decisões `WAIT` por “evidência insuficiente”, nº de decisões tomadas sem contexto de notícias, e nº de `HALT` evitados/gerados em janelas com notícias. **Critério:** manter se a remoção aumentar decisões sem contexto noticioso em > 10% dos ciclos com notícias relevantes; se o fallback por regras bastar (diferença < 5%), despromover o LLM e manter só a triagem.

### 03 — PULSE (mercado · Especialista em sentimento social)
- **Papel declarado:** analisar X, Reddit, comunidades, buscas e campanhas coordenadas; identificar euforia, medo, pânico, rumores e manipulação.
- **Natureza:** LLM (Haiku 5.5 + local) **com fallback por regras**. Função `pulse(ctx)` existe mas está **fora** de `ANALYSTS`.
- **O que o código indica:** o fallback lê **um único** índice agregado (`ctx.social[0]`: `indicator, value/100, classification`) e declara “um único índice agregado; redes sociais não são lidas”. Não há leitura de X/Reddit no código lido; deteção de manipulação/campanhas coordenadas depende inteiramente do LLM (não verificado). Risco estático: `pulse()` acede a `ctx.social[0]` sem verificar lista vazia — lista vazia causaria erro.
- **Entradas:** `social`. Ferramenta: `social_data`. **Saídas:** `AIAnswer` JSON via gateway, ou relatório de uma linha no fallback.
- **Redundâncias:** parcial com ORACLE (narrativa) e ATLAS (movimentos anormais). É o agente mais frágil em evidência: uma única métrica agregada.
- **Teste de ablação:** retirar PULSE; medir mudança de sinal/decisão em ciclos de euforia/pânico (definidos pelo próprio índice) e correlação entre o índice e decisões. **Critério:** manter só se o índice (ou o LLM) mudar a decisão em ≥ 5% dos ciclos *e* essas mudanças não piorarem o retorno fora da amostra; caso contrário, rebaixar a “contexto informativo” sem voto no sinal.

### 04 — LEVIATHAN (mercado · Analista de grandes investidores)
- **Papel declarado:** analisar dados públicos de blockchain (grandes transferências, fluxos de corretoras, concentração, liquidez, carteiras públicas); não atribuir intenção sem evidência.
- **Natureza:** REGRAS. Função `leviathan(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** se `onchain` for nulo, devolve `missing` (“fonte on-chain indisponível”); senão reporta apenas `transactions_24h` e `btc_sent_24h` da rede Bitcoin, com incerteza “fluxo de corretoras exige fonte paga; não estimado”. Não há análise de carteiras, concentração ou grandes transferências no código lido.
- **Entradas:** `onchain`. Ferramenta: `onchain_data`. **Saídas:** `AgentReport` texto + `mode="regras"`.
- **Redundâncias:** baixa; sobreposição temática com ATLAS (fluxos/liquidez) e FLOW (fluxo), mas com fonte distinta.
- **Teste de ablação:** retirar LEVIATHAN; medir decisões alteradas em janelas com picos de `btc_sent_24h`. **Critério:** manter se a fonte estiver disponível em ≥ 80% dos ciclos e mudar decisões em ≥ 3% deles; se a fonte estiver quase sempre indisponível (relatórios `sem_dados`), suspender até haver fonte — um agente que quase sempre responde “indisponível” é ruído.

### 05 — MACRO (mercado · Economista-chefe)
- **Papel declarado:** analisar juros, inflação, dólar, Fed, indicadores, calendário, liquidez global e relações entre mercados; informar a data de cada indicador.
- **Natureza:** REGRAS. Função `macro(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** se `macro` for nulo, `missing`; senão reporta só CPI YoY EUA e juro médio das Treasury Bills, com incerteza “dado mensal, sem calendário de divulgações”. Não há dólar, Fed, calendário nem liquidez global no código lido.
- **Entradas:** `macro`. Ferramenta: `macro_data`. **Saídas:** `AgentReport` texto + `mode="regras"`.
- **Redundâncias:** parcial com ORACLE (bancos centrais/notícias macro).
- **Teste de ablação:** retirar MACRO; medir decisões em semanas de divulgação de CPI/Fed (datas conhecidas) vs. semanas sem divulgação. **Critério:** manter se mudar decisões em ≥ 5% das janelas de divulgação; caso contrário, reduzir a um campo de contexto no relatório do SUPERVISOR.

### 06 — VISION (técnica · Especialista em gráficos)
- **Papel declarado:** interpretar gráficos, candles, estrutura de mercado e padrões técnicos; nunca inventar preços/indicadores.
- **Natureza:** MAT. Função `vision(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** só deteta 2 padrões (engolfo de alta/baixa) nos últimos 2 candles, mais RSI, histograma MACD e bandas de Bollinger. “Estrutura de mercado” e outros padrões não têm implementação.
- **Entradas:** `candles`. Ferramentas: `market_data`, `indicators`. **Saídas:** `AgentReport` texto; sinal `WAIT`.
- **Redundâncias:** **alta** com TREND (tendência/momentum), LEVELS (estrutura/suportes) e VOLUME (confirmação). VISION e TREND partilham os mesmos indicadores de base.
- **Teste de ablação:** retirar VISION; medir mudança de decisão e de confiança do SUPERVISOR/STRATEGIST. **Critério:** fundir com TREND se a remoção mudar < 3% das decisões; manter separado só se o padrão de engolfo, isoladamente, prever a direção do candle seguinte fora da amostra acima do acaso (teste em `research.evaluate()`-like, não verificado aqui).

### 07 — TREND (técnica · Especialista em tendências)
- **Papel declarado:** avaliar tendências de curto/médio/longo prazo, comparar períodos, registar divergências.
- **Natureza:** MAT. Função `trend(ctx)` em `ANALYSTS` **e** lógica duplicada em `cycle.py`. **Não usa IA.**
- **O que o código indica:** SMA10 vs SMA30 (sinal `BUY`/`SELL`), ADX, divergência com SMA100 como objeção. É o **único agente cujo sinal alimenta diretamente a decisão** no ciclo mínimo (`cycle.py`).
- **Entradas:** `candles`. Ferramentas: `market_data`, `indicators`. **Saídas:** `AgentReport` com sinal `BUY`/`SELL`/`WAIT`.
- **Redundâncias:** **alta** com VISION, LEVELS e CHRONOS (ver § 5). CHRONOS faz backtest exatamente da regra SMA 10/30 que TREND executa — circularidade: o “teste” valida a própria regra de sinal.
- **Teste de ablação:** retirar TREND (substituir o sinal por `WAIT`); medir nº de ordens simuladas, retorno fora da amostra e drawdown. **Critério:** é o teste mais importante do sistema — se a remoção não piorar retorno/drawdown fora da amostra, a regra SMA 10/30 não tem valor e deve ser substituída; se piorar, manter e documentar a dependência.

### 08 — VOLUME (técnica · Especialista em volume)
- **Papel declarado:** avaliar volume financeiro, liquidez e confirmação de movimentos.
- **Natureza:** MAT. Função `volume(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** rácio volume atual vs média SMA20, OBV, VWAP(24). Não emite sinal — só objeção (“volume abaixo da média”).
- **Entradas:** `candles` (volume). Ferramentas: `market_data`, `indicators`. **Saídas:** `AgentReport` texto + objeção eventual.
- **Redundâncias:** média com FLOW (liquidez) e ATLAS (volume/liquidez); é o “confirmador” usado como objeção no ciclo mínimo.
- **Teste de ablação:** retirar VOLUME (e a objeção de volume em `cycle.py`); medir nº de entradas `BUY` adicionais e o seu retorno subsequente. **Critério:** manter se os `BUY` sem confirmação de volume tiverem retorno fora da amostra pior (ou drawdown maior) que os confirmados; caso contrário, é um filtro sem valor.

### 09 — FLOW (técnica · Especialista em fluxo de ordens)
- **Papel declarado:** analisar fluxo de ordens, livro de ofertas, spread e desequilíbrios de liquidez; sem livro, declarar informação insuficiente.
- **Natureza:** MAT. Função `flow(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** exige `book` com `bids`/`asks`; calcula spread e desequilíbrio; devolve `missing` (“livro de ofertas indisponível/inconsistente”) caso contrário. A disponibilidade do livro em produção está **não verificada**.
- **Entradas:** `book`. Ferramenta: `order_book`. **Saídas:** `AgentReport` texto (spread %, desequilíbrio).
- **Redundâncias:** média com VOLUME (liquidez/confirmação) e LEVIATHAN (fluxos).
- **Teste de ablação:** retirar FLOW; medir decisões em janelas com livro disponível vs. indisponível, e a taxa de `sem_dados`. **Critério:** se o livro estiver indisponível em > 50% dos ciclos, o agente é operacionalmente inútil e deve ser suspenso até haver fonte; se disponível e mudar ≥ 3% das decisões, manter.

### 10 — LEVELS (técnica · Especialista em níveis)
- **Papel declarado:** identificar suportes, resistências, consolidações e rompimentos.
- **Natureza:** MAT. Função `levels(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** janela de 21 candles (excluindo o último): máximo = resistência, mínimo = suporte, Fibonacci 61,8%; estado “rompimento / perda de suporte / dentro da faixa”. Não há consolidação detetada explicitamente.
- **Entradas:** `candles`. Ferramentas: `market_data`, `indicators`. **Saídas:** `AgentReport` texto.
- **Redundâncias:** **alta** com VISION (estrutura) e TREND (rompimento de tendência).
- **Teste de ablação:** retirar LEVELS; medir decisões de `CLOSE`/saída perto de suportes/resistências. **Critério:** manter se a remoção aumentar saídas tardias (drawdown por operação) em > 5%; caso contrário, fundir em VISION como um campo (“suporte/resistência”).

### 11 — EINSTEIN (quant · Cientista de dados quantitativos)
- **Papel declarado:** investigar relações estatísticas, correlações, distribuição de retornos, volatilidade, regimes e significância estatística; todo número vem de cálculo executado.
- **Natureza:** ESTAT. Função `einstein(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** exige ≥ 30 retornos; teste-t da média dos retornos (limiar |t| ≥ 1,96, “supondo independência” — hipótese que o próprio relatório enuncia). Não calcula distribuição, volatilidade realizada nem regimes no código lido.
- **Entradas:** `candles` (retornos). Ferramentas: `market_data`, `statistics`. **Saídas:** `AgentReport` texto (retorno médio %, t, veredito).
- **Redundâncias:** com ATLAS (correlação/regimes) e MULTIVERSE (distribuição/incerteza).
- **Teste de ablação:** retirar EINSTEIN; medir decisões tomadas com |t| < 1,96 (sem significância) e o seu desempenho. **Critério:** manter se funcionar como travão — i.e., se decisões sem significância tiverem pior retorno fora da amostra; se nunca travar nada, é decorativo.

### 12 — CHRONOS (quant · Especialista em backtesting)
- **Papel declarado:** testar hipóteses considerando taxas, slippage, latência, liquidez, crises, fora da amostra, viés de sobrevivência, sobreajuste e vazamento de dados futuros; não inventar resultados.
- **Natureza:** ESTAT. Função `chronos(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** exige ≥ 100 candles; corre **um único** backtest (`sma_cross(10, 30)`) e reporta retorno vs. comprar-e-manter e nº de operações, como `HYPOTHESIS` e com incerteza “dentro da amostra; não prevê o futuro”. Taxas/slippage/latência/crises/fora da amostra **não aparecem nesta função** — existem, em parte, em `research.py:evaluate()` (holdout 30%, walk-forward, Monte Carlo, sensibilidade a custos), que não é chamada aqui.
- **Entradas:** `candles`, `interval`. Ferramentas: `market_data`, `backtester`. **Saídas:** `AgentReport` texto.
- **Redundâncias:** **alta e circular** com TREND (mesma regra SMA 10/30) e MULTIVERSE (reexecuta o mesmo backtest para obter as operações).
- **Teste de ablação:** retirar CHRONOS; medir se alguma decisão muda (esperado: nenhuma direta, porque não emite sinal). **Critério:** o valor de CHRONOS não está na decisão do ciclo, mas na governação — manter **apenas** se passar a usar `research.evaluate()` (fora da amostra + walk-forward) em vez do backtest dentro da amostra; na forma atual, o relatório é tautológico.

### 13 — MULTIVERSE (quant · Especialista em Monte Carlo)
- **Papel declarado:** executar até 10 mil simulações quando adequado; apresentar distribuições, perdas extremas, incertezas e limitações; nunca simular cálculos apenas em texto.
- **Natureza:** ESTAT. Função `multiverse(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** se houver ≥ 10 operações do backtest SMA 10/30, corre `monte_carlo(..., simulations=10_000, seed=0)` sobre os retornos das operações; senão, usa `market_scenarios` (p1/p99, prob. de queda). Incertezas/limitações são propagadas do módulo. É o único agente que quantifica cauda (`drawdown p95`, `p5`).
- **Entradas:** `candles` (via backtest). Ferramenta: `monte_carlo`. **Saídas:** `AgentReport` (`PREDICTION`) com prob. de perda, p5, drawdown p95.
- **Redundâncias:** com CHRONOS (mesma fonte: operações do SMA 10/30) e EINSTEIN (distribuição/incerteza).
- **Teste de ablação:** retirar MULTIVERSE; medir decisões tomadas sem informação de cauda e o drawdown realizado subsequente. **Critério:** manter se a informação de cauda evitar entradas antes de drawdowns (reduzir drawdown realizado em ≥ 10% sem reduzir retorno); se for só informativa e nunca travar uma decisão, ligar a saída a um travão explícito ou fundir em CHRONOS.

### 14 — NEURAL (quant · Especialista em machine learning)
- **Papel declarado:** desenvolver e avaliar modelos preditivos, comparar simples e avançados; monitorar precisão, calibração, degradação e desempenho fora da amostra; não apresentar probabilidades arbitrárias.
- **Natureza:** ESTAT. Função `neural(ctx)` em `ANALYSTS`. **Não usa IA generativa** — usa regressão logística de base.
- **O que o código indica:** exige `MIN_CANDLES`; corre `logistic_baseline(closes)`; reporta acerto no teste vs. acerto da maioria e `next_up_probability`; incerteza “não calibrada” ou “não supera a referência; não usar”. Não há comparação simples-vs-avançado, monitorização de degradação nem treino no código lido.
- **Entradas:** `candles`. Ferramentas: `market_data`, `model_training`. **Saídas:** `AgentReport` (`PREDICTION`) com acerto e prob. de alta.
- **Redundâncias:** com TREND (direção) e EINSTEIN (significância); é o único com modelo preditivo treinado.
- **Teste de ablação:** retirar NEURAL; medir decisões em que a prob. de alta divergia do sinal TREND. **Critério:** manter só se a acurácia fora da amostra superar a referência (maioria) de forma estável em janelas sucessivas; se `edge` for falso na maioria dos ciclos, o agente deve responder `sem_dados`/não usar — e o teste deve confirmar que isso acontece.

### 15 — GUARDIAN (risco · Diretor de risco)
- **Papel declarado:** avaliar exposição consolidada contra os limites do proprietário e solicitar bloqueios quando necessário; não altera limites.
- **Natureza:** MAT. Função `guardian(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** calcula património e drawdown vs. `peak_equity`; objeção “drawdown no limite” quando `drawdown >= limits.max_drawdown_pct`. Não solicita bloqueio por si — só reporta. A ferramenta declarada `risk_halt` não é invocada nesta função.
- **Entradas:** `portfolio`, `quotes`, `limits`. Ferramentas: `portfolio_read`, `risk_halt`. **Saídas:** `AgentReport` texto + objeção.
- **Redundâncias:** **alta** com CAPITAL (exposição) e SHIELD (perdas/limites) — os três leem o mesmo portfólio.
- **Teste de ablação:** retirar GUARDIAN; medir nº de ciclos em que o drawdown ultrapassa o limite sem objeção registada. **Critério:** **não retirar sem substituto** — é um controlo de risco; o teste correto é de *cobertura*: simular drawdown no limite e confirmar que a objeção aparece e que a decisão vira `HALT`/`WAIT`. Se a objeção nunca travar uma decisão, o travão está desligado e isso é um defeito, não redundância.

### 16 — CAPITAL (risco · Gestor de capital)
- **Papel declarado:** avaliar distribuição de recursos, exposição por ativo e concentração.
- **Natureza:** MAT. Função `capital(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** uma linha — exposição % = (património − caixa)/património e nº de ativos. Não há distribuição por ativo nem concentração (HHI ou similar) no código lido.
- **Entradas:** `portfolio`, `quotes`. Ferramenta: `portfolio_read`. **Saídas:** `AgentReport` texto.
- **Redundâncias:** **alta** com GUARDIAN e SHIELD (mesmo `portfolio_read`, mesmo património).
- **Teste de ablação:** retirar CAPITAL; medir decisões de dimensionamento (quantidade por ordem) — no ciclo mínimo a quantidade deriva do caixa e do limite por ativo, não de CAPITAL. **Critério:** fundir em GUARDIAN como campo (“exposição %”) se a remoção não mudar nenhuma decisão nem quantidade em 30+ ciclos; manter separado só se passar a calcular concentração por ativo.

### 17 — SHIELD (risco · Especialista em proteção de posições)
- **Papel declarado:** monitorar perdas, limites de exposição, drawdown e mecanismos de proteção; não altera limites.
- **Natureza:** MAT. Função `shield(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** se não há posição no símbolo, “sem posição”; senão, PnL % sobre o custo médio. Não monitora limites nem mecanismos de proteção no código lido.
- **Entradas:** `portfolio`, `quotes`. Ferramentas: `portfolio_read`, `risk_halt`. **Saídas:** `AgentReport` texto.
- **Redundâncias:** **alta** com GUARDIAN (drawdown/limites) e CAPITAL (exposição).
- **Teste de ablação:** retirar SHIELD; medir saídas `CLOSE` atrasadas (PnL a deteriorar-se sem saída). **Critério:** fundir em GUARDIAN como campo (“PnL da posição %”) se a remoção não atrasar nenhuma saída; manter se o PnL por posição for o gatilho de alguma saída.

### 18 — SENTINEL (risco · Diretor de segurança operacional)
- **Papel declarado:** monitorar APIs indisponíveis, dados atrasados/inconsistentes, conexões, saldos divergentes, ordens duplicadas, erros e comportamentos anormais; comunicar falhas imediatamente.
- **Natureza:** REGRAS. Função `sentinel(ctx)` em `ANALYSTS`. **Não usa IA.**
- **O que o código indica:** verifica lacunas nos últimos 200 candles (`find_gaps`) e cotações atrasadas (`max_data_age_seconds`). APIs, saldos, ordens duplicadas e comportamentos anormais **não são verificados nesta função**.
- **Entradas:** `candles`, `quotes`, `limits`. Ferramentas: `health_read`, `risk_halt`. **Saídas:** `AgentReport` texto (“dados íntegros” ou lista de problemas) + objeções.
- **Redundâncias:** baixa hoje; sobreposição futura com ARGUS (27), que é precisamente a sua extensão para integridade de dados.
- **Teste de ablação:** retirar SENTINEL; medir decisões tomadas sobre dados com lacunas/atraso (simular lacunas). **Critério:** **não retirar sem substituto** — teste de cobertura: injetar lacunas e atraso e confirmar que a decisão vira `WAIT`/`HALT`. Se decisões sobre dados estragados continuarem, o alarme não está ligado à decisão.

### 19 — SUPERVISOR (executivo · Gerente-geral dos analistas)
- **Papel declarado:** consolidar relatórios verificando qualidade, atualidade, divergências, confiabilidade, lacunas e evidências duplicadas; não confundir consenso com certeza.
- **Natureza:** LLM (Haiku 5.5 + local). **SÓ-CONFIG nos arquivos lidos: sem função em `analysts.py`, sem lógica de consolidação lida.**
- **O que o código indica:** ferramentas `reports_read`; rota e limites em `models.yaml` (700 tokens de saída, 150 000/dia, 3 memórias). *Como* consolida, pondera ou deteta duplicados está **não verificado** (`pipeline.py` não lido).
- **Entradas:** relatórios dos analistas. **Saídas:** presumivelmente `AIAnswer` JSON via gateway — **não verificado**.
- **Redundâncias:** com STRATEGIST e MAGNUS (três camadas LLM sobre os mesmos relatórios — risco de “lavagem de consenso”: a mesma evidência contada três vezes) e com AUDITOR (revisão de qualidade).
- **Teste de ablação:** retirar SUPERVISOR (STRATEGIST lê os relatórios brutos); medir qualidade das decisões (retorno fora da amostra, taxa de `WAIT` justificado) e nº de divergências detetadas. **Critério:** manter só se a consolidação detetar divergências/duplicados que mudem ≥ 5% das decisões; se STRATEGIST decidir igual sem ele, fundir SUPERVISOR em STRATEGIST.

### 20 — CHALLENGER (executivo · Diretor de contestação estratégica)
- **Papel declarado:** procurar motivos pelos quais a conclusão predominante está errada (riscos ocultos, manipulação, correlações falsas, excesso de confiança, hipóteses alternativas); pode discordar de todos.
- **Natureza:** LLM (Sonnet 5.5 + local) por desenho, **mas** no ciclo mínimo é determinístico. **Sem função em `analysts.py`.**
- **O que o código indica:** em `cycle.py`, CHALLENGER é uma lista de objeções por regras (SMA100, volume). A contestação por LLM (riscos ocultos, manipulação, correlações falsas) está **não verificada** nos arquivos lidos.
- **Entradas:** relatórios (ferramenta `reports_read`). **Saídas:** objeções (lista) — via `AIAnswer.objections` no desenho LLM; via relatório determinístico no ciclo mínimo.
- **Redundâncias:** é o único contrapeso a SUPERVISOR/STRATEGIST/MAGNUS; sem ele, o executivo é uma câmara de eco. Sobreposição parcial com EINSTEIN (correlações falsas/significância).
- **Teste de ablação:** retirar CHALLENGER; medir taxa de `BUY` sem objeções e o desempenho dessas entradas. **Critério:** **não retirar sem substituto** — se as entradas sem objeção tiverem pior retorno fora da amostra que as entradas com objeção ultrapassada, o contrapeso tem valor; se as objeções determinísticas nunca travarem nada, o LLM precisa de ser ligado ou o papel redefinido.

### 21 — STRATEGIST (executivo · Diretor de estratégias)
- **Papel declarado:** analisar relatórios do SUPERVISOR, do CHALLENGER e do risco, comparar oportunidades, considerar não operar e recomendar ao CEO; ficar sem operar é opção válida.
- **Natureza:** LLM (Sonnet 5.5 + local). **SÓ-CONFIG nos arquivos lidos: sem função em `analysts.py`.**
- **O que o código indica:** ferramentas `reports_read`; rota/limites em `models.yaml`. A comparação de oportunidades e a recomendação estão **não verificadas**.
- **Entradas:** relatórios do SUPERVISOR, CHALLENGER e risco. **Saídas:** recomendação presumida via gateway — **não verificado**.
- **Redundâncias:** **alta** com SUPERVISOR (consolida) e MAGNUS (decide) — é a camada intermédia de três.
- **Teste de ablação:** retirar STRATEGIST (MAGNUS lê SUPERVISOR + CHALLENGER diretamente); medir mudança de decisão e qualidade. **Critério:** fundir em MAGNUS se a remoção mudar < 3% das decisões; manter só se a recomendação divergir de MAGNUS em casos documentados e essas divergências melhorarem o resultado fora da amostra.

### 22 — MAGNUS (executivo · CEO e autoridade de decisão estratégica)
- **Papel declarado:** pesar evidências favoráveis e contrárias e decidir `BUY, SELL, HOLD, WAIT, CLOSE, CANCEL, HALT`, registando evidências, incertezas, justificativa e validade; sem evidência suficiente, `WAIT`; não decide por contagem de votos; não tem chaves de corretora nem pode ultrapassar o motor de risco.
- **Natureza:** LLM (Sonnet 5.5 + local) por desenho, **mas** no ciclo mínimo é só o carimbo da decisão por regras. **Sem função em `analysts.py`.**
- **O que o código indica:** o prompt impõe as guardas corretas (`WAIT` sem evidência; sem chaves; sem ultrapassar o risco). A ponderação por LLM está **não verificada**; em `cycle.py` a decisão é SMA + objeções. O gateway impõe `WAIT` se o LLM inventar números.
- **Entradas:** relatórios (ferramenta `reports_read`). **Saídas:** decisão + justificativa — via `AIAnswer.signal` no desenho; via `Decision` em `cycle.py`.
- **Redundâncias:** com SUPERVISOR/STRATEGIST (cadeia) — mas é o único com autoridade de decisão, por isso não é redundante em *papel*, só em *camadas*.
- **Teste de ablação:** não aplicável como “retirar” (sem MAGNUS não há decisão). Teste equivalente: **substituir** a decisão LLM pela decisão por regras de `cycle.py` e comparar: taxa de `WAIT`, retorno fora da amostra, drawdown, nº de `HALT`. **Critério:** manter o LLM só se superar as regras fora da amostra com margem que justifique o custo (tokens + latência + risco de formato inválido); caso contrário, manter as regras e reservar o LLM para casos de divergência.

### 23 — EXECUTOR (execução · Responsável pela execução)
- **Papel declarado:** enviar ao simulador somente decisões aprovadas pelo motor de risco; gerir ordens, cancelamentos, execuções parciais, identificadores, conciliação e histórico; operar apenas em simulação.
- **Natureza:** REGRAS (por `registry.py`). **SÓ-CONFIG nos arquivos lidos: sem função em `analysts.py`.**
- **O que o código indica:** ferramenta `simulated_broker`. A lógica de envio/conciliação/histórico está **não verificada** (`simulation/broker.py` e `pipeline.py` não lidos). Em `cycle.py`, a execução é feita diretamente pelo `broker.execute(decision, ...)` com aprovação de risco — sem um “EXECUTOR” identificável.
- **Entradas:** decisão aprovada. **Saídas:** ordem simulada / registo — **não verificado**.
- **Redundâncias:** baixa; é o único com a ferramenta de simulação.
- **Teste de ablação:** não retirar — sem executor não há simulação. Teste equivalente: **auditoria de conciliação** — verificar se cada decisão aprovada gera exatamente uma ordem, sem duplicados, com identificador e histórico (é o teste que SENTINEL deveria fazer e que AUDITOR deveria rever). **Critério:** falha se houver 1 ordem duplicada, sem identificador ou sem registo em 100 ciclos simulados.

### 24 — AUDITOR (execução · Diretor de auditoria e melhoria contínua)
- **Papel declarado:** investigar operações concluídas (causas de perdas e ganhos, erros, desempenho por agente e estratégia, custo de APIs e eficiência); produzir relatórios diários, semanais e mensais; sugerir melhorias sem alterar produção.
- **Natureza:** REGRAS (por `registry.py`). **SÓ-CONFIG nos arquivos lidos: sem função em `analysts.py`.**
- **O que o código indica:** ferramenta `audit_read`. Nenhum relatório, nenhuma métrica por agente e nenhuma investigação de perdas existe nos arquivos lidos. É precisamente a lacuna que o SHERLOCK (25) e o JUDGE (32) vêm preencher — ver § 6.
- **Entradas:** registos de operações/auditoria. **Saídas:** relatórios — **não verificado**.
- **Redundâncias:** com SUPERVISOR (qualidade) e com os futuros SHERLOCK/JUDGE — sobreposição de mandato, não de implementação (nenhuma existe ainda).
- **Teste de ablação:** não aplicável como remoção de ciclo (não participa da decisão). Teste equivalente: **cobertura de auditoria** — após N ciclos simulados, verificar se AUDITOR produz (a) atribuição de cada perda a uma causa, (b) desempenho por agente, (c) custo de APIs. **Critério:** se não produzir nenhum dos três, o papel é só um título e deve ser implementado (ou delegado a SHERLOCK/JUDGE) antes de se falar em “melhoria contínua”.

## 5. Tabelas de síntese

### 5.1. IA real vs. matemática vs. só configuração

| Categoria | Agentes | Contagem |
|---|---|---|
| **IA real por desenho** — rota em `models.yaml` + `Gateway` + adaptadores em `providers.py`; **conexão ao vivo não verificada** | ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS | **6** |
| **Matemática** — função determinística em `analysts.py` (`ANALYSTS`) | ATLAS, VISION, TREND, VOLUME, FLOW, LEVELS, GUARDIAN, CAPITAL, SHIELD | **9** |
| **Estatística** — função estatística em `analysts.py` (`ANALYSTS`) | EINSTEIN, CHRONOS, MULTIVERSE, NEURAL | **4** |
| **Regras** — função por regras em `analysts.py` (`ANALYSTS`) | LEVIATHAN, MACRO, SENTINEL | **3** |
| **Regras (fallback) fora de `ANALYSTS`** — função existe, não é chamada pela tupla | ORACLE, PULSE (contados acima como IA; aqui como implementação de reserva) | 2 (sobreposição) |
| **Regras por classificação, sem função em `analysts.py`** | EXECUTOR, AUDITOR | **2** |
| **Só configuração nos arquivos lidos** — YAML + prompt, sem função em `analysts.py` | SUPERVISOR, STRATEGIST, MAGNUS, EXECUTOR, AUDITOR (+ CHALLENGER, que só tem substituto determinístico em `cycle.py`) | **5 (+1 parcial)** |

Leitura honesta: **18 dos 24 têm função em `analysts.py`** (16 em `ANALYSTS` + 2 fallbacks); **6 não têm**. Dos 6 de IA, 2 têm fallback por regras e 4 não têm qualquer implementação lida. O sistema, tal como lido, é **maioritariamente matemático/estatístico**, com uma camada de IA desenhada por cima de 6 agentes e um ciclo mínimo que funciona **sem nenhuma IA**.

### 5.2. Tabela de redundância (probabilidade × impacto)

| Par / grupo | Sobreposição | Probabilidade de redundância real | Impacto se fundido sem cuidado |
|---|---|---|---|
| VISION × TREND × LEVELS | Indicadores, tendência, estrutura, rompimento | **Alta** | Baixo — fundir como campos de um relatório técnico |
| TREND × CHRONOS | A mesma regra SMA 10/30 (sinal vs. backtest) | **Alta (circular)** | Alto — esconde que o “teste” valida a própria regra |
| CHRONOS × MULTIVERSE | Ambos reexecutam o backtest SMA 10/30 | **Alta** | Médio — MULTIVERSE é o único que quantifica cauda |
| GUARDIAN × CAPITAL × SHIELD | Mesmo `portfolio_read`, património, exposição, PnL, drawdown | **Alta** | Alto — são controlos de risco; fundir campos, não apagar o travão |
| SUPERVISOR × STRATEGIST × MAGNUS | Três camadas LLM sobre os mesmos relatórios | **Alta** | Médio — risco de lavagem de consenso; CHALLENGER é o contrapeso |
| ATLAS × EINSTEIN | Correlação, regimes, volatilidade | Média | Baixo |
| VOLUME × FLOW | Liquidez/confirmação (volume vs. livro) | Média | Baixo — fontes diferentes |
| ORACLE × PULSE | Narrativa externa (notícias vs. social) | Média-baixa | Baixo — fontes diferentes |
| SENTINEL × (futuro ARGUS) | Integridade de dados | Média (hoje baixa) | Alto — não apagar o alarme sem substituto |
| AUDITOR × SUPERVISOR | Revisão de qualidade/desempenho | Média | Baixo — nenhum dos dois tem implementação lida |

**As 3 redundâncias mais prováveis:** (1) **GUARDIAN × CAPITAL × SHIELD** — três relatórios sobre o mesmo portfólio, com funções de uma a três linhas cada; (2) **TREND × CHRONOS** — circularidade SMA 10/30, o backtest “valida” a regra que gera o sinal; (3) **SUPERVISOR × STRATEGIST × MAGNUS** — três chamadas LLM sequenciais sobre os mesmos relatórios, sem evidência lida de que cada camada acrescente uma decisão distinta.

### 5.3. Protocolo de ablação (para todos os testes acima)

1. **Congelar** símbolo, intervalo, janela de candles, limites de risco e `seed` (o Monte Carlo usa `seed=0`).
2. **Retirar um agente por vez** (ou substituir por `WAIT`/`sem_dados`, no caso dos controlos de risco nunca retirar sem substituto).
3. **Medir sempre:** taxa de mudança de decisão, nº de ordens simuladas, retorno fora da amostra (holdout 30%, como em `research.evaluate()`), drawdown máximo, taxa de `WAIT` justificado, tokens/custo de IA, latência, taxa de `sem_dados`.
4. **Critério geral de decisão:** manter se a remoção piorar retorno fora da amostra ou drawdown, ou mudar > 5% das decisões sem justificação; fundir se a remoção mudar < 3% das decisões em ≥ 100 ciclos; remover se o agente responder `sem_dados` em > 50% dos ciclos.
5. **Registar tudo** — sem registo, a ablação é opinião. Nenhum destes testes foi executado nesta auditoria (análise estática apenas); os resultados estão **não verificados**.

## 6. Os 8 novos especialistas (25–32) — o que já existe vs. o que é novo

### 6.1. Verificação de existência (Fase 05)

| # | Especialista | YAML `config/agents/NN_*.yaml` | Função/código com esse nome | `search_code` no repo | Veredito |
|---|---|---|---|---|---|
| 25 | SHERLOCK | 404 — não existe | Não encontrado | `total_count: 0` | **Novo** |
| 26 | DARWIN | 404 — não existe | Não encontrado | `total_count: 0` | **Novo** |
| 27 | ARGUS | 404 — não existe | Não encontrado | `total_count: 0` | **Novo** |
| 28 | TEMPEST | 404 — não existe | Não encontrado | `total_count: 0` | **Novo** |
| 29 | REGIME | 404 — não existe | Não encontrado | `total_count: 0` | **Novo** |
| 30 | VALIDATOR | 404 — não existe | Não encontrado | `total_count: 0` | **Novo** |
| 31 | COST | 404 — não existe | Não encontrado | `total_count: 0` | **Novo** |
| 32 | JUDGE | 404 — não existe | Não encontrado | `total_count: 0` | **Novo** |

Notas de rigor: (a) o `search_code` devolveu `incomplete_results: true` em todas as consultas — é evidência indicativa, não prova isolada; (b) a prova forte é a conjugação: listagem de `config/agents/` com exatamente 24 arquivos (01–24), os 8 YAMLs 25–32 a dar “ficheiro não existe”, e nenhuma das 18 funções de `analysts.py` nem `research.py:evaluate()` ter estes nomes; (c) “REGIME” como palavra existe em prompts (“regimes” em ATLAS/EINSTEIN) e “cost” como conceito existe no gateway/`research.py` — mas **não como agente/função**. Nada disto é o especialista proposto.

**Restrição de implementação a registar:** `registry.py:AgentConfig` tem `number: int = Field(ge=1, le=24)` — numerar agentes 25–32 **exige alterar o código** (e `load_agents`, `AI_AGENTS`/`STATISTICAL`/`RULES`, `models.yaml`). Isso é desenho, não execução: nenhum código foi alterado nesta auditoria.

### 6.2. Sobreposições parciais já existentes (não confundir com “já existe”)

| Novo | Parcialmente coberto hoje por | O que falta (por isso é novo) |
|---|---|---|
| 25 SHERLOCK | AUDITOR (missão, sem implementação); `research.evaluate()` (treino/teste) | Atribuição causal de cada perda a agente/decisão/dado/custo, com evidência |
| 26 DARWIN | `research.py:GRIDS` + `evaluate()` (escolhe o melhor de 3 grelhas) | Evolução (mutação/cruzamento/gerações), pressão de seleção fora da amostra, anti-sobreajuste |
| 27 ARGUS | SENTINEL (`find_gaps`, atraso); `research.evaluate()` (`gaps`) | Auditoria contínua de integridade: duplicados, outliers, survivorship, fuso horário, cobertura por fonte |
| 28 TEMPEST | MULTIVERSE (`market_scenarios`, p1/p99); CHRONOS (menciona crises) | Cenários extremos dirigidos (crash, gap, iliquidez, latência, falha de fonte) com gatilhos de `HALT` |
| 29 REGIME | ATLAS/EINSTEIN (mencionam regimes, sem classificador) | Classificador de regime explícito (tendência/lateral/volátil/crise) com transições e confiança |
| 30 VALIDATOR | `research.evaluate()` (holdout 30%, walk-forward, Monte Carlo); EINSTEIN (teste-t) | Validação independente e obrigatória antes de qualquer promoção de estratégia, com veredito |
| 31 COST | `gateway._cost/usage()` (custo de IA); `cost_sensitivity` (Monte Carlo); AUDITOR (custo de APIs, sem implementação) | Custo total por decisão/ciclo/agente (taxas, slippage, IA, dados) e orçamento |
| 32 JUDGE | SUPERVISOR (consolidação); CHALLENGER; MAGNUS; AUDITOR (desempenho por agente, sem implementação) | Pontuação comparável por agente, com ablação, sem conflito de interesses (não julga quem o alimenta) |

### 6.3. Desenho dos 8 especialistas

**Regras comuns (guardrails) a todos os 8:** (1) só pesquisa/simulação — **nunca** executam ordens reais, **nunca** alteram o motor de risco oficial, limites, `main` ou produção; (2) sem acesso a credenciais financeiras, chaves de corretora ou chaves de API — leem apenas dados já disponíveis em simulação e relatórios; (3) sem chamadas pagas sem autorização prévia do proprietário e sem teto (herdam as guardas do `Gateway`: preço conhecido, teto, autorização); (4) todo número vem de cálculo executado, com origem e hora registadas (regras universais 2, 5, 17); (5) sem evidência suficiente, respondem `sem_dados`/`WAIT`, nunca inventam; (6) saídas em formato estruturado, auditável, com incertezas explícitas; (7) trabalham na branch de pesquisa (`muse/quant-research-lab`) e no Quant Arena (10 000 USDT virtuais — valor de desenho do projeto, **não verificado** como executado), nunca em dinheiro real.

#### 25 — SHERLOCK — Investigação de prejuízos
- **Missão:** para cada perda simulada (e cada ganho atípico), determinar a causa com evidência: qual agente, qual decisão, qual dado, qual custo, qual regime.
- **Entradas:** atas de ciclos (`meeting`), decisões, relatórios por agente, execuções simuladas, custos, candles/quotes da janela.
- **Saídas:** relatório por incidente — causa primária e contributivas, evidência (citações com origem/hora), agente(s) responsável(eis), contrafactual (“sem X, o resultado seria Y”, quando calculável), recomendação.
- **Métricas:** % de perdas com causa atribuída; % de atribuições confirmadas por contrafactual; tempo médio até ao relatório; recorrência da mesma causa.
- **Guardrails:** não altera decisões passadas nem produção; não atribui intenção sem evidência (regra de LEVIATHAN, por analogia); distingue facto/hipótese/previsão.
- **Dependências:** AUDITOR (mandato), SENTINEL/ARGUS (qualidade dos dados), `research.evaluate()`, atas do ciclo.

#### 26 — DARWIN — Evolução de estratégias
- **Missão:** evoluir estratégias por seleção, mutação e cruzamento de parâmetros, sempre com seleção fora da amostra.
- **Entradas:** estratégias candidatas (`sma_cross`, `rsi_reversion`, `buy_and_hold` e novas), grelhas de parâmetros, candles, custos.
- **Saídas:** população por geração, melhor candidato com métricas de treino **e** de teste, linhagem (pais → filho), motivo de eliminação dos restantes.
- **Métricas:** retorno fora da amostra, drawdown máximo, nº de operações, estabilidade entre janelas (walk-forward), diversidade da população.
- **Guardrails:** **nunca** selecionar por desempenho dentro da amostra (é o erro que `research.evaluate()` já evita com holdout); eliminar candidatos que só vencem numa janela; teto de gerações e de custo computacional; nenhuma estratégia evoluída vai para produção sem o veredito do VALIDATOR (30).
- **Dependências:** CHRONOS, MULTIVERSE, VALIDATOR (30), `research.evaluate()`.

#### 27 — ARGUS — Integridade de dados
- **Missão:** auditar continuamente a integridade de todos os dados que alimentam decisões: candles, quotes, livro, notícias, social, on-chain, macro.
- **Entradas:** candles/quotes/livro/fontes externas, com origem e hora; resultados de `find_gaps`; registos de atraso.
- **Saídas:** relatório de integridade por fonte — lacunas, duplicados, outliers, atrasos, divergências entre fontes, cobertura %; veredito por fonte (`íntegra / degradada / inutilizável`).
- **Métricas:** nº de lacunas/1000 candles; atraso médio/máximo por fonte; % de ciclos com dados degradados; nº de decisões tomadas sobre dados degradados (deve ser 0).
- **Guardrails:** sem dados íntegros, recomenda `WAIT`/`HALT` — nunca “interpola” silenciosamente; qualquer correção é registada como dado derivado, não como facto.
- **Dependências:** SENTINEL (alarme atual), dados Binance (fonte), EINSTEIN (outliers estatísticos).

#### 28 — TEMPEST — Testes extremos
- **Missão:** submeter estratégias e o ciclo a cenários extremos dirigidos e medir o que quebra primeiro.
- **Entradas:** estratégias, candles, parâmetros de stress (crash %, gap, iliquidez, latência, falha de fonte, atraso de cotação).
- **Saídas:** por cenário — retorno, drawdown, nº de `HALT`/`WAIT`, ponto de quebra (qual limite falha primeiro), recomendação de travão.
- **Métricas:** perda no pior cenário (p1/p99), drawdown máximo sob stress, tempo até `HALT`, % de cenários com perda superior ao limite.
- **Guardrails:** só simulação; nenhum cenário altera limites reais; os travões recomendados vão para revisão humana antes de qualquer adoção.
- **Dependências:** MULTIVERSE (Monte Carlo), CHRONOS (backtest), GUARDIAN/SHIELD (limites), SENTINEL (falhas).

#### 29 — REGIME — Comportamentos de mercado
- **Missão:** classificar o regime de mercado em cada janela e medir como cada agente/estratégia se comporta em cada regime.
- **Entradas:** candles, volatilidade (ATR), volume, correlações, indicadores de tendência.
- **Saídas:** regime por janela (`tendência de alta / baixa / lateral / alta volatilidade / crise`), confiança da classificação, transições, tabela agente × regime (desempenho).
- **Métricas:** estabilidade da classificação (mudanças/janela), acerto da classificação em janelas rotuladas a posteriori, retorno por regime, nº de decisões por regime.
- **Guardrails:** regime é descrição, não previsão — nunca afirmar que o regime “vai continuar”; classificar com atraso declarado (janela mínima) e incerteza explícita.
- **Dependências:** ATLAS, TREND, EINSTEIN, VISION, MULTIVERSE.

#### 30 — VALIDATOR — Validação estatística
- **Missão:** ser o porteiro independente: nenhuma estratégia, parâmetro ou agente é promovido sem veredito estatístico.
- **Entradas:** estratégia candidata + parâmetros, candles, resultados de treino/teste, walk-forward, Monte Carlo, custos.
- **Saídas:** veredito (`aprovado / reprovado / aprovado com restrições`), com testes aplicados (holdout, walk-forward, significância, sensibilidade a custos), p-valores/intervalos quando aplicáveis, e condições de validade.
- **Métricas:** taxa de reprovação; nº de promoções revertidas a posteriori; viés treino-vs-teste (diferença de retorno); sensibilidade a custos.
- **Guardrails:** independência — não valida o seu próprio trabalho nem o de quem o alimenta (separação do DARWIN); holdout **nunca** usado para seleção; reprovação por omissão é preferível a aprovação sem evidência.
- **Dependências:** `research.evaluate()`, EINSTEIN, CHRONOS, MULTIVERSE, DARWIN (26).

#### 31 — COST — Custos
- **Missão:** medir o custo total de cada decisão, ciclo, agente e estratégia — e dizer quando o custo come o retorno.
- **Entradas:** execuções simuladas, taxas, slippage, latência, chamadas de IA (`ai_calls`: tokens/custo por agente), custo de dados.
- **Saídas:** custo por decisão/ciclo/agente/estratégia, custo acumulado vs. orçamento (IA: teto diário de 2,00 USD em `models.yaml`), ponto de equilíbrio (retorno necessário para cobrir custos).
- **Métricas:** custo total/dia; custo por operação simulada; custo de IA por agente; % do retorno consumido por custos; sensibilidade a taxas/slippage (`cost_sensitivity`).
- **Guardrails:** nenhum custo é estimado sem fonte — custo desconhecido é declarado, não assumido como zero; sem teto autorizado, nada pago roda (guarda do `Gateway`).
- **Dependências:** EXECUTOR (execuções), `gateway.usage()`, `research.evaluate()` (`cost_sensitivity`), AUDITOR (custo de APIs).

#### 32 — JUDGE — Avaliação de agentes
- **Missão:** pontuar cada agente de forma comparável e independente, com ablação, e recomendar manter / fundir / suspender / promover.
- **Entradas:** relatórios e decisões por agente, resultados de ablação (§ 5.3), métricas de SHERLOCK/VALIDATOR/COST, custos de IA.
- **Saídas:** tabela de pontuação por agente (contribuição, fiabilidade, custo, redundância), veredito por agente, ranking com incerteza, relatório de ablação.
- **Métricas:** mudança de decisão ao retirar o agente; retorno/drawdown fora da amostra sem o agente; taxa de `sem_dados`; custo por decisão influenciada.
- **Guardrails:** independência — o JUDGE não é alimentado pelos agentes que julga para se autoavaliar; nenhuma pontuação sem ablação ou sem dados; vereditos são recomendações, não alterações automáticas.
- **Dependências:** todos os 24 agentes (alvo), SHERLOCK (25), VALIDATOR (30), COST (31), SUPERVISOR/AUDITOR.

## 7. Riscos e lacunas transversais (evidência lida)

1. **O executivo é uma caixa-preta nos arquivos lidos.** SUPERVISOR, STRATEGIST e MAGNUS (LLM) não têm implementação lida; a decisão real lida é por regras em `cycle.py`. Qualquer afirmação sobre “o que o MAGNUS decidiu e porquê” em produção está **não verificada**.
2. **Circularidade SMA 10/30.** TREND sinaliza com SMA 10/30; CHRONOS “testa” SMA 10/30; MULTIVERSE simula as operações de SMA 10/30. Três agentes, uma única ideia.
3. **Funções de risco sem travão ligado.** GUARDIAN/SHIELD/SENTINEL reportam, mas nos arquivos lidos nada prova que a objeção trave a decisão fora de `cycle.py` (onde o travão é a objeção de volume/SMA100, não o drawdown).
4. **Fontes externas frágeis.** LEVIATHAN, MACRO, FLOW e PULSE dependem de fontes (`onchain`, `macro`, `book`, `social`) cuja disponibilidade em produção está **não verificada**; o código prevê `missing`, mas não prevê o que o executivo faz com 4 agentes em `sem_dados` ao mesmo tempo.
5. **Riscos estáticos de código (leitura, não execução):** `oracle()` e `pulse()` acedem ao primeiro elemento sem verificar lista vazia; VISION só conhece 2 padrões; NEURAL devolve probabilidade “não calibrada”; CHRONOS reporta backtest dentro da amostra como se fosse teste.
6. **Custo de IA sem prova de retorno.** Os 6 agentes de IA têm orçamento (700 000 tokens/dia; 2,00 USD/dia) mas nenhum resultado lido prova que o LLM melhore a decisão face às regras — é o teste de MAGNUS (§ 4.22) que falta fazer.
7. **AUDITOR não audita (ainda).** O papel que deveria produzir a evidência de desempenho não tem implementação nos arquivos lidos — por isso esta auditoria só pode classificar *desenho*, não *desempenho*. Os números de desempenho de cada agente estão **não verificados** (ver `AGENTS_PERFORMANCE.md`).

## 8. Recomendações (ordem sugerida)

1. Ligar as objeções de GUARDIAN/SHIELD/SENTINEL à decisão (teste de cobertura, § 5.3) antes de qualquer nova camada.
2. Quebrar a circularidade SMA 10/30: CHRONOS passa a usar `research.evaluate()` (holdout + walk-forward) e a testar hipóteses *diferentes* da regra de sinal.
3. Executar a ablação (§ 5.3) e fundir GUARDIAN/CAPITAL/SHIELD em campos de um relatório de risco (mantendo o travão) e VISION/TREND/LEVELS em campos de um relatório técnico, se os testes o confirmarem.
4. Implementar AUDITOR (ou SHERLOCK + JUDGE) primeiro — sem medição, as restantes decisões são opinião.
5. Só depois, implementar os 8 especialistas (25–32) na branch de pesquisa, um de cada vez, cada um com o seu teste de validação (§ 6.3) e sem tocar no motor de risco oficial.

---
*Documento de staging em `~/workspace/quant-research-lab/AGENT_AUDIT.md`. Não foi feito push. Fontes: arquivos listados no § 1, lidos via API do GitHub em 13/12/2026, `main b1ca974` (salvo indicação em contrário na Fase 05).*
