# REAL DATA AUDIT — Dados reais vs. simulados — Palácio Quant AI

**Projeto:** Palácio Quant AI — Isaac Ariel / Palácio Digital (GitHub `zaacariel222`)
**Repositório auditado:** `zaacariel222/palacio-quant-ai`, público, `main` em `b1ca974` (13/12/2026)
**Data da auditoria:** 13/12/2026 — Fase 05
**Auditor:** QUANT RESEARCH LAB — auditoria estática
**Idioma:** pt-BR

## 0. Contexto e limites

- Branch `muse/quant-research-lab` **existe** desde 13/12/2026 (criada a partir de `main b1ca974`). Este documento é produzido **apenas em staging** (`~/workspace/quant-research-lab/`); **nenhum push** foi feito.
- **Método:** apenas análise estática por leitura de texto via API do GitHub (`get_file_contents`, ref `b1ca974`). **Nenhum código foi executado**, nenhum banco de dados foi lido, nenhuma chamada à Binance foi feita por este auditor, nenhum dado real foi descarregado.
- **Consequência:** tudo o que aqui se afirma sobre dados é sobre **o desenho do código** (o que o código faz quando corre), não sobre **os dados que efetivamente foram recolhidos** num ambiente em execução. Afirmar que "os dados estavam corretos em novembro" ou que "houve lacunas em dezembro" exigiria ler o cache (`market.db`) ou os registos de `sync` — **não verificado**.
- Frontend `zaacariel222/palacio-quant-ai-9174984f`: **não verificado** (API retornou 404 em 13/12/2026). Nada sobre dados exibidos no frontend é afirmado aqui.

### Arquivos lidos para esta auditoria

| Arquivo | Status |
|---|---|
| `src/palacio/data/binance.py` (197 linhas) | Lido |
| `src/palacio/data/validation.py` (68) | Lido |
| `src/palacio/data/intelligence.py` (147) | Lido |
| `src/palacio/data/stream.py` (101) | Lido |
| `src/palacio/data/__init__.py` | Lido — **vazio** (ficheiro vazio, SHA `e69de29…`), não é 404 |
| `src/palacio/store.py` (190) | Lido |
| `src/palacio/db.py` (155) | Lido |
| Apoio: `src/palacio/service.py`, `src/palacio/evaluation.py`, `src/palacio/simulation/broker.py`, `src/palacio/orchestrator/pipeline.py`, `config/risk_limits.yaml` | Lidos (ver `LOSS_INVESTIGATION.md` §1.4) |

Nenhum arquivo desta lista retornou 404.

---

## 1. Resumo executivo

1. **A fonte primária de dados de mercado é real e pública:** candles e preços vêm da **Binance pública, sem chaves** (`https://data-api.binance.vision`, REST + WebSocket `wss://data-stream.binance.vision`), com validação de integridade (`Candle.valid`), deteção de lacunas (`find_gaps`), contagem de rejeitados/duplicados (`SyncResult`) e um validador dedicado (`validate-binance`) que confronta relógio, histórico, preço corrente, livro e stream com a Binance real.
2. **Mas "real" não significa "completo" nem "atual" por defeito:** o `sync` só baixa candles **fechados**, o serviço só analisa um novo candle fechado por símbolo, e qualquer atraso acima de 2× o intervalo + 60 s suspende o ciclo. Ou seja, o sistema **prefere parar a operar com dados velhos** — o que protege contra trades com dados errados, mas produz WAIT / ausência de operação (ver `LOSS_INVESTIGATION.md` H1/H13).
3. **Há três categorias de dados que não devem ser confundidas:** (a) **dados reais** (Binance + fontes públicas gratuitas); (b) **dados simulados** (a carteira, as ordens e os fills — a corretora é simulada, sem corretora real); (c) **dados sintéticos** (`scripts/run_simulation.py` — passeio aleatório, declarado como não representativo do mercado). Misturar (b) ou (c) com (a) é o erro mais grave que esta auditoria pode prevenir.
4. **A maior lacuna de autenticidade não está na Binance — está nas fontes secundárias e na rastreabilidade:** notícias RSS, Fear & Greed, on-chain e macro vêm de fontes públicas gratuitas, sem autenticação, sem assinatura, e com TTL de 30 min / frescura até 24 h; o cache de candles regista `source` e `fetched_at`, mas **não regista hash nem assinatura** da resposta da Binance; e a decisão final regista evidências com `source` e `observed_at`, mas **não regista qual a fonte efetivamente usada** quando há *fallback* (stream vs. REST).

---

## 2. Mapa: o que é dado real, o que é simulado, o que é sintético

| Categoria | O quê | Fonte / ficheiro | Dinheiro real? |
|---|---|---|---|
| **Real — mercado** | Candles OHLCV (open/high/low/close/volume) por símbolo/intervalo | Binance REST `/api/v3/klines` via `data/binance.py::BinanceClient.klines` + `sync` | Não — são preços públicos |
| **Real — preço corrente** | Ticker (`/api/v3/ticker/price`) e miniTicker por WebSocket | `BinanceClient.price`, `data/stream.py::MarketStream` | Não |
| **Real — livro** | *Bids/asks* (`/api/v3/depth`) | `BinanceClient.depth`, usado por `service.py::_book` → `FLOW` | Não |
| **Real — relógio** | `serverTime` da Binance (`/api/v3/time`) | `BinanceClient.clock_skew` | Não |
| **Real — contexto** | Notícias RSS (CoinDesk, Cointelegraph, Fed), Fear & Greed (`alternative.me`), on-chain (`blockchain.info`), macro (BLS + Treasury FiscalData) | `data/intelligence.py` | Não |
| **Simulado — carteira/ordens** | Caixa, posições, custo médio, stop/take, ordens, fills, PnL realizado/não realizado | `simulation/broker.py` + `store.py` (`orders`/`fills`) | **Não — simulação (paper trading).** Docstring do broker: "Não há conexão com corretora real." `service.py::health`/`portfolio`: `"mode": "simulacao", "real_money": False` |
| **Sintético — demonstração** | Preços por passeio aleatório (`random.gauss(0.0003, 0.01)`, seed 7) | `scripts/run_simulation.py` | **Não — e declarado:** "Demonstração com dados SINTÉTICOS (passeio aleatório). Não representa o mercado." |
| **Derivado — indicadores/métricas** | SMA/EMA/RSI/ATR/MACD/Bollinger/ADX/VWAP, backtest, Monte Carlo, *scorecard* | `quant/*`, `backtest/engine.py`, `evaluation.py` | Não — cálculos sobre (a) ou (c) |

**Regra de leitura:** um número só é "dado real" se a sua linhagem terminar na Binance (ou numa fonte pública identificada) **e** tiver `source` + `observed_at`/`open_time` registados. Um fill, por mais preciso que seja o seu `realized_pnl`, é **simulado** — o preço veio da Binance, mas a execução não aconteceu numa corretora.

---

## 3. Fonte Binance pública — avaliação

### 3.1 O que o código faz bem

- **Sem chaves:** usa apenas endpoints públicos (`data-api.binance.vision` — o domínio de dados públicos da Binance, distinto da API de trading). Não há chaves de API, segredos ou credenciais no caminho de dados lido. **Nenhuma credencial foi exposta nesta auditoria.**
- **Domínio dedicado a dados:** `BASE_URL = "https://data-api.binance.vision"` (não `api.binance.com`). O WebSocket usa `wss://data-stream.binance.vision`. Isto é correto para dados de mercado e reduz o risco de confundir dados com trading.
- **Só candles fechados:** `sync` calcula `last_open = end_ms − step` e descarta candles em formação (`candle.open_time + step > end_ms`). O serviço (`service.py::_candles`) sincroniza 300 candles antes de analisar.
- **Validação de cada candle:** `Candle.valid(step)` exige preços finitos e > 0, volume finito e ≥ 0, `high ≥ max(preços)`, `low ≤ min(preços)` e `open_time % step == 0`. Candles inválidos são **rejeitados e contados** (`SyncResult.rejected`), não corrigidos silenciosamente.
- **Paginação com guarda:** `PAGE = 1000` (limite da Binance); se a paginação não avança (`following <= cursor`), levanta `MarketDataError("paginação sem avanço")` em vez de entrar em ciclo infinito.
- **Relógio:** `clock_skew()` mede relógio local menos o da corretora, descontando metade da ida-e-volta; o serviço recusa operar se `|skew| > 10 s`.

### 3.2 Rate limit e *backoff* — avaliação

- **Limite autoimposto:** `MAX_WEIGHT_PER_MINUTE = 4000`, "margem abaixo do limite publicado pela Binance". Quando o cabeçalho `x-mbx-used-weight-1m` atinge o limite, o cliente **dorme 60 s** (`_get`).
- **Retries:** 4 tentativas por defeito (`retries=4`), com *backoff* exponencial (`sleep(2**attempt)`) para erros de rede e 5xx; 429 respeita `Retry-After` (por defeito 60 s); **418 (IP banido) falha imediatamente, sem insistir** ("IP banido: insistir piora") — comportamento correto e testado (`tests/test_data_backtest.py::test_retries_then_fails_and_does_not_insist_on_ban`).
- **Limitação:** o controlo de peso é **reativo** (só verifica o cabeçalho *após* uma resposta 200) e **por processo** — dois processos a partilhar o mesmo IP somam o peso sem se coordenarem. **Não verificado** se houve 429/418 em produção — exigiria ler logs/`worker_errors`.
- **Risco residual:** se a Binance mudar o peso dos endpoints ou o limite publicado, o `MAX_WEIGHT_PER_MINUTE` fixo fica desatualizado sem aviso. Recomenda-se registar o peso usado por ciclo (o cabeçalho já é lido — falta persistir).

### 3.3 Símbolos e intervalos suportados

- `SYMBOLS = (BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT)` em `data/binance.py`, mas `config/risk_limits.yaml` só autoriza **BTCUSDT e ETHUSDT** (`allowed_symbols`). Ou seja, o coletor suporta 5 símbolos e o risco só deixa operar 2 — **não verificado** se os outros 3 são sincronizados sem uso (o serviço usa `PALACIO_SYMBOLS`, por defeito `BTCUSDT,ETHUSDT`, e valida `set(symbols) <= set(SYMBOLS)`).
- Intervalos: `1m, 5m, 15m, 1h, 4h, 1d`. O serviço usa por defeito `1h` e sincroniza 300 candles (300 h ≈ 12,5 dias em 1 h) — janela curta para indicadores que exigem 100–150 candles (SMA100, NEURAL com `MIN_CANDLES=150`): com 300 candles, a SMA100 tem apenas 200 pontos válidos e a NEURAL apenas 150 — **suficiente, mas sem margem** para *warm-up* + *walk-forward*.

---

## 4. Validação e autenticidade dos dados

### 4.1 Validação em camadas (o que existe)

| Camada | Onde | O que verifica |
|---|---|---|
| Candle individual | `Candle.valid(step)` | Finitude, positividade, `high/low` coerentes, alinhamento temporal |
| Sincronização | `sync` | Rejeitados, duplicados, lacunas (`find_gaps`), só fechados |
| Preço corrente vs. fecho | `validation.py::price` | `\|spot / last_close − 1\| < 10%` |
| Livro | `validation.py::book` | `bid < ask` (BTCUSDT) |
| Relógio | `validation.py::clock` | `\|skew\| ≤ 10 s` |
| Stream | `validation.py::stream` | Todos os símbolos com *tick* em 25 s |
| Salto anormal | `service.py::_candles` | `\|close / prev_close − 1\| > 25%` → `"salto anormal no último candle: dado sob suspeita"` |
| Cotação na decisão | `risk/engine.py` | Idade ≤ 60 s, não no futuro, desvio decisão/cotação ≤ 0,5%, volatilidade conhecida |
| Cotação na execução | `risk/verifier.py` | Idade ≤ 60 s, aprovação ≤ 5 s, *fingerprint* da decisão |
| Stream | `data/stream.py::parse_message` | JSON válido, preço finito e > 0, `E` (horário da corretora) |

### 4.2 Autenticidade — o que é garantido e o que não é

- **Garantido por desenho:** os dados vêm de `data-api.binance.vision` / `data-stream.binance.vision` por HTTPS (o `urllib` valida o certificado por defeito); a resposta é JSON da Binance; o `Candle` é validado antes de ser guardado.
- **Não garantido:** **não há verificação de assinatura nem de hash** da resposta da Binance — a autenticidade repousa no TLS e no domínio. Se o DNS / TLS for comprometido, o código não detetaria. Isto é o padrão para dados públicos, mas deve ser declarado: **a autenticidade é "TLS + domínio", não "assinatura criptográfica"**.
- **Fontes secundárias sem autenticação:** RSS (CoinDesk, Cointelegraph, Fed), `alternative.me`, `blockchain.info`, BLS e Treasury são HTTP(S) públicos sem chave nem assinatura. O código defende-se de outra forma: recusa XML com DTD (`parse_rss`: `<!DOCTYPE` / `<!ENTITY` → `SourceError`), limita a 3 MB (`MAX_BYTES`), trata o texto como **dado não confiável** ("nunca é instrução") e classifica por palavras inteiras (correção de `sec` em `second`, `eth` em `method`). **Não verificado** se alguma fonte foi comprometida ou serviu conteúdo errado — exigiria ler `intelligence.errors` e as manchetes registadas.
- **Rastreabilidade da fonte:** o cache regista `source` (o `base_url` do cliente) e `fetched_at` por candle — bom. Mas o `source` é o **domínio**, não o endpoint nem o *request-id*; e quando o preço vem do stream vs. do REST, a `Quote.source` distingue (`"binance websocket"` vs. `base_url`), mas **não verificado** se a ata preserva essa distinção por decisão (ver `LOSS_INVESTIGATION.md` H23(c)).

### 4.3 O validador (`validate-binance`) — o que ele prova

`src/palacio/data/validation.py::validate()` corre 5 famílias de verificações contra a Binance **real** (relógio, histórico por símbolo, preço, livro, stream) e devolve `{"ok": bool, "checks": […]}` com detalhe e duração por verificação. O histórico exige: `received ≥ candles−1`, **zero** rejeitados/duplicados/lacunas, e último candle fechado.

- **O que ele prova, se corrido:** que, naquele instante, a Binance responde, os dados são coerentes e o stream funciona.
- **O que ele não prova:** que os dados **foram** corretos durante um período passado, nem que o cache está íntegro — ele usa `CandleCache(":memory:")`, ou seja, **não valida o cache persistente** (`market.db`). A validação do cache teria de ser feita por leitura do `market.db` (ver `DATA_QUALITY.md`).
- **Não verificado:** se o validador foi corrido, quando, e com que resultado — **nenhum resultado de validação foi lido** nesta auditoria.

---

## 5. Dados ausentes, atrasados e duplicados

### 5.1 Ausentes (lacunas)

- **Deteção:** `find_gaps(candles, interval)` devolve os intervalos ausentes como `(primeiro_ms_faltante, último_ms_faltante)`; `sync` preenche lacunas do cache (`ranges` incluem `find_gaps(cached, interval)`) e devolve as lacunas restantes em `SyncResult.gaps`.
- **Comportamento:** uma lacuna **não** é preenchida com estimativa — o código não interpola, não estima, não simula ("Fonte fora do ar = sem dados daquela fonte, com o erro registrado. Nada é estimado nem simulado." — `intelligence.py`). A lacuna é **reportada** e o SENTINEL objeta ("lacunas nos candles", `analysts.py::sentinel`, sobre os últimos 200 candles).
- **Não verificado:** quantas lacunas existem no cache atual, nem se alguma lacuna coincidiu com uma decisão.

### 5.2 Atrasados

- Ver `LOSS_INVESTIGATION.md` H1/H14/H21. Resumo: cotação > 60 s → veto; candles > 2× step + 60 s → ciclo suspenso; stream sem mensagem há > 30 s → `healthy = False`; *tick* > 10 s → `None`. O atraso **não gera trade errado — gera ausência de trade**.
- **Ponto cego:** o atraso é medido contra o **relógio local** (`now − observed_at`). Se o relógio local estiver errado, a medição está errada — mitigado pelo *clock skew* (10 s), mas o *skew* só é verificado a cada 600 s (`service.py::_monitor`) ou no arranque.

### 5.3 Duplicados

- **Candles:** `PRIMARY KEY(symbol, interval, open_time)` + `ON CONFLICT … DO UPDATE` (o último *fetch* sobrescreve) + contagem de `duplicates` dentro da página em `sync` + teste dedicado (`tests/test_data_backtest.py`).
- **Ordens/fills:** ver `LOSS_INVESTIGATION.md` H3.
- **Ressalva:** o `ON CONFLICT … DO UPDATE` significa que um candle **pode ser reescrito** por um *fetch* posterior — se a Binance corrigir um candle (raro, mas possível em *klines*), o cache reflete a correção sem registo da versão anterior. Não há **histórico de versões** de candles. Para auditoria, isto é uma lacuna de rastreabilidade (ver `DATA_QUALITY.md` §5).

---

## 6. Qualidade dos indicadores (sobre dados reais)

- Os indicadores são **determinísticos e puros** (funções de listas de preços/volumes) — a sua qualidade depende **apenas** da qualidade dos candles de entrada. Não há fonte externa de indicadores.
- **Sensibilidade a dados em falta:** todos devolvem `None` quando faltam dados (SMA/EMA/RSI/ATR/MACD/Bollinger/ADX/VWAP) — o que propaga `missing` nos analistas em vez de número errado. Bom desenho.
- **Pontos de atenção:** (a) `volume_profile` usa o fecho como aproximação do preço de cada negócio; (b) o VWAP é de janela móvel (24 candles), não do dia — o nome pode induzir em erro quem espera o VWAP diário; (c) o ADX exige `2× period` candles (28 para o defeito de 14) — com 300 candles, está disponível, mas com janelas curtas pode ser `None` com frequência.
- **Não verificado:** se algum indicador foi calculado sobre candles com lacunas (o `find_gaps` é verificado pelo SENTINEL, mas os indicadores **não** verificam lacunas — uma série com um buraco é tratada como contínua, o que distorce SMA/EMA/RSI/ATR silenciosamente). Ver `DATA_QUALITY.md` §4.

---

## 7. Cache, rate limit e persistência

| Aspeto | Desenho lido | Avaliação |
|---|---|---|
| Cache de candles | Tabela `candles(symbol, interval, open_time, open, high, low, close, volume, source, fetched_at)`, PK tripla, `ON CONFLICT DO UPDATE` | Bom; sem TTL — um candle fechado é imutável por natureza, por isso a ausência de TTL é correta |
| Cache de inteligência | `Intelligence._cache`, TTL 1800 s; falha em cache por 90% do TTL | Adequado; falha em cache pode esconder recuperação rápida da fonte (27 min sem nova tentativa) |
| Stream | Sem cache persistente; `_ticks` em memória, `healthy` < 30 s, *tick* ≤ 10 s | Adequado para preço corrente; sem persistência, não há auditoria de *ticks* |
| Banco | SQLite (dev) ou PostgreSQL (servidor), `Database` único, `PRAGMA journal_mode=WAL` (SQLite), transações `BEGIN IMMEDIATE`, concessão `Lease` (TTL 30 s) | Bom; a concessão impede dois escritores da carteira |
| Auditoria | `store.py::log` — trilha encadeada por hash (`prev` + `hash` SHA-256), `verify_audit()` deteta edição/remoção no meio (não corte do final) | Bom; corte do final não é detetado — limitação declarada no docstring |
| Memória de agentes | `memory(agent, content, created_at)`, por agente + coletiva `_COLETIVA` | Isolada por agente; truncada a 3–10 registos por leitura |
| *Pruning* | `prune_events` só poda eventos de animação (50 000); auditoria, ordens e conversas ficam | Bom — a auditoria não é podada |

**Não verificado:** tamanho atual do cache, idade dos candles mais recentes, se o `market.db` e o `palacio.db` são o mesmo ficheiro ou ficheiros distintos em produção (`service.py` usa `data/palacio.db` e `data/market.db` por defeito, ou um único `DATABASE_URL` para ambos).

---

## 8. Lacunas e controlos recomendados

### Lacunas (por ordem de importância)

1. **Sem validação do cache persistente.** O validador usa `:memory:`; nada valida `market.db` em produção. Uma corrupção ou truncagem do cache passaria despercebida até ao próximo `sync` — e o `sync` só preenche lacunas que **deteta** por comparação de `open_time` (se o cache tiver candles errados mas contínuos, não há deteção).
2. **Indicadores não verificam lacunas.** Uma série com buraco é tratada como contínua (ver §6).
3. **Sem hash/assinatura da resposta da Binance.** Autenticidade = TLS + domínio (ver §4.2).
4. **Sem histórico de versões de candles.** Reescrita por `ON CONFLICT DO UPDATE` sem registo (ver §5.3).
5. **Sem registo do peso de rate limit usado.** O cabeçalho é lido mas não persistido (ver §3.2).
6. **Fontes secundárias sem *fallback* nem validação cruzada.** Se CoinDesk falhar, não há segunda fonte de notícias; se `alternative.me` falhar, PULSE fica sem dados; o Fear & Greed é um único número sem verificação cruzada.
7. **TTL de 30 min / frescura de 24 h para contexto** (H21) — uma manchete de há 23 h pode suportar uma decisão.
8. **Sem distinção persistida entre stream e REST por decisão** (H23(c)) — dificulta auditar *de onde* veio o preço que executou.
9. **Sem alerta de *staleness* do cache de inteligência.** A falha fica em cache 27 min sem nova tentativa e sem alerta — só `log.warning`.
10. **Janela de 300 candles é curta** para NEURAL (150) + *walk-forward* + aquecimento em simultâneo.

### Controlos recomendados (sem executar o backend)

1. **Validador do cache:** correr `validate` contra o `market.db` persistente (não `:memory:`) e registar `received/rejected/duplicates/gaps` por símbolo/intervalo, com *timestamp* — ver `DATA_QUALITY.md` §6.
2. **Guarda de lacunas nos indicadores:** antes de calcular qualquer indicador, verificar `find_gaps` na janela usada; se houver lacuna, devolver `None` / `missing` (como já se faz por falta de dados).
3. **Registo de linhagem por decisão:** gravar, na ata, `source` + `observed_at` da cotação usada **e** se veio de stream ou REST, e `fetched_at` dos candles usados.
4. **Hash da resposta:** registar o SHA-256 do corpo da resposta da Binance por *sync* (ou, no mínimo, o nº de candles + o `open_time` do primeiro/último) no registo de auditoria, para detetar reescritas.
5. **Versões de candles:** em vez de `DO UPDATE` silencioso, registar a reescrita (tabela de versões ou evento de auditoria) quando um candle já existente muda de valores.
6. **Segunda fonte de contexto:** pelo menos uma segunda fonte RSS e uma segunda fonte de sentimento, ou marcação explícita de "fonte única" na ata.
7. **Encurtar a frescura de notícias** para decisão (ex.: 6 h em vez de 24 h) ou ponderar por idade.
8. **Persistir o peso de rate limit** (`x-mbx-used-weight-1m`) por ciclo, com alerta a 80% do limite.
9. **Alargar a janela de candles** (ex.: 500–1000) ou separar *warm-up* de análise, para dar margem a NEURAL + *walk-forward*.
10. **Alerta de *staleness* de inteligência:** quando uma fonte fica em cache de falha, emitir evento `SYSTEM_HALTED`/`SENTINEL` (como já se faz para proteção sem cotação), não só `log.warning`.

---

## 9. Veredicto

| Dimensão | Veredicto |
|---|---|
| Fonte Binance (real, pública, sem chaves) | **Adequada** — desenho correto, validação em camadas, *backoff* correto |
| Validação / autenticidade | **Parcial** — validação de conteúdo forte; autenticidade = TLS+domínio, sem assinatura; validador não cobre o cache persistente |
| Dados ausentes / atrasados | **Adequado como desenho** — deteção e falha fechada; **não verificado** em produção |
| Duplicação | **Adequado** — PK + contagem + testes |
| Qualidade dos indicadores | **Parcial** — fórmulas corretas; sem guarda de lacunas; aproximações declaradas |
| Cache / rate limit | **Adequado** — com lacunas de observabilidade (peso, versões) |
| Fontes secundárias | **Frágil** — fonte única por tipo, TTL longo, sem validação cruzada |
| Real vs. simulado vs. sintético | **Claro no código, arriscado na leitura** — a distinção existe no código, mas nada impede que um número sintético ou simulado seja lido como real fora dele |

**Nenhum dado real foi afirmado como correto ou incorreto nesta auditoria — apenas o desenho que o produz.** A próxima etapa é a medição sobre o cache e os registos existentes (ver `DATA_QUALITY.md` §6).

---

*Fim de REAL_DATA_AUDIT.md — Fase 05. Nenhum código foi executado. Nenhuma chamada à Binance foi feita. Nenhum dado real foi descarregado.*
