# Viabilidade técnica de expansão multi-mercado — Plataforma de inteligência financeira multiagente

**Data da pesquisa:** 13 de dezembro de 2026
**Contexto:** plataforma hoje centrada em criptomoedas via Binance, em ambiente de simulação (sem dinheiro real). Este documento avalia a expansão para: ações brasileiras (B3), ações americanas, ETFs, criptomoedas além da Binance e índices.
**Escopo:** fornecedores de dados de mercado, tipos de dados, custos públicos, limitações, licenciamento/redistribuição e considerações regulatórias básicas.
**Aviso:** documento técnico de pesquisa. Não é orientação jurídica, não é recomendação de investimento e nenhum serviço foi contratado. Preços são os publicados nas fontes consultadas nas datas indicadas; confirme sempre na página oficial do fornecedor antes de qualquer contratação. Valores marcados como **não verificado** não foram confirmados em fonte primária nesta pesquisa.

---

## 1. Resumo executivo

1. **A expansão é tecnicamente viável em todos os cinco mercados**, mas o gargalo não é código — é **licenciamento de dados**. Em ações e índices, o dado em tempo real e, principalmente, a **exibição/redistribuição a terceiros** são produtos licenciados à parte, com custo muito superior ao plano "self-service" que aparece na página de preços.
2. **Cripto multi-exchange é a expansão de menor atrito**: Kraken e Coinbase oferecem APIs públicas gratuitas de market data (REST + WebSocket), sem chave para dados públicos, no mesmo paradigma 24/7 já usado com a Binance. O trabalho é normalização de símbolos/formatos e reconciliação entre fontes, não licenciamento.
3. **Ações dos EUA têm o ecossistema de APIs mais maduro e barato para uso interno/delayed** (planos gratuitos utilizáveis e pagos a partir de US$ 29/mês), e **ETFs americanos "pegam carona"** no mesmo feed de preços, pois são valores mobiliários listados. Dados específicos de ETF (NAV, carteira/holdings, taxa de administração, fluxos) são uma camada adicional, geralmente em planos superiores.
4. **B3 é viável para simulação com dados de fim de dia (EOD) ou com atraso**, via arquivos públicos COTAHIST (com restrições de uso) e APIs de terceiros como a brapi (R$ 0–1.399,99/mês). Porém, **tempo real, livro de ofertas (L1/L2) e redistribuição licenciada exigem contrato com a B3 ou distribuidor licenciado**, com licenças a partir de R$ 320/mês (snapshot com atraso) até R$ 6.000/mês por dataset (distribuição em tempo real), mais taxas por usuário/aplicação.
5. **Índices são o mercado mais caro e contratual**: o valor do índice é produto intelectual do seu provedor (S&P Dow Jones Indices, MSCI, FTSE Russell, Nasdaq, Cboe, B3). Não há preço público único de licenciamento direto; distribuidores cobram taxas por índice/usuário. Para simulação e benchmark interno, a rota pragmática é usar **ETFs como proxy** (ex.: SPY, BOVA11) ou **calcular um índice próprio** a partir dos constituintes, sem usar a marca/valor oficial comercialmente.

**Ordem de expansão recomendada (justificativa técnica na seção 10):**

| Ordem | Mercado | Motivo principal |
|---|---|---|
| 1 | Criptomoedas além da Binance (Kraken, Coinbase, CoinGecko) | APIs públicas gratuitas, reaproveita pipeline 24/7 atual, valida a camada multi-fonte |
| 2 | Ações americanas + ETFs americanos (EOD/delayed primeiro) | APIs maduras, fundamentos disponíveis, ETFs no mesmo feed; tempo real é upgrade posterior |
| 3 | Ações B3 + ETFs B3 (EOD/delayed) | Relevância local alta, mas real-time/redistribuição dependem de licença B3; começar com atraso |
| 4 | Índices (proxy via ETF/cálculo próprio; licenciamento direto só com produto comercial) | Licenciamento contratual e caro; benchmark pode ser resolvido sem licença no início |

---

## 2. Premissas e implicações arquiteturais

A plataforma atual opera com cripto (Binance): mercado 24/7, sem calendário de pregão, sem eventos corporativos clássicos (dividendos, splits são raros e diferentes), preços em USDT/USD e livro de ofertas contínuo. Expandir para mercados listados muda premissas fundamentais:

| Dimensão | Cripto (atual) | Ações/ETFs listados | Índices |
|---|---|---|---|
| Calendário | 24/7 | Pregão com abertura/fechamento, feriados, leilões, circuit breakers; pré/pós-mercado nos EUA | Calculado durante o pregão dos constituintes |
| Fusos horários | UTC como referência simples | America/Sao_Paulo (B3), America/New_York (EUA), com horário de verão americano | Idem aos constituintes |
| Eventos corporativos | Irrelevantes na prática | Dividendos, JCP, splits, grupamentos, bonificações — exigem **preço ajustado** e tratamento point-in-time | Rebalanceamentos periódicos (ex.: Ibovespa quadrimestral) |
| Moeda | USD/USDT | BRL (B3), USD (EUA) — exige camada cambial (ex.: PTAX) para comparação | Pontos, na moeda do índice |
| Universo | Pares listados na exchange | Tickers com listagem/deslistagem — risco de **viés de sobrevivência** em backtest | Carteira teórica muda; histórico de constituintes é dado à parte |
| Livro de ofertas | L2 público e gratuito | L1/L2 licenciados; nos EUA, profundidade completa é feed proprietário por bolsa | Não há livro do índice em si (há futuros/ETFs sobre ele) |
| Fundamentos | Não se aplica | Balanços trimestrais com data de divulgação — backtest exige **point-in-time** (sem look-ahead) | Metodologia pública; pesos e constituintes são licenciáveis |
| Latência relevante | Segundos/minutos bastam para simulação | EOD/delayed bastam para simulação diária; intradiário exige licença maior | EOD basta para benchmark |

**Conclusão arquitetural:** antes de qualquer mercado novo, a plataforma precisa de (a) um **modelo canônico de instrumento** (identificador interno + mapeamentos por fornecedor, ex.: `PETR4` vs `PETR4.SA` vs `PETR4` na B3; `XBTUSD` na Kraken vs `BTC-USD` na Coinbase), (b) um **calendário de pregão por mercado**, (c) uma **camada de ajustes por eventos corporativos** e (d) **metadados de licença por fonte** (o que pode ser exibido, armazenado e redistribuído). Sem isso, cada mercado novo vira uma integração artesanal.

---

## 3. Metodologia da pesquisa

- Buscas e leitura de páginas públicas de fornecedores e de análises que citam as páginas oficiais de preços/termos, realizadas em 13/12/2026.
- Preços citados são **preços de lista públicos** encontrados nas fontes (com a data de verificação indicada pela própria fonte, em geral outubro–novembro de 2026). Quando a fonte é secundária (ex.: comparativo que leu a página oficial), isso é indicado.
- Nenhum plano foi contratado, nenhuma chave de API foi criada e nenhum dado pago foi acessado.
- "Fornecedor autorizado" é usado aqui em dois sentidos: (i) a própria bolsa/exchange ou seu distribuidor licenciado; (ii) agregadores que declaram licenças das bolsas de origem. Agregadores sem cadeia licenciada declarada são identificados como tal.

---

## 4. Criptomoedas além da Binance

### 4.1 Fornecedores

| Fornecedor | Tipo | Dados | Acesso |
|---|---|---|---|
| **Kraken** | Exchange (API oficial) | Ticker, OHLC, livro de ofertas (Depth), trades, pares spot e derivativos | Público sem chave para market data; REST + WebSocket + FIX |
| **Coinbase** (Exchange/Advanced Trade) | Exchange (API oficial) | Ticker, candles, livro de ofertas, estatísticas 24h | Público sem chave para market data; REST + WebSocket + FIX |
| **CoinGecko** | Agregador multi-exchange | Preços agregados, histórico, market cap, volume, dados on-chain (planos superiores) | Chave Demo gratuita ou planos pagos |
| Binance (atual) | Exchange | Já integrado | — |
| OKX, Bybit etc. | Exchanges | Similares | Não pesquisados em detalhe — **não verificado** nesta rodada |

### 4.2 Tipos de dados

- **Preço/candles:** Kraken OHLC (intervalos de 1 a 1440 min, até 720 candles/chamada, histórico desde 2013); Coinbase candles (granularidades fixas de 60s a 86400s, 300 candles/chamada, histórico desde 2015).
- **Livro de ofertas:** ambas oferecem book público via REST/WebSocket — equivalente funcional ao que a plataforma já consome da Binance.
- **Fundamentos:** não se aplica a cripto spot; o CoinGecko agrega métricas de mercado (market cap, supply, volume por exchange) e, em planos pagos, dados on-chain.

### 4.3 Custos e limites (verificados nas fontes)

| Fornecedor | Custo do market data público | Rate limit público |
|---|---|---|
| Kraken | Gratuito (sem assinatura; custos são taxas de negociação, irrelevantes para simulação) | Contador com decaimento: na prática ~1 req/s sustentada para endpoints públicos; limites por tier de verificação (contador máx. 15–20, decaimento 0,33–1/s) |
| Coinbase | Gratuito para API pública | 10 req/s por IP em endpoints públicos; WebSocket com limite de conexões/mensagens por IP |
| CoinGecko Demo | US$ 0 | 10.000 créditos/mês; limite por minuto publicado de 30 chamadas/min na página de planos (uma análise de nov/2026 leu 100/min para a chave Demo — **divergência não resolvida; confirmar na documentação oficial**) |
| CoinGecko Basic | US$ 35/mês (US$ 29/mês no anual) | 100.000 créditos/mês; 250–300 chamadas/min conforme a fonte |
| CoinGecko Analyst | US$ 129/mês (US$ 103,20/mês no anual) | 500.000 créditos/mês; 500 chamadas/min; histórico desde 2013; WebSocket |

### 4.4 Limitações

- **Símbolos idiossincráticos:** Kraken usa `XBT` para BTC e formatos próprios (`XXBT` em respostas); Coinbase usa `BTC-USD`. Exige tabela de mapeamento — problema conhecido e barato de resolver.
- **Rate limits mais apertados que a Binance:** Kraken ~1 req/s sustentada exige **batching** (vários pares por chamada) e preferência por WebSocket para atualização contínua.
- **Cobertura por exchange:** cada exchange só tem os pares que lista (Kraken: 640+ ativos; Coinbase: 550+ pares, segundo comparativo consultado). Para universo amplo e preço de referência consolidado, o agregador (CoinGecko) complementa, mas com menor granularidade intradiária no plano gratuito.
- **Qualidade de preço:** preços diferem entre exchanges (spread inter-exchange, liquidez). Para simulação multiagente, isso é uma **vantagem analítica** (arbitragem estatística, detecção de outliers), desde que o motor de simulação declare qual preço usa para marcar posições.

### 4.5 Licenciamento e regulação

- Dados públicos de exchanges cripto são, em geral, utilizáveis para análise interna/simulação sem licença de market data comparável à de bolsas de valores; os termos de uso de cada exchange regem redistribuição comercial e devem ser lidos antes de exibir dados a terceiros. **Redistribuição comercial de feeds cripto: verificar termos de cada exchange — não verificado em detalhe nesta pesquisa.**
- No Brasil, o mercado de criptoativos tem marco legal próprio (Lei nº 14.478/2022) e regulação infralegal em evolução pelo Banco Central/CVM conforme o tipo de ativo/serviço. Para uma plataforma de **simulação e inteligência analítica** (sem custódia, sem execução com dinheiro real, sem recomendação personalizada), o risco regulatório principal não é o dado, e sim a **fronteira entre análise educacional/simulação e recomendação de investimento** — ponto que vale para todos os mercados deste documento e deve ser validado com assessoria jurídica antes de qualquer oferta pública.

**Veredito cripto:** viabilidade **alta**, custo de dados **zero** para começar, esforço concentrado em normalização e reconciliação multi-fonte.

---

## 5. Ações americanas (NYSE, Nasdaq e demais bolsas dos EUA)

### 5.1 Fornecedores

| Fornecedor | Tipo | Observações |
|---|---|---|
| **Massive** (ex-Polygon.io; renomeada em 30/10/2025) | Agregador licenciado | REST + WebSocket + flat files; planos por classe de ativo; referência atual para desenvolvedores |
| **Twelve Data** | Agregador global | Uma API para ações, ETFs, forex, cripto, índices; modelo de créditos; planos individuais e business separados |
| **Tiingo** | Agregador | Forte em EOD histórico longo (desde 1962) e IEX intradiário; licença comercial interna barata e explícita |
| **Alpha Vantage** | Agregador | Ações, fundamentos, forex, cripto, indicadores econômicos; declara-se provedor licenciado Nasdaq (segundo sua página de suporte citada nas fontes) |
| **EODHD** | Agregador global (60+ bolsas) | EOD mundial barato; fundamentos desde 1985 (EUA); WebSocket US/EU via Cboe (book de uma venue, não o tape consolidado) |
| IEX (bolsa) via Tiingo | Feed de uma venue | IEX tem ~4,5% de market share; preço IEX ≠ NBBO consolidado. **IEX Cloud foi descontinuada em 31/08/2024** — não é mais opção |
| Bolsas/SIPs (CTA, UTP) | Fonte oficial consolidada | Tape consolidado (NBBO) licenciado por assinante; feeds proprietários por bolsa (Nasdaq TotalView, NYSE Integrated etc.) |
| Yahoo Finance / Stooq | Fontes não oficiais para uso comercial | Ver seção 5.5 — **não recomendados como base de produto** |

### 5.2 Tipos de dados

- **Preço/candles:** EOD, intradiário (minuto/segundo conforme plano), trades e quotes (bid/ask) nos planos superiores; WebSocket nos planos pagos.
- **Livro de ofertas:** profundidade completa (L2) é feed proprietário por bolsa (TotalView, Integrated, OpenBook) — caro e licenciado por usuário; agregadores self-service oferecem, no máximo, topo do livro (L1/NBBO) ou book de uma venue (IEX, Cboe EDGX).
- **Fundamentos:** demonstrações (income statement, balance sheet, cash flow), ratios, dividendos, splits, earnings, estimativas — disponíveis em Twelve Data (planos Pro/Ultra, custo em créditos), Alpha Vantage, Massive (Financials & Ratios, add-on de US$ 29/mês ou incluído no Advanced), Tiingo (add-on de fundamentos de terceiro, US$ 9,99–49,99/mês no Power conforme profundidade; US$ 100–200/mês business) e EODHD (plano Fundamentals US$ 59,99/mês, sem preços).
- **Referência:** corporate actions, security master, calendários de earnings/dividendos, notícias (varia por fornecedor).

### 5.3 Custos e limites (preços públicos verificados nas fontes)

**Massive (ex-Polygon.io) — planos individuais de ações:**

| Plano | Preço | Limite | Atraso | Histórico |
|---|---|---|---|---|
| Stocks Basic | US$ 0 | 5 chamadas/min | Fim de dia | 2 anos |
| Stocks Starter | US$ 29/mês | Ilimitado* | 15 min | 5 anos |
| Stocks Developer | US$ 79/mês | Ilimitado* | 15 min | 10 anos (+ trades) |
| Stocks Advanced | US$ 199/mês | Ilimitado* | Tempo real (+ quotes, Financials & Ratios) | 20+ anos |
| Stocks Business | US$ 2.499/mês | Ilimitado* | Tempo real | 20+ anos — **necessário para exibir dados a terceiros** |

\* "Ilimitado" conforme a página de preços citada; limites técnicos de snapshot (ex.: 250 tickers/requisição) continuam existindo.

**Twelve Data — planos individuais (modelo de créditos; a maioria dos endpoints custa 1 crédito/símbolo; fundamentos custam 10–100 créditos):**

| Plano | Preço | Créditos/min | Limite diário | Abrangência |
|---|---|---|---|---|
| Basic | US$ 0 | 8 | 800/dia | EUA (ações/ETFs em tempo real), forex, cripto |
| Grow | US$ 29–79/mês | 55–377 | Sem limite diário | 20+ mercados; fundamentos básicos |
| Pro | US$ 99–229/mês | 610–1.597 | Sem limite diário | 70+ mercados; WebSocket completo |
| Ultra | US$ 329–999/mês | 2.584–10.946 | Sem limite diário | 80+ mercados; métricas completas de ETFs/fundos |
| Venture (business) | US$ 149–499/mês | 610–2.584 | Sem limite diário | 70+ mercados — **exibir a usuários** |
| Enterprise (business) | a partir de US$ 1.099/mês | 10.946–100.000 | Sem limite diário | Todos os mercados, SLA 99,99% |

**Tiingo:**

| Plano | Preço | Limites | Licença |
|---|---|---|---|
| Starter | US$ 0 | 50 req/h; 1.000/dia; 500 símbolos únicos/mês; 1 GB/mês | Uso interno |
| Power | US$ 30/mês | 10.000 req/h; 100.000/dia; 40 GB/mês | Individual, uso interno |
| Commercial | US$ 50/mês | 20.000 req/h; 150.000/dia; 100 GB/mês | Uso comercial interno (até 2 desenvolvedores) |
| Display Redistribution | US$ 250/mês (startups) / US$ 500/mês (enterprise) | 80.000–1.200.000 req/h; até 1 TB/mês | **Redistribuição/exibição** |

**Alpha Vantage:** gratuito com 25 requisições/dia (a maioria dos datasets; intradiário, tempo real, índices e opções são premium); pagos de US$ 49,99/mês (75 req/min) a US$ 249,99/mês (1.200 req/min), sem limite diário. Tempo real americano a partir do plano de US$ 99,99/mês segundo análise consultada; o de US$ 49,99 é 15 min delayed.

**EODHD:** gratuito com 20 chamadas/dia; EOD Historical US$ 19,99/mês (60+ bolsas); EOD+Intraday US$ 29,99/mês; Fundamentals US$ 59,99/mês; All-In-One US$ 99,99/mês. Planos pagos: 100.000 chamadas/dia a 1.000 req/min, com pesos por endpoint (fundamentos = 10 chamadas; bulk por bolsa = 100). Comercial interno US$ 399/mês; Enterprise US$ 2.499/mês. Cotações REST com atraso de 15–20 min; WebSocket em tempo real (EUA + Europa) limitado a 50 tickers simultâneos nos planos pessoais.

### 5.4 Limitações técnicas relevantes

- **Atraso vs tempo real:** planos baratos são EOD ou 15 min delayed. Para simulação com ciclos de minutos/horas, delayed é aceitável **desde que o motor de simulação não execute ordens fictícias a preços que não existiriam no instante simulado** (o relógio da simulação deve respeitar o atraso da fonte).
- **IEX-only não é o mercado:** feeds baseados só na IEX (Tiingo intradiário de produção) refletem ~4,5% do volume; para papéis líquidos o preço é próximo, para papéis ilíquidos pode ficar defasado. Para marcação de carteira simulada, EOD consolidado é mais fiel que intradiário de uma venue.
- **Créditos ≠ chamadas:** na Twelve Data e na EODHD, fundamentos e endpoints premium custam múltiplos créditos; o orçamento de chamadas precisa ser calculado por endpoint, não por requisição HTTP.
- **Histórico e survivorship:** profundidade varia (2 anos no gratuito da Massive; 30+ anos de EOD na Tiingo/EODHD). Backtest sério exige tickers deslistados e ajustes — verificar por fornecedor antes de confiar em resultados.
- **Fundamentos point-in-time:** nem todo agregador garante a data de divulgação original (as-reported vs restated). Sem isso, agentes fundamentalistas em backtest sofrem look-ahead bias. **Não verificado fornecedor a fornecedor nesta pesquisa — item obrigatório de validação antes de usar fundamentos em backtest.**

### 5.5 Licenciamento e regulação (EUA)

- O mercado americano de dados é licenciado em camadas: **bolsa → SIP (CTA/UTP) → distribuidor → assinante**. Os termos que encarecem são: **display vs non-display** (uso por algoritmo também é licenciado, e costuma custar mais), **profissional vs não-profissional** (empresa de uma pessoa não é "não-profissional"), **contagem por usuário/dispositivo** e **redistribuição**.
- Referências de custo do tape consolidado (CTA, conforme tabela publicada citada nas fontes): assinante não-profissional US$ 1,00/mês por rede; profissional US$ 45 (Network A) / US$ 23 (Network B) por dispositivo/mês; redistribuição US$ 1.000/mês por rede; non-display US$ 1.000–2.000/mês por categoria/rede. Feeds proprietários são muito mais caros (ex.: NYSE Integrated com acesso de US$ 8.400/mês + US$ 16/78 por usuário não-profissional/profissional + US$ 4.400/mês de redistribuição, segundo guia de preços de 2026 citado nas fontes).
- **Consequência prática:** nenhum plano self-service barato autoriza exibir preços a usuários de um produto. Massive Business (US$ 2.499/mês), Twelve Data Venture (a partir de US$ 149/mês), Tiingo Redistribution (US$ 250–500/mês) e EODHD Enterprise (US$ 2.499/mês) são os degraus de entrada para exibição — com escopos diferentes que precisam ser lidos nos termos.
- **Yahoo Finance não tem API pública oficial**; bibliotecas como yfinance acessam endpoints não documentados, com termos do Yahoo que vedam uso comercial e coleta automatizada sem permissão. **Stooq** oferece histórico gratuito apenas para uso pessoal, com redistribuição vedada sem consentimento, sem API documentada e com acesso automatizado restringido em 2026. Ambos servem, no máximo, para estudo pessoal — **não como fonte de um produto**, e seu uso em pesquisa interna deve respeitar os termos vigentes.
- Para a plataforma em **simulação interna**, planos individuais/business de uso interno são suficientes; o salto de custo aparece quando (e se) houver exibição pública de cotações. Recomendação de produto: exibir **resultados derivados** (decisões dos agentes, desempenho simulado, gráficos históricos com atraso) em vez de cotações em tempo real reduz a exposição de licenciamento, mas a fronteira exata depende dos termos de cada fornecedor e de validação jurídica.

**Veredito EUA:** viabilidade **alta** para simulação (EOD/delayed, custo de US$ 0–99/mês); **média** para produto com exibição (licenças business de US$ 149–2.499/mês + obrigações de contagem/reporte de assinantes quando aplicável).

---

## 6. ETFs

ETFs são valores mobiliários listados: o **preço** vem do mesmo feed das ações. O que muda é a camada de dados do fundo.

### 6.1 Tipos de dados específicos

- **Preço de mercado:** idêntico a ações (EOD, intradiário, quotes) — coberto pelos fornecedores da seção 5 e, para ETFs da B3 (ex.: BOVA11, IVVB11, SMAL11), pelos fornecedores da seção 7.
- **NAV (valor patrimonial por cota)** e **prêmio/desconto** em relação ao preço de mercado.
- **Carteira (holdings):** posições e pesos, atualizados diariamente pelos emissores americanos (arquivos públicos dos emissores e filings N-PORT) — agregadores normalizam isso.
- **Taxa de administração (expense ratio), AUM, fluxos (criações/resgates), yield, benchmark, exposições setoriais/geográficas.**

### 6.2 Fornecedores e custos

| Fornecedor | Dados de ETF | Custo/limites |
|---|---|---|
| Massive, Tiingo, Twelve Data (preços) | ETFs como tickers listados no feed de ações | Mesmos planos da seção 5 |
| Twelve Data (dados do fundo) | Diretório de ETFs; resumo com NAV, expense ratio, yield, ativos líquidos; performance e composição | Endpoints completos de ETF no plano Ultra (US$ 329–999/mês); custam 200–800 créditos/requisição |
| EODHD | ~20.000 ETFs entre 150.000+ tickers; preços EOD/intradiário; holdings em evolução (API de holdings em beta citada nas fontes) | Planos da seção 5; comercial a partir de US$ 399/mês |
| Alpha Vantage | `ETF_PROFILE` entre os endpoints disponíveis (inclusive no gratuito, segundo análise consultada) | 25 req/dia no gratuito; premium a partir de US$ 49,99/mês |
| FactSet Funds API | Referência, NAV, fluxos, AUM, holdings, expense ratios (institucional) | Sob consulta — **preço não verificado**; rate limit publicado de 10 req/s |
| Emissores (iShares, Vanguard, State Street etc.) | Arquivos diários de holdings/NAV nos sites dos emissores | Gratuitos para consulta; uso automatizado/redistribuição sujeito aos termos de cada emissor — **não verificado emissor a emissor** |
| B3/brapi (ETFs Brasil) | Cotações e histórico de ETFs listados na B3 | Mesmos planos da seção 7 |

### 6.3 Limitações e licenciamento

- Holdings têm **defasagem e granularidade variáveis** por emissor; fluxos diários são estimativas de criações/resgates. Para agentes que analisam exposição (look-through), é preciso datar cada snapshot de carteira e não misturar datas.
- ETFs alavancados/inversos têm dinâmica própria (rebalanceamento diário) — o motor de simulação deve tratá-los como instrumentos distintos, não como "ação do índice".
- Licenciamento do preço segue o das ações; dados do fundo (holdings/NAV) têm termos próprios por agregador/emissor. Usar o **nome do índice** que o ETF replica em material comercial é questão separada (seção 8).

**Veredito ETFs:** viabilidade **alta** e incremental — entram junto com ações dos EUA (preço) e ganham profundidade (holdings/NAV) conforme o plano. Para a plataforma, ETFs são também a **ponte prática para índices** (benchmark investível e simulável).

---

## 7. Ações brasileiras (B3)

### 7.1 Fornecedores

| Fornecedor | Tipo | Dados | Atualização |
|---|---|---|---|
| **B3 — Market Data** | Fonte oficial licenciada | Cotações, negócios e livro de ofertas L1/L2, negócio a negócio | Tempo real (<15 min) ou atraso (≥15 min, contínuo ou snapshot); acesso direto ou via distribuidor licenciado |
| **B3 — UP2DATA** | Fonte oficial (arquivos) | Fechamento e dados de referência (TXT/CSV/JSON/XML), renda variável, fixa, moedas, commodities | Fim de dia; **somente pessoa jurídica** |
| **B3 — COTAHIST** | Arquivos públicos | Séries históricas diárias do mercado à vista desde 1986 (abertura, máxima, média, mínima, fechamento, negócios, volume) | Fim de dia; download sem custo |
| **B3 for Developers** | APIs B2B | 114 APIs de negócio (Área do Investidor até D-1, Balcão, Listados, Tesouro Direto etc.) — **não é API de cotações** | Varia; clientes B2B, sob consulta |
| **brapi** | Agregador brasileiro (API REST JSON) | Cotações, histórico com `adjustedClose`, fundamentos, dividendos, FIIs, opções (EOD), futuros, Tesouro Direto, macro, câmbio PTAX, cripto | Atraso de 30 min (gratuito), 15 min (Startup), 5 min (Pro/Business); **sem livro de ofertas nem tick-by-tick**; declara não ser distribuidora licenciada da B3 |
| bolsai, Dados B3, HG Brasil Finance, Partnr, OpLab etc. | Agregadores brasileiros | Fundamentos, FIIs, opções (OpLab em tempo real para uso pessoal) | Variável — comparativo consultado indica gratuitos de 200–400 req/dia e pagos a partir de R$ 24,90–49,90/mês (bolsai Pro R$ 49/mês; Dados B3 Pro R$ 49,90/mês; HG Brasil a partir de R$ 24,90/mês) |
| EODHD / Twelve Data / Alpha Vantage | Agregadores globais | Cobertura de B3 limitada ou ausente conforme o plano (Twelve Data sem B3 nos planos citados no comparativo; Alpha Vantage com cobertura internacional parcial) | Verificar ticker a ticker — **cobertura B3 desses agregadores não verificada em detalhe** |

### 7.2 Tipos de dados

- **Preço/candles:** COTAHIST (diário, **sem ajuste por proventos/inflação**, texto de largura fixa, exige parser e tratamento de moeda/fator de cotação); brapi (diário e intradiário conforme plano, com preço ajustado por dividendos/JCP/splits/grupamentos); Market Data B3 (tempo real/delayed, L1/L2, negócio a negócio — única rota licenciada para livro e tick).
- **Fundamentos:** demonstrações da CVM desde 2009/2010 conforme o agregador (brapi Pro: trimestrais desde 2009; Dados B3: demonstrações da CVM desde 2010 com link para a fonte). A fonte primária pública são os dados abertos da CVM — úteis para validação point-in-time.
- **Eventos corporativos/dividendos:** agregadores entregam proventos e `adjustedClose`; para backtest auditável, manter preço bruto + fatores de ajuste separados.
- **FIIs, BDRs, opções, futuros, Tesouro Direto:** cobertos em graus variados pelos agregadores brasileiros; opções em tempo real aparecem no OpLab (uso pessoal).

### 7.3 Custos e limites (preços públicos verificados nas fontes)

**B3 oficial (Política Comercial de Market Data 2026, valores nacionais para mercados listados, por mês e por dataset):**

| Licença | Valor |
|---|---|
| Distribuição em tempo real | R$ 6.000,00/mês por dataset |
| Distribuição com atraso contínuo | R$ 1.920,00/mês por dataset |
| Distribuição com atraso snapshot | R$ 320,00/mês por dataset |
| Uso próprio em tempo real | R$ 3.200,00/mês por dataset |
| Aplicações de consumo (ex.: terminal não profissional) | R$ 1,86/mês por dataset (exemplo citado) + demais aplicações non-display conforme tabela |
| UP2DATA | R$ 850,17/mês (acesso indireto) ou R$ 1.698,24/mês (direto), + canais especializados à parte |

Observações: licença é só parte do custo (somam-se aplicações por usuário e non-display); mercado à vista e futuros são datasets distintos; há reajuste anual (IPCA para tarifas em BRL) e nova versão da política a partir de 01/11/2026 com tabela para 2027 — **confirmar valores vigentes diretamente com a B3 antes de orçar**. Licenças internacionais são em USD (ex.: distribuição em tempo real US$ 4.000/mês por dataset, segundo resumo da política).

**brapi:**

| Plano | Preço | Requisições | Histórico | Atualização |
|---|---|---|---|---|
| Gratuito | R$ 0 | 1.000/mês; 1 ativo/requisição | Até 3 meses | 30 min |
| Startup | R$ 119,99/mês | 150.000/mês; 10 ativos/requisição | Até 1 ano | 15 min |
| Pro | R$ 139,99/mês | 500.000/mês; 20 ativos/requisição | 10+ anos | 5 min |
| Business | R$ 1.399,99/mês | 10.000.000/mês; 100 ativos/requisição | 10+ anos (+ intradiário de até 1 mês) | 5 min |

Termos da brapi citados nas fontes: permitem exibir os dados no produto do cliente, mas não revender a API nem entregar dados brutos a terceiros como feed; a brapi não é distribuidora licenciada da B3 e não revende o feed Market Data.

**COTAHIST:** download sem custo, desde 1986 — **mas** a B3 informa que os dados são para consulta informativa e que a coleta automatizada é expressamente vedada (inclusive por ferramentas de IA), segundo a página de cotações históricas citada nas fontes. Uso em produto automatizado, portanto, **não deve** se apoiar em scraping do COTAHIST; o caminho correto para automação é licença B3/distribuidor ou agregador com termos compatíveis.

### 7.4 Limitações

- **Sem API REST pública oficial de cotações:** integração oficial é por contrato/feed (Market Data) ou arquivos (UP2DATA/COTAHIST) — mais pesada que o padrão REST self-service dos agregadores americanos.
- **Atraso mínimo dos agregadores:** 5 min no melhor plano da brapi; sem L2. Para agentes com ciclos de 5–15 min, é suficiente; para microestrutura, não.
- **Ajustes e qualidade:** COTAHIST exige tratamento de moeda histórica, fator de cotação e tipo de mercado; agregadores resolvem o ajuste, mas o backtest deve guardar preço bruto e ajustado separadamente.
- **Calendário e liquidez:** pregão 10h–17h (horário de Brasília, com variações), leilões de abertura/fechamento, after-market, feriados brasileiros e papéis com baixa liquidez — o simulador precisa modelar leilão e slippage com mais cuidado que em cripto.
- **Fundamentos point-in-time:** usar a data de divulgação na CVM, não a data de referência do trimestre.

### 7.5 Licenciamento e regulação (Brasil)

- **Dados em tempo real da B3 exigem licença** (uso próprio ou distribuição), com contrato, relatórios periódicos de consumo e controle de usuários finais. Redistribuir cotações (mesmo com atraso, conforme a modalidade) sem licença/distribuidor autorizado expõe a plataforma a descumprimento contratual com a B3.
- Distribuidores licenciados são listados pela B3; corretoras e plataformas de negociação operam sobre essa cadeia. Uma plataforma de inteligência/simulação que **não exibe cotações brutas** e trabalha com dados atrasados/EOD de agregador com termos permissivos tem exposição menor — mas a análise é caso a caso e pede validação jurídica.
- No plano regulatório, a CVM regula, entre outros, analistas de valores mobiliários, consultores e a oferta de recomendações. Uma plataforma multiagente que produz **análises e simulações** precisa manter fronteira clara com recomendação personalizada e com gestão de recursos — de novo, ponto de validação jurídica antes de oferta pública, válido para todos os mercados.
- Dados pessoais de investidores (se um dia houver Área do Investidor B3) envolveriam LGPD e consentimento — fora do escopo atual, registrado como alerta.

**Veredito B3:** viabilidade **alta** para simulação EOD/delayed com agregador (R$ 0–139,99/mês para começar); **média** para tempo real/redistribuição (licença B3 a partir de R$ 320–6.000/mês por dataset + aplicações + contrato e reporte).

---

## 8. Índices (Ibovespa, S&P 500, Nasdaq-100, Dow Jones, MSCI, FTSE Russell, VIX etc.)

### 8.1 Natureza do dado

O valor de um índice é **calculado pelo seu provedor** a partir dos preços dos constituintes, com metodologia, pesos e divisor próprios. Esse número é um produto licenciado do provedor — não é um dado "da bolsa" no mesmo sentido de um trade. Por isso, feeds de ações **não incluem automaticamente** o direito de exibir SPX, VIX, Russell ou Ibovespa em tempo real.

### 8.2 Fornecedores e rotas de acesso

| Rota | Exemplos | Custo público |
|---|---|---|
| Licenciamento direto com o provedor do índice | S&P Dow Jones Indices, MSCI, FTSE Russell, Nasdaq, Cboe, B3 (índices B3) | Sob consulta/contrato — **preço público não verificado**; licenças para produtos (ETFs, derivativos) são tipicamente em bps sobre AUM + mínimos, negociadas caso a caso |
| Distribuidores/plataformas que repassam taxas por índice | IQFeed (DTN), CQG, Sierra Chart, ThetaData | Exemplos publicados (não-profissional): S&P 500 US$ 7,35/mês (IQFeed) ou US$ 15 (CQG); Cboe indexes US$ 9,29 (IQFeed) / US$ 17 (CQG); Nasdaq US$ 12,60 / US$ 16; Russell US$ 11,55 (IQFeed) vs US$ 145 (CQG) — **a variação entre distribuidores é grande**; Cboe Global Indices Feed citado a partir de US$ 1.000/mês para licença de feed |
| Agregadores de APIs (Twelve Data, EODHD, Alpha Vantage) | Valores de índices como símbolos (ex.: SPX, IXIC, DJI) conforme plano | Incluídos nos planos da seção 5 em graus variados; Alpha Vantage trata índices como premium (a partir do plano de US$ 99,99/mês segundo análise consultada); EODHD cita ~600 índices e add-on de constituintes históricos |
| B3 (índices brasileiros) | Ibovespa, IBrX, IFIX etc. via Market Data/UP2DATA e publicações | Metodologia e carteira teórica públicas para consulta/pesquisa; uso comercial/produto exige autorização formal da B3 |
| **Proxy via ETF** | SPY/VOO (S&P 500), QQQ (Nasdaq-100), DIA (Dow), BOVA11 (Ibovespa), IVVB11 (S&P 500 em BRL) | Custo = feed de ações/ETFs já contratado; sem licença de índice para simular o ETF |
| **Índice próprio calculado** | Carteira teórica própria a partir de constituintes e preços licenciados | Custo de engenharia; não pode usar marca/metodologia oficial como se fosse o índice oficial |

### 8.3 Tipos de dados

- **Valor do índice:** tempo real, delayed ou EOD (fechamento oficial).
- **Constituintes e pesos:** carteira teórica vigente e histórico de rebalanceamentos — dado separado, frequentemente licenciado (ex.: add-on de constituintes históricos da EODHD).
- **Metodologia:** pública para os principais índices (Ibovespa: retorno total, ponderação por free float com caps, rebalanceamento quadrimestral em janeiro/maio/setembro, critérios de negociabilidade/presença/volume).

### 8.4 Licenciamento e regulação

- Índices da B3 são propriedade intelectual da B3: as publicações permitem consulta, pesquisa e estudos com citação; uso para criar produtos, referenciar instrumentos, derivar dados ou qualquer exploração comercial exige **autorização prévia e formal** da B3, conforme o aviso oficial da página de Índices on Demand.
- O mesmo princípio vale para S&P, MSCI, FTSE Russell e Nasdaq: exibir o valor em tempo real, usar o nome em produto ou construir produto que "replica" o índice são usos licenciados distintos, com taxas e obrigações próprias (inclusive classificação profissional/não-profissional do assinante).
- **Para benchmark interno de simulação**, usar fechamento de ETF proxy ou retorno calculado da carteira teórica pública (pesquisa, com citação) resolve a necessidade analítica sem licença de exibição. O risco aparece ao **publicar** "Ibovespa/S&P 500 em tempo real" ou ao **vender** produto referenciado no índice.

**Veredito índices:** viabilidade **alta como benchmark** (proxy/cálculo próprio, custo marginal zero); **baixa/média como produto de dados exibível** sem contrato direto (custo contratual não público, negociação caso a caso).

---

## 9. Tabela comparativa consolidada

| Critério | Cripto (além Binance) | Ações EUA | ETFs | Ações B3 | Índices |
|---|---|---|---|---|---|
| Fornecedor de entrada recomendado | Kraken + Coinbase (público) + CoinGecko Demo | Twelve Data Basic/Grow ou Massive Basic/Starter; Tiingo p/ EOD longo | Mesmo feed de ações + Twelve Data Ultra/EODHD p/ holdings | brapi (delayed) + COTAHIST manual p/ conferência; B3 Market Data p/ real-time | ETF proxy (SPY/BOVA11) ou cálculo próprio |
| Preço/candles | Sim, tempo real | Sim (EOD/delayed/real-time por plano) | Sim (como ação) | Sim (EOD/delayed; real-time só licenciado) | Valor do índice (licenciado) ou proxy |
| Livro de ofertas | L2 público gratuito | L1/NBBO ou venue única; L2 proprietário caro | L1 como ação | L1/L2 só via Market Data B3 | N/A |
| Fundamentos | N/A (métricas de mercado no CoinGecko) | Sim (vários fornecedores) | NAV, holdings, expense ratio, fluxos | Sim (CVM via agregadores) | Constituintes/pesos (licenciados) |
| Custo para começar (simulação interna) | US$ 0 | US$ 0–29/mês | US$ 0 (preço) a US$ 329+/mês (dados completos do fundo) | R$ 0–139,99/mês | US$ 0 via proxy |
| Custo para exibir a terceiros | Verificar termos por exchange | US$ 149–2.499/mês (business) + regras de assinante | Idem ações + termos do fundo | Licença B3: R$ 320–6.000/mês/dataset + aplicações | Contrato com provedor do índice — **não verificado** |
| Rate limit típico (entrada) | Kraken ~1 req/s; Coinbase 10 req/s | 5/min–800 créditos/dia (gratuito); ilimitado* em pagos Massive | Idem ações | 1.000 req/mês (gratuito brapi) a 500 mil/mês (Pro) | Conforme distribuidor |
| Atraso típico (entrada) | Tempo real | EOD ou 15 min | EOD ou 15 min | 30–5 min (brapi) | EOD (proxy) |
| Principal limitação | Normalização de símbolos; liquidez por venue | Licença display/non-display; IEX ≠ mercado todo | Holdings com defasagem por emissor | Sem API oficial self-service; real-time exige contrato | Licenciamento contratual e caro |
| Esforço de integração | Baixo (reaproveita pipeline atual) | Médio (calendário, ajustes, fundamentos) | Baixo–médio (camada do fundo) | Médio (parser/ajustes, calendário B3, fundamentos CVM) | Baixo (proxy) / alto (licença direta) |
| Viabilidade geral | **Alta** | **Alta** (interno) / média (exibição) | **Alta** | **Alta** (delayed) / média (real-time) | **Alta** (benchmark) / baixa-média (produto) |

\* "Ilimitado" conforme página de preços citada; sujeito a limites técnicos por requisição.

### Cenários de custo mensal de dados (simulação interna, sem exibição pública de cotações)

| Cenário | Composição | Custo estimado |
|---|---|---|
| Mínimo viável | Kraken+Coinbase públicos; Twelve Data Basic ou Massive Basic; brapi gratuito; ETFs via tickers; índices via proxy | **US$ 0 + R$ 0** (com limites apertados) |
| Simulação séria multi-mercado | Twelve Data Grow/Pro ou Massive Starter/Developer; brapi Pro; CoinGecko Basic (opcional) | **~US$ 29–99 + R$ 139,99** |
| Fundamentos profundos EUA + ETFs completos | Twelve Data Ultra ou EODHD All-In-One + Tiingo Power (EOD longo) | **~US$ 99–329** |
| Produto com exibição de cotações a usuários | Business/redistribuição (Twelve Data Venture, Tiingo Redistribution ou Massive Business) + licença B3 de distribuição | **US$ 149–2.499 + R$ 320–6.000/dataset** + obrigações de reporte |

Os cenários são estimativas a partir dos preços de lista citados; não incluem impostos, câmbio, infraestrutura nem assessoria jurídica.

---

## 10. Recomendação de ordem de expansão (justificativa técnica)

### Fase 1 — Cripto multi-exchange (Kraken, Coinbase, CoinGecko)
- **Por quê primeiro:** custo de dados zero, APIs públicas maduras e reaproveitamento direto do pipeline atual (REST/WebSocket, candles, book). O trabalho novo é exatamente a fundação que os outros mercados exigem: **identidade canônica de instrumentos, normalização multi-fonte, detecção de divergência de preços e failover de fonte**. Validar essa camada em cripto (24/7, sem calendário) reduz o risco das fases seguintes.
- **Entregável técnico:** adaptadores Kraken/Coinbase com mapeamento de símbolos, reconciliador de preços (mediana/outlier entre Binance/Kraken/Coinbase), CoinGecko como referência de universo/market cap.

### Fase 2 — Ações americanas + ETFs americanos (EOD/delayed → tempo real)
- **Por quê segundo:** é o mercado listado com APIs mais maduras e baratas para uso interno, fundamentos padronizados e ETFs no mesmo feed. Começar em **EOD/delayed** (US$ 0–29/mês) permite construir calendário de pregão, ajustes por splits/dividendos e fundamentos point-in-time sem pagar tempo real antes de o motor de simulação saber lidar com sessões e leilões. O upgrade para tempo real (Massive Advanced US$ 199/mês ou Twelve Data Pro+) vira decisão de produto, não de arquitetura.
- **Entregável técnico:** calendário NYSE/Nasdaq, camada de corporate actions, relógio de simulação que respeita o atraso da fonte, ETFs como tickers + camada de holdings/NAV quando o plano permitir.

### Fase 3 — Ações B3 + ETFs B3 (EOD/delayed → licença real-time se houver produto)
- **Por quê terceiro (e não segundo):** a relevância local é alta, mas tecnicamente a B3 é o mercado listado mais atritoso: sem API oficial self-service, COTAHIST sem ajuste e com vedação de coleta automatizada, e tempo real/redistribuição dependentes de contrato. Entrar com **brapi delayed + fundamentos CVM** (R$ 139,99/mês no Pro) entrega simulação completa em BRL; a licença Market Data entra apenas quando houver necessidade comprovada de tempo real, L2 ou exibição licenciada.
- **Alternativa de negócio:** se a prioridade comercial for "Brasil primeiro", as Fases 2 e 3 podem ser invertidas sem mudar a arquitetura — aceitando os limites de atraso da brapi (5 min) e adiando fundamentos americanos.
- **Entregável técnico:** parser/validador COTAHIST para conferência (download manual, sem automação vedada), calendário B3, ajustes por proventos/JCP, fundamentos point-in-time a partir da CVM.

### Fase 4 — Índices (benchmark via proxy; licenciamento direto sob demanda)
- **Por quê por último:** índices não são um feed a mais, são um **licenciamento** a mais. A necessidade analítica (benchmark, regime de mercado, beta) é atendida desde a Fase 2/3 por ETFs proxy e por retorno calculado. Licenciar S&P/MSCI/B3 diretamente só se justifica com produto que exiba o índice ou seja referenciado nele.
- **Entregável técnico:** módulo de benchmark com proxy declarado (ex.: "benchmark: BOVA11" em vez de "Ibovespa") e, se necessário, cálculo de índice próprio com metodologia documentada e nome próprio.

### Critérios de passagem entre fases
1. Camada canônica de instrumentos e calendários estável (Fase 1 → 2).
2. Backtest sem look-ahead demonstrável: ajustes e fundamentos point-in-time auditados (Fase 2 → 3).
3. Termos de cada fonte arquivados com o que pode ser armazenado/exibido/redistribuído; decisão jurídica sobre exibição pública antes de qualquer Fase "produto" (transversal).

---

## 11. Riscos e pontos de atenção

- **Licença ≠ acesso técnico:** conseguir baixar um dado não significa poder exibi-lo, armazená-lo indefinidamente ou redistribuí-lo. Yahoo Finance e Stooq são os exemplos clássicos de fontes tecnicamente acessíveis e comercialmente inadequadas.
- **Non-display é licenciado:** nos EUA e na B3, consumir dados por algoritmo (exatamente o caso de uma plataforma multiagente) pode exigir licença non-display mesmo sem tela humana. Planos "individuais" baratos pressupõem uso pessoal/interno — o enquadramento de uma empresa deve ser confirmado nos termos.
- **Viés de sobrevivência e look-ahead:** backtests com universos atuais e fundamentos restated inflam resultados. Exigir tickers deslistados, ajustes separados e datas de divulgação.
- **Qualidade de agregadores:** preços/fundamentos de agregadores baratos têm erros ocasionais relatados; para decisões dos agentes, implementar validações (faixas, saltos, cruzamento entre duas fontes nos ativos principais).
- **Mudança de preços/termos:** todos os valores deste documento são fotos de outubro–dezembro de 2026. Massive é o novo nome da Polygon.io (out/2025) e a B3 tem nova política a partir de nov/2026 — tratar preços como perecíveis.
- **Fronteira regulatória do produto:** simulação educacional, análise e recomendação são atividades distintas para CVM/SEC. A arquitetura de dados não resolve isso; o posicionamento do produto, sim — com validação jurídica.

---

## 12. Fontes

Consultadas em 13/12/2026. Preços e limites citados conforme as páginas e as datas de verificação indicadas em cada fonte.

**B3 / Brasil**
- brapi — "A B3 tem API oficial? Como acessar dados de mercado da B3 em 2026" (Market Data, UP2DATA, COTAHIST, licenças e planos brapi): https://brapi.dev/blog/api-oficial-b3-market-data-alternativa
- B3 — Política Comercial de Market Data 2026 (PDF oficial): https://b3.com.br/data/files/EA/C2/79/58/A73699100A29E189AC094EA8/Politica%20Comercial%20de%20Market%20Data_2026.pdf
- brapi — "Melhores APIs de ações brasileiras (B3) em 2026: comparativo": https://brapi.dev/blog/melhores-apis-acoes-brasileiras-comparativo-2026
- B3 — Ibovespa (metodologia e critérios): https://b3.com.br/pt_br/market-data-e-indices/indices/indices-amplos/ibovespa-b3.htm
- B3 — Índices on Demand (aviso de propriedade intelectual e autorização de uso): https://www.b3.com.br/en_us/market-data-and-indices/indexes/indices-on-demand/

**Ações EUA / agregadores globais**
- Massive (ex-Polygon.io) — preços e limites resumidos a partir da página oficial: https://edgrapi.com/blog/polygon-io-api
- Twelve Data — referência completa (planos, créditos, endpoints, ETFs): https://twelvedata.com/llms-full.txt
- Tiingo — produto IEX (preços, limites, licença de redistribuição): https://www.tiingo.com/products/iex
- Tiingo — análise de preços/licenças: https://stockmarketstack.com/tools/tiingo
- Alpha Vantage — preços e limites: https://edgrapi.com/blog/alpha-vantage-api
- EODHD — preços, limites e licenças: https://stockmarketstack.com/tools/eodhd
- Custos de dados em tempo real nos EUA (bolsas, SIPs, display/non-display): https://stockmarketstack.com/guides/real-time-market-data-fees
- Tabela de encargos CTA/SIP e rotas de licenciamento: https://dev.ronasit.com/blog/how-to-build-a-stock-trading-platform-a-step-by-step/
- Stooq — termos e limitações (uso pessoal, sem redistribuição): https://stockmarketstack.com/tools/stooq
- Yahoo Finance — ausência de API oficial e vedação de uso comercial: https://xfinlink.com/blog/can-you-use-yahoo-finance-data-commercially

**ETFs**
- FactSet Funds API (NAV, holdings, expense ratios, fluxos): https://developer.factset.com/api-catalog/factset-funds-api
- Twelve Data — endpoints de ETF (na referência completa acima): https://twelvedata.com/llms-full.txt

**Cripto**
- Comparativo de APIs cripto gratuitas (Kraken, Coinbase, limites): https://coinpedia.org/information/best-free-crypto-apis-in-2026/
- Comparativo de limites/latência Binance × Coinbase × Kraken × CoinGecko: https://www.hawxtech.net/compare-free-crypto-price-apis-by-rate-limit-and-latency.html
- CoinGecko API — planos e limites (análise a partir da página oficial de preços): https://fincodelabs.com/en/blog/coingecko-api

**Índices**
- Por que valores de índices (SPX, VIX, Russell) custam à parte (taxas por distribuidor): https://stockmarketstack.com/guides/why-index-values-cost-extra

---

*Fim do documento. Próximos passos sugeridos (não executados nesta pesquisa): (1) validar point-in-time e survivorship de um fornecedor candidato por mercado com amostras gratuitas; (2) arquivar os termos de uso vigentes de cada fonte escolhida; (3) submeter o posicionamento do produto (simulação/análise vs recomendação) a validação jurídica antes de qualquer exibição pública de dados.*
