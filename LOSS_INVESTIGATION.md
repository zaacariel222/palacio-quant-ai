# LOSS INVESTIGATION — Palácio Quant AI

**Projeto:** Palácio Quant AI — Isaac Ariel / Palácio Digital (GitHub `zaacariel222`)
**Repositório auditado:** `zaacariel222/palacio-quant-ai`, público, `main` em `b1ca974` (13/12/2026)
**Data da auditoria:** 13/12/2026 — Fase 05 (atualização; não reinicia o trabalho anterior)
**Auditor:** QUANT RESEARCH LAB — auditoria estática
**Idioma:** pt-BR

## 0. Atualização de contexto (Fase 05)

- A branch `muse/quant-research-lab` **AGORA EXISTE**, criada a partir de `main b1ca974` em 13/12/2026 (confirmado em `MEMORY.md` atualizado: ref `refs/heads/muse/quant-research-lab`, após aprovação do usuário).
- Este documento continua sendo produzido **apenas em staging**, em `~/workspace/quant-research-lab/`. **Nenhum push foi feito por este auditor e nenhuma branch foi criada por ele.**
- O frontend `zaacariel222/palacio-quant-ai-9174984f` continua **não verificado**: a tentativa de leitura via API do GitHub retornou `404 Not Found` em 13/12/2026. Portanto **nada neste documento afirma números do frontend**; qualquer número atribuído ao frontend é tratado como **não verificado**.

## 1. Método e limites — leia antes de usar qualquer conclusão

### 1.1 O que foi feito

- **Apenas análise estática por leitura de texto via API do GitHub**, com a ferramenta de leitura do conector GitHub (`get_file_contents`), no ref `b1ca974`.
- **Nada foi executado:** sem clone, sem `pip install`, sem `pytest`, sem Docker, sem scripts, sem hooks, sem `git` dentro de `~/workspace/palacio-quant-ai`.
- **Nenhum dado operacional foi lido:** não foram acessados banco de dados de produção/simulação, logs de execução, carteira real, fills reais, atas de reuniões (`meeting`) gravadas, nem o `scorecard` de um ambiente em execução. Não há, portanto, **nenhuma amostra de trades reais ou simulados em produção** nesta auditoria.
- **Nenhum resultado financeiro é afirmado.** Não há neste documento prejuízo numérico, win rate observado, retorno observado, número de trades em produção ou valor de carteira. Se um número aparecer, ele é **parâmetro de configuração ou constante do código** (ex.: `stop_loss_pct: 3`), e está identificado como tal — não como resultado.

### 1.2 O que isto pode e não pode concluir

| Pergunta | Resposta desta auditoria |
|---|---|
| O código tem mecanismos que *poderiam* causar prejuízo / WAIT excessivo? | Sim — identificáveis estaticamente, com grau de evidência por hipótese (§4–§5). |
| O sistema *de facto* perdeu dinheiro, e quanto? | **Não verificado.** Exigiria ler fills/atas/equity de um ambiente em execução — fora do escopo estático. |
| A causa raiz de um prejuízo específico é X? | **Não verificável estaticamente.** Só um teste com dados registrados (ou reprodução controlada em branch de pesquisa) poderia comprovar. Cada hipótese traz o teste que a comprovaria **sem executar o backend oficial** (§4–§5, coluna "Teste"). |
| O frontend mostra os mesmos números que o backend? | **Não verificado** (404 no repositório do frontend). |

### 1.3 Convenções de evidência

- **Evidência encontrada** — trecho de código/configuração lido que torna a hipótese plausível ou a sustenta diretamente.
- **Sem evidência** — o código lido não contém apoio para a hipótese (ou contém mecanismo contrário).
- **Não verificável (estaticamente)** — a hipótese depende de dados de execução (fills, atas, latência real, preços reais) que não foram lidos; só pode ser decidida com registros.
- **Parcial** — há apoio para parte da hipótese, mas não para a conclusão completa.

### 1.4 Arquivos lidos (todos via API, ref `b1ca974`)

Nenhum arquivo da lista solicitada retornou 404. `src/palacio/data/__init__.py` existe, mas está **vazio** (SHA `e69de29…`, ficheiro vazio) — não é 404, é um pacote sem conteúdo.

| Arquivo | Status | Papel na investigação |
|---|---|---|
| `src/palacio/simulation/broker.py` (257 linhas) | Lido | Corretora simulada, execução, stop/take, reconciliação, deduplicação |
| `src/palacio/backtest/engine.py` (158) | Lido | Backtest long-only, custos, latência, `walk_forward` |
| `src/palacio/quant/indicators.py` (140) | Lido | SMA, EMA, RSI, ATR, MACD, Bollinger, OBV, VWAP, ADX, Fibonacci, volume profile |
| `src/palacio/quant/monte_carlo.py` (69) | Lido | Bootstrap em blocos, cenários de preço |
| `src/palacio/quant/neural.py` (43) | Lido | Regressão logística de referência |
| `src/palacio/risk/engine.py` (137) | Lido | Motor de risco, falha fechada, todos os vetos |
| `src/palacio/risk/limits.py` (28) | Lido | Esquema imutável dos limites |
| `src/palacio/risk/verifier.py` (51) | Lido | Segunda barreira independente |
| `src/palacio/evaluation.py` (98) | Lido | Julgamento de sinais (horizonte 24 candles), `scorecard`, `window_report` |
| `src/palacio/service.py` (473) | Lido | Serviço contínuo, coleta, proteção, concessão de carteira |
| `src/palacio/orchestrator/cycle.py` (109) | Lido | Ciclo mínimo determinístico (ATLAS, TREND, CHALLENGER, MAGNUS) |
| `src/palacio/orchestrator/pipeline.py` (293) | Lido | Pipeline dos 24 agentes, conselho, MAGNUS, `rules_fallback` |
| `src/palacio/orchestrator/analysts.py` (282) | Lido (apoio) | 16 analistas de cálculo + ORACLE/PULSE por regras |
| `src/palacio/agents/registry.py` (70) | Lido (apoio) | 24 agentes, 6 com IA, resto cálculo/regras |
| `config/risk_limits.yaml` (16) | Lido | Limites do proprietário |
| `config/models.yaml` (23) | Lido | Rotas de IA, orçamentos de tokens/custo |
| `scripts/run_simulation.py` (53) | Lido | Demonstração com dados sintéticos |
| `tests/test_data_backtest.py` (116) | Lido | Testes de sync, backtest, walk-forward, Monte Carlo |
| `tests/test_risk.py` (94) | Lido | Testes de vetos de risco, duplicata, HALT |
| `src/palacio/data/binance.py` (197) | Lido | Cliente Binance, cache, `sync`, `find_gaps` |
| `src/palacio/data/validation.py` (68) | Lido | Validação contra Binance real |
| `src/palacio/data/intelligence.py` (147) | Lido | RSS, Fear & Greed, on-chain, macro |
| `src/palacio/data/stream.py` (101) | Lido | WebSocket Binance |
| `src/palacio/store.py` (190) | Lido | Persistência, auditoria encadeada, ordens/fills |
| `src/palacio/db.py` (155) | Lido | SQLite/PostgreSQL, concessão (`Lease`) |

> Leitura complementar: `src/palacio/data/__init__.py` — vazio (ver §1.4). Nenhum outro arquivo foi lido; nada além da lista acima sustenta este documento.

### 1.5 Três planos que não devem ser confundidos

Esta distinção é a fonte mais comum de leitura errada dos números do projeto. Ela é repetida aqui porque quase todas as hipóteses dependem dela:

1. **Operações registradas (simulação):** ordens/fills gravados por `SimulatedBroker` + `Store` (`orders`/`fills`, `realized_pnl`, `fee`, `slippage`). São o único "resultado" com lastro em execução. **Não foram lidos nesta auditoria** (não há acesso ao banco em execução) — portanto **não verificado** se houve prejuízo, quantas operações ocorreram ou qual foi o PnL.
2. **Backtests:** `run_backtest` / `walk_forward` sobre candles históricos (Binance ou sintéticos). São experimentos *offline*, com custos modelados (§4, H5/H19). Não são operações.
3. **Números demonstrativos do frontend:** qualquer valor exibido por interface web, painel 3D ou demonstração. **Não verificados** (repositório do frontend com 404). Em particular, `scripts/run_simulation.py` declara-se explicitamente *"Demonstração com dados SINTÉTICOS (passeio aleatório). Não representa o mercado"* e imprime *"DADOS SINTÉTICOS - não é resultado de mercado"*. **Nenhum número desse script é resultado de mercado.**

Regra aplicada em todo o documento: um número só é citado como "resultado" se vier de (1) com fonte identificada; como isso não ocorreu, **não há números de resultado neste documento**.

---

## 2. Como o sistema decide — o mapa mínimo necessário

Sem este mapa, as hipóteses parecem abstratas. O resumo abaixo é só o que o código lido mostra:

**Dois caminhos de decisão coexistem:**

- **Ciclo mínimo (`orchestrator/cycle.py`):** só ATLAS, TREND, CHALLENGER e MAGNUS (o próprio docstring: *"Participam apenas ATLAS, TREND, CHALLENGER e MAGNUS. Os demais agentes estão configurados, mas não implementados, e por isso não aparecem na ata."*). Regra de compra: `TREND = BUY` (SMA10 > SMA30) **e** zero objeções do CHALLENGER. Objeções: preço abaixo da SMA100, ou volume do último candle abaixo da média de 20. Sem posição e sem BUY válido → `WAIT` ("evidência insuficiente ou contestada"). Com posição: `HOLD`, salvo `TREND = SELL` → `CLOSE`.
- **Pipeline completo (`orchestrator/pipeline.py`):** 16 analistas de cálculo (`ANALYSTS` em `analysts.py`) em paralelo + ORACLE/PULSE (externos) → SUPERVISOR → CHALLENGER → STRATEGIST → MAGNUS → risco → execução → AUDITOR. Só 6 agentes podem usar IA (`registry.py`: `AI_AGENTS = ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS`); os outros 18 são cálculo, estatística ou regras. **Sem IA conectada, o MAGNUS decide WAIT** (docstring do pipeline). O `rules_fallback` (opcional, `PALACIO_RULES_FALLBACK=1`) permite que CHALLENGER e MAGNUS decidam por regras, identificados como modo `"regras"` nas atas.

**Travas de código sobre a decisão da IA** (`pipeline.py`, `decide`): BUY com posição → HOLD; SELL/CLOSE sem posição → WAIT; BUY bloqueado se CHALLENGER com `status != "ok"` ou SENTINEL com objeções ("compra sem contestação válida ou com falha de dados").

**Execução (`simulation/broker.py`):** corretora **simulada**, sem conexão com corretora real (docstring). Ordem: deduplicação → motor de risco → projeção da carteira → verificação independente (`verifier.py`) → gravação atómica (ordem + fill + carteira) → só então memória. Preço de execução: cotação ± slippage (0,05% por defeito) + taxa 0,1%. Stop-loss 3% e take-profit 6% sobre o custo médio, verificados por `protect()` numa thread própria (`service.py`, a cada `PALACIO_MONITOR_SECONDS`, por defeito 5 s).

**Risco (`risk/engine.py` + `config/risk_limits.yaml`):** falha fechada — falta um dado necessário → recusa. Limites (valores iniciais, "revise antes de qualquer evolução"): só BTCUSDT e ETHUSDT; máx. 10% por ativo, 30% exposição total, 3 posições abertas; perda diária 3%, drawdown 10%, 3 perdas consecutivas → *cooldown* 240 min; mín. 300 s entre compras do mesmo ativo; volatilidade (ATR/preço) máx. 8%; cotação com no máximo 60 s; desvio preço da decisão vs. cotação máx. 0,5%; decisão expira (60 s no ciclo, 180 s no pipeline); aprovação do verificador expira em 5 s.

**Tamanho da ordem:** metade do limite por ativo — `budget = cash × max_position_fraction / 2` (5% do caixa por compra, com `max_position_pct = 10`). Ou seja, mesmo quando compra, a exposição é deliberadamente conservadora.

---

## 3. Resumo executivo

1. **Não há evidência estática de um prejuízo observado** — porque não há dados de execução lidos. O que há é um conjunto de **mecanismos que empurram o sistema para WAIT e para saídas rápidas**, e um conjunto de **riscos de medição** que podem fazer um backtest parecer melhor (ou pior) do que a simulação.
2. **O excesso de WAIT tem explicação estrutural, não misteriosa:** no pipeline sem IA, MAGNUS decide WAIT por defeito; no ciclo mínimo, basta uma objeção (SMA100 ou volume) para bloquear a compra; no risco, qualquer cotação com mais de 60 s, volatilidade desconhecida ou acima de 8%, ou decisão expirada veta a ordem. São pelo menos **três camadas independentes de veto**, cada uma com falha fechada.
3. **O desenho de custos é assimétrico entre simulação e backtest** e pode gerar divergência simulado-vs-backtest mesmo sem erro: a simulação cobra taxa + slippage fixos (0,1% + 0,05%) e usa preço de mercado ± slippage; o backtest cobra taxa + slippage + metade do spread (0,1% + 0,05% + 0,01%) e executa na abertura do candle seguinte, com teto de 1% do volume. **Não verificado** qual dos dois está mais próximo de um custo real — nenhum dos dois foi calibrado contra execução real (não há corretora real).
4. **A maior fragilidade de medição é o julgamento de sinais:** `evaluation.py` julga um sinal apenas 24 candles depois, com mínimo de 30 sinais julgados para ser "conclusivo", e o `scorecard` declara *"Retorno bruto, sem custos"*. Com poucos sinais (o que o excesso de WAIT produz), **não há base para afirmar vantagem estatística — nem a favor nem contra**.
5. **Nenhuma hipótese de erro matemático grave foi confirmada** nos indicadores lidos (SMA/EMA/RSI/ATR seguem as fórmulas clássicas; o RSI/ATR usam suavização de Wilder). As fragilidades matemáticas reais são de **desenho** (amostras pequenas, bootstrap que supõe estacionariedade, logística sem calibração), não de erro de fórmula — ver H9, H11, H12.

> Conclusão prática: antes de procurar "o agente que erra", o laboratório deve primeiro **medir** — ler fills/atas/equity de um período (ver §7, "Teste" de cada hipótese) e separar WAIT legítimo (proteção) de WAIT por falha de dados ou por desenho. Sem essa medição, qualquer atribuição de causa é especulação.

---

## 4. Hipóteses originais (H1–H13) — evidência e teste

Cada hipótese tem: **veredicto** (Evidência / Parcial / Sem evidência / Não verificável), **evidência encontrada** (com ficheiro e linha lógica), e **teste que a comprovaria sem executar o backend** — isto é, um teste desenhado para ser executado apenas sobre **registros já gravados** (fills, atas, eventos de auditoria), **código lido estaticamente**, ou **reprodução isolada em branch de pesquisa com dados históricos já em cache**, nunca rodando o serviço oficial nem operando dinheiro real. Nenhum teste abaixo foi executado nesta auditoria.

### H1 — Dados desatualizados / atrasados

- **Veredicto: Evidência encontrada (mecanismo) + Não verificável (ocorrência).**
- **Evidência:** o sistema foi desenhado *contra* dados atrasados, o que mostra que o risco era conhecido: `risk/engine.py` recusa cotação com idade `> max_data_age_seconds` (60 s) ou no futuro (`< -5 s`); `service.py::_candles` levanta `"candles atrasados"` se o último candle tem mais de `2 × step + 60 s`; `service.py::_price` recusa operar se o relógio local diverge mais de 10 s da corretora (`MAX_CLOCK_SKEW`); `data/stream.py::tick` só devolve preço se `healthy` (mensagem há < 30 s) e com idade ≤ 10 s; `data/binance.py::sync` só baixa candles fechados. Ou seja, dado atrasado **não gera trade errado — gera recusa / WAIT / ciclo suspenso** (`service.py::run_once` isola a falha por símbolo e regista `cycle_error`).
- **Implicação:** se houve atraso real, o sintoma esperado é **WAIT / ausência de ciclos**, não prejuízo por trade com preço velho. Prejuízo por dado atrasado exigiria que a cotação passasse nos controlos e ainda assim estivesse errada — o que o código tenta impedir, mas não pode garantir (ex.: preço "recente" mas de fonte errada — ver H1b em `REAL_DATA_AUDIT.md`).
- **Teste:** ler `worker_errors` / eventos `cycle_error` e `SYSTEM_HALTED` do `Store` de um período, contar ciclos suspensos por `"candles atrasados"` / `"cotação desatualizada"`, e cruzar com `fetched_at` dos candles em cache e com `clock_skew_seconds` de `health()`. Se os atrasos concentram-se em janelas sem trades, H1 explica WAIT, não prejuízo.

### H2 — Indicadores incorretos

- **Veredicto: Sem evidência de erro de fórmula; Parcial para fragilidade de desenho.**
- **Evidência:** `quant/indicators.py` implementa SMA (média dos últimos `period`), EMA (semente = SMA dos primeiros `period`, `alpha = 2/(period+1)`), RSI e ATR com suavização de Wilder, MACD (EMA 12/26, sinal 9), Bollinger (desvio-padrão amostral, `period-1`), OBV, VWAP (janela móvel de 24), ADX e Fibonacci — todas fórmulas clássicas, com `None` quando faltam dados (falha fechada, não número inventado). `tests/test_data_backtest.py` testa que o backtest nunca vê o futuro e que alterar preços futuros não muda a equity passada.
- **Ressalvas de desenho (não erro de fórmula):** (a) `volume_profile` aproxima o perfil pelo **preço de fechamento**, não pelo preço real de cada negócio — é uma aproximação declarada no docstring; (b) `macd` alinha as séries EMA por *slicing* (`a[slow-fast:]`) — correto se as sementes coincidirem, mas é um ponto que um teste unitário dedicado deveria cobrir; (c) `adx` exige `len(closes) >= 2*period` e devolve `None` caso contrário — comportamento conservador, que gera `missing` nos analistas, não número errado.
- **Teste:** teste unitário estático (em branch de pesquisa, sem rodar o serviço) comparando SMA/EMA/RSI/ATR/MACD/Bollinger contra valores de referência calculados à mão / por biblioteca de referência, sobre uma série fixa de candles já em cache; e verificação de que nenhum analista usa um indicador sem checar `None` (auditoria de chamadas — ver `analysts.py`: `trend`, `vision` e `volume` checam; confirmar para os restantes por leitura).

### H3 — Duplicação (de ordens / de dados)

- **Veredicto: Evidência de proteção forte; Sem evidência de duplicação no código lido.**
- **Evidência:** três camadas: (1) `store.py::is_duplicate` — recusa se `decision_id` ou `dedupe_key` já executada; `orders.dedupe_key` é `UNIQUE`; (2) `broker.py::execute` verifica duplicata **antes** do risco; (3) `pipeline.py` gera `dedupe_key = f"{symbol}:{interval}:{open_time}:{action}"` por candle — a mesma decisão não pode executar duas vezes no mesmo candle; (4) `service.py::_analyse` marca `last:{symbol}:{interval} = open_time` do último candle **antes** de orquestrar ("se o ciclo falhar no meio, o candle não é operado duas vezes"); (5) `data/binance.py::sync` conta `duplicates` dentro da página e usa `PRIMARY KEY(symbol, interval, open_time)` + `ON CONFLICT … DO UPDATE` no cache. `tests/test_risk.py::test_duplicate_is_not_executed_twice` cobre a duplicata de ordem.
- **Ressalva:** `is_duplicate` só consulta ordens com `status='executada'`; uma ordem recusada não bloqueia nova tentativa (intencional — ver `add_order`: "Só ordens executadas reservam a chave"). Duplicação por **dois processos** é impedida pela concessão (`Lease`, `db.py`) + `guard` no broker (`LeaseLost` se outro processo assumiu). **Não verificado** se, na prática, houve fills duplicados — exigiria ler a tabela `fills` (`decision_id UNIQUE` deveria impedir, mas um `INSERT` falhado deixaria rasto em log).
- **Teste:** ler `fills` e `orders` de um período e contar `decision_id` / `dedupe_key` repetidos e `fills` sem `order` correspondente (e vice-versa); ler `broker.reconcile()` — qualquer divergência entre carteira e fills já faz o sistema parar (`halt`) e registar `reconciliation_failed`.

### H4 — Agentes redundantes / duplicados

- **Veredicto: Evidência encontrada (redundância de desenho) — mas redundância ≠ prejuízo.**
- **Evidência:** há sobreposição real de sinais: TREND (SMA10/30) é calculado **duas vezes** — em `cycle.py` e em `analysts.py::trend` (com ADX adicional no segundo); ATLAS calcula ATR e variação em 24 candles, e o mesmo ATR é recalculado em `service.py::_quote` e em `cycle.py`; CHRONOS e MULTIVERSE rodam o **mesmo** `run_backtest(sma_cross(10,30))` sobre os mesmos candles; SMA10/30/100 aparecem em ciclo, analistas e backtest. No pipeline, 16 analistas + 3 conselheiros + MAGNUS leem os mesmos candles e produzem relatórios que o MAGNUS resume — ou seja, a decisão final depende de poucas fontes efetivas (tendência + volume + risco), apesar de 24 nomes.
- **Contraponto:** a redundância aqui é de *leitura*, não de *execução*: só MAGNUS decide, e só uma ordem por candle pode executar (H3). Redundância de analistas não duplica trades; pode apenas **diluir ou contradizer** o sinal (ver §6, "Contradições") e custar tokens/latência de IA.
- **Teste:** matriz agente × indicador/fonte (leitura estática de `analysts.py` + `pipeline.py::HIERARCHY`): listar, para cada analista, que indicador usa e que sinal emite; medir, sobre atas gravadas, a correlação entre os sinais de TREND (ciclo) vs. TREND (analista) vs. CHRONOS — se divergem frequentemente, a redundância é também inconsistência.

### H5 — Falhas de comunicação entre agentes / etapas

- **Veredicto: Evidência de mitigação forte; Parcial para falhas silenciosas.**
- **Evidência:** o pipeline foi desenhado para isolar falhas: `_safe` envolve cada analista — exceção vira `missing` + log `agent_error`, sem derrubar o ciclo; `_ai` converte falha de IA em relatório de erro; `record` conta relatórios `status != "ok"` e o AUDITOR regista "sem contribuição: …". A hierarquia é explícita (`HIERARCHY`, `hierarchy_messages` regista quem entregou a quem, para auditoria). `store.py::remember/recall` isola a memória por agente (cada agente só recebe a própria) + memória coletiva `_COLETIVA` com os últimos 3 registos.
- **Fragilidades:** (a) um analista que falha **silenciosamente** (devolve `missing`) não impede a decisão — o MAGNUS decide com os restantes, sem que a ata marque a ausência como veto (salvo SENTINEL/CHALLENGER); (b) `pipeline.py::_tracked` marca como `idle` (nem anuncia início) agentes de IA desconectados sem `rules_fallback` — a ausência pode passar despercebida na interface; (c) a memória coletiva é truncada a 3 entradas e a 400–500 caracteres por registo — contexto relevante pode ser perdido entre ciclos.
- **Teste:** sobre atas gravadas, contar por ciclo quantos relatórios têm `status != "ok"` / `"sem_dados"` / `"desconectado"` e se a decisão foi BUY/WAIT nesses ciclos; verificar se algum BUY ocorreu com mais de metade dos analistas ausentes.

### H6 — Estratégias inadequadas (ao regime / ao ativo)

- **Veredicto: Evidência encontrada (estratégia única e estreita).**
- **Evidência:** a única estratégia de entrada efetiva, nos dois caminhos, é **cruzamento de médias móveis** (SMA10 > SMA30, confirmada por SMA100 e volume). `backtest/engine.py::STRATEGIES` só oferece `sma_cross`, `rsi_reversion` e `buy_and_hold`. Não há estratégia distinta por regime (tendência vs. *range*), por volatilidade, nem por ativo — BTCUSDT e ETHUSDT usam os mesmos parâmetros e os mesmos limites. `analysts.py::einstein` testa a significância do retorno médio e devolve "não significativo" quando `|t| < 1,96`, mas **o seu veredicto não veta a compra** — é apenas texto no relatório. `chronos` usa o backtest *in-sample* da mesma SMA10/30 e marca a incerteza ("dentro da amostra; não prevê o futuro"), mas também não veta.
- **Implicação:** em mercado lateral (*range*), SMA10/30 gera sinais que se invertem com frequência (whipsaw) — e cada inversão, se executada, paga taxa + slippage (H19) e pode bater no stop de 3% (H15). **Não verificado** que isso tenha ocorrido — exigiria classificar os períodos de operação por regime e contar trades por regime.
- **Teste:** *walk-forward* já existente (`walk_forward` em `backtest/engine.py`) sobre candles históricos em cache, por regime (classificar janelas por ADX / volatilidade); comparar retorno, nº de trades e drawdown da SMA10/30 em tendência vs. *range*. Se o retorno em *range* é sistematicamente negativo após custos, H6 é suportada.

### H7 — Custos operacionais (taxas, slippage, spread, IA)

- **Veredicto: Evidência encontrada (custos modelados, mas não calibrados).**
- **Evidência:** simulação cobra **0,1% de taxa + 0,05% de slippage** por execução (`broker.py`, defeito), sempre contra o operador (compra acima da cotação, venda abaixo). Backtest cobra **0,1% + 0,05% + 0,01% (metade do spread de 0,02%)** por lado, mais teto de 1% do volume (`Costs`). `evaluation.py::window_report` soma `fees` e `slippage` separadamente — bom desenho. Custo de IA: `config/models.yaml` fixa orçamento diário de **US$ 2,00** e **700.000 tokens/dia**, com preços por modelo; sem `PALACIO_AI_MAX_DAILY_USD` e autorização, "nada pago roda". `service.py::wallet` soma `ai_cost_usd` a partir de `ai_calls`.
- **Limite:** nenhum custo foi calibrado contra execução real — não há corretora real. O slippage fixo de 0,05% ignora tamanho da ordem, *spread* real e volatilidade no momento. O `realized_pnl` do broker é calculado sobre o preço *com* slippage e taxa (`_project`: `avg_cost` inclui `total = qty × price + fee`), o que é correto, mas o **stop de 3% é sobre o custo médio com taxas** — ou seja, o preço precisa cair 3% *além* dos custos já pagos para disparar (ver H15).
- **Teste:** sobre fills gravados, somar `fee + slippage` e dividir pelo `realized_pnl` bruto e pelo nº de trades: se os custos consomem a maior parte do lucro bruto (ou transformam lucro bruto em prejuízo líquido), H7 é a causa dominante. Comparar ainda o custo por trade na simulação vs. no backtest para o mesmo período.

### H8 — Problemas matemáticos (fórmulas, arredondamento, precisão)

- **Veredicto: Sem evidência de erro grave; Parcial para armadilhas de precisão.**
- **Evidência a favor da correção:** uso de `Decimal` em carteira, preços e PnL (`broker.py`, `risk/engine.py`); `reconcile()` tolera apenas `0,000001` de diferença no caixa; `verifier.py` tolera `0,00000001`; `evaluation.py` e `backtest/engine.py` usam `float` apenas para métricas agregadas (Sharpe, drawdown), não para dinheiro. Indicadores usam as fórmulas clássicas (H2).
- **Armadilhas identificadas por leitura:** (a) `broker.py::mark` e `service.py::wallet` misturam `Decimal` e `float` em métricas de leitura (`float(p["avg_cost"][s])`) — aceitável para exibição, perigoso se reutilizado para decidir; (b) `cycle.py` arredonda o preço para 2 casas (`round(closes[-1], 2)`) antes de criar a `Quote` — para BTC/ETH é irrelevante, mas é uma perda de precisão por desenho; (c) `backtest/engine.py::_metrics` calcula Sharpe com `mean/std × yearly` onde `yearly = sqrt(365×86400000 / INTERVAL_MS)` — correto para anualizar, mas o Sharpe de retornos por candle com `std = 0` devolve `None` (não zero) — quem lê `None` como 0 erra; (d) `monte_carlo` e `market_scenarios` usam `np.percentile` sobre amostras — correto, mas ver H11.
- **Teste:** teste de reconciliação (`reconcile()`) sobre fills gravados + teste de invariância: reexecutar a leitura de `wallet()` sobre os mesmos fills e verificar que `total_pnl == equity − initial` e que `realized + unrealized + fees + slippage` fecham (sem executar o serviço).

### H9 — Erros de interpretação (do que os dados / agentes dizem)

- **Veredicto: Evidência encontrada (vários pontos de interpretação frágil).**
- **Evidência:** (a) ORACLE por regras (`analysts.py::oracle`) é **triagem por palavras-chave** sobre manchetes RSS ("triagem por palavras-chave, sem interpretação de conteúdo") — uma manchete com "SEC" pode ser regulação, processo ou mera menção; (b) PULSE resume-se a **um único número** (Fear & Greed, `alternative.me`) — "um único índice agregado; redes sociais não são lidas"; (c) LEVIATHAN/MACRO dependem de fontes públicas gratuitas e devolvem `None` quando indisponíveis — a ausência é registada, mas o MAGNUS decide sem elas; (d) `evaluation.py` julga sinais BUY como corretos se o preço subir em 24 candles — um sinal pode ser "correto" por sorte de mercado e "errado" por ruído, sem distinguir; (e) a origem dos dados foi corrigida no código (`origin_of`: o original "marcava notícias simuladas como Binance") — sinal de que houve erro de rotulagem no passado, já corrigido estaticamente.
- **Teste:** auditoria de atas: para cada decisão BUY, listar que evidências (`Kind.FACT` vs. `HYPOTHESIS` vs. `PREDICTION`) a suportavam e se alguma evidência era de fonte externa com mais de 24 h (RSS) ou de índice agregado; verificar se decisões com evidência fraca tiveram pior resultado posterior (horizonte 24 candles, ver §7).

### H10 — Falhas no cálculo de rentabilidade

- **Veredicto: Parcial — cálculo correto no essencial, com duas armadilhas de leitura.**
- **Evidência a favor:** `broker.py::_project` calcula `realized_pnl = proceeds − qty × avg_cost` (com taxas incluídas no custo médio e no *proceeds* líquido de taxa); `evaluation.py::window_report` separa `realized_pnl`, `fees`, `slippage`, `gross_profit/loss`, `profit_factor`, `win_rate`, `expectancy`, `net_return_pct` (sobre equity registada) e `buy_and_hold_pct` por ativo — desenho correto. `backtest/engine.py::_metrics` calcula `net_profit`, `return_pct`, `buy_hold_return_pct` (este último **com** custos), Sharpe, Sortino, profit factor, win rate e expectancy.
- **Armadilhas:** (a) `scorecard` declara *"Retorno bruto, sem custos"* — quem ler `average_return_pct` do `scorecard` como rentabilidade líquida **sobrestima** o resultado; (b) `window_report::net_return_pct` usa `equity[-1]/equity[0] − 1` sobre eventos de equity **registados** — se houver poucos eventos (poucos ciclos com marcação), o retorno é medido sobre uma janela truncada; (c) `evaluation.py::window_report` calcula `drawdown` sobre a série de equity **na ordem inversa** (`reversed(store.events(...))` → depois itera como se fosse cronológica — verificar por leitura: `equity = [float(e["equity"]) for e in reversed(...)]` devolve a série do mais antigo para o mais recente, o que está correto se `events()` devolve do mais novo para o mais antigo; é um ponto que merece um teste unitário dedicado, porque uma inversão aqui inverteria o drawdown); (d) `service.py::wallet` calcula `unrealized_pnl` com `marks` (último preço marcado) — se a marca está desatualizada, o PnL não realizado está errado sem aviso.
- **Teste:** reconciliação independente: a partir dos fills gravados (fonte única), recalcular `realized_pnl`, `fees`, `slippage` e `total_pnl` com um script de pesquisa (não o backend) e comparar com `wallet()` / `window_report()`; qualquer divergência confirma H10.

### H11 — Ausência de vantagem estatística (edge)

- **Veredicto: Evidência de que o sistema *sabe* que não provou edge; Não verificável se há edge.**
- **Evidência:** o próprio código impõe o ónus da prova: `evaluation.py` exige `MIN_SAMPLES = 30` sinais julgados para "conclusivo" e avisa que com menos "o acerto não é conclusivo"; `analysts.py::einstein` aplica teste-t e diz "não significativo" se `|t| < 1,96` (supondo independência — suposição que o próprio texto marca); `neural.py` compara a acurácia do modelo com a **baseline da maioria** (`majority_baseline_accuracy`) e o analista NEURAL marca "não supera a referência; não usar" quando não há vantagem; `monte_carlo.py` declara nas `assumptions`: "supõe que o futuro se parece com a amostra; não cria choques inéditos" e `market_scenarios`: "ignora dependência temporal e mudança de regime".
- **Implicação:** com excesso de WAIT, o nº de sinais julgados cresce devagar — o sistema pode operar meses sem atingir 30 sinais julgados por agente, permanecendo formalmente "inconclusivo". **Não ter provado edge não é provar que não há edge** — é ausência de evidência, nos dois sentidos.
- **Teste:** `scorecard` sobre o `Store` de um período: por agente, `signals`, `judged`, `accuracy_pct`, `average_return_pct` e `conclusive`. Se `judged < 30` para todos os agentes, a conclusão é "inconclusivo por falta de amostra", não "sem edge". Se `judged ≥ 30` e `accuracy ≈ 50%` com `average_return ≈ 0` após custos, H11 é suportada.

### H12 — Sobreajuste (overfitting)

- **Veredicto: Parcial — há defesas, mas a defesa principal depende de uso correto.**
- **Evidência a favor das defesas:** `backtest/engine.py::walk_forward` escolhe parâmetros **só no treino** e avalia no bloco seguinte; `neural.py` normaliza **só com o treino** ("sem vazamento") e prevê o candle seguinte; `tests/test_data_backtest.py::test_walk_forward_chooses_parameters_from_train_only` verifica que alterar o futuro não muda os parâmetros escolhidos; `monte_carlo.py` exige no mínimo 10 operações.
- **Fragilidades:** (a) os parâmetros em produção são **fixos** (SMA 10/30/100, RSI 14, ATR 14) — não há registo estático de *como* foram escolhidos (se foram escolhidos por *walk-forward* ou por convenção, **não verificado**); (b) `chronos` e `multiverse` avaliam a **mesma** SMA10/30 *in-sample* sobre a janela corrente — o relatório marca "dentro da amostra; não prevê o futuro", mas o número (retorno *in-sample*) é exibido ao MAGNUS como evidência; (c) `backtest/engine.py::run_backtest` aceita `start` arbitrário — um `start` mal escolhido pode excluir o período de aquecimento e contaminar a métrica; (d) o grid de `walk_forward` nos testes é de apenas 2 parametrizações — não é evidência de robustez do grid usado em pesquisa real.
- **Teste:** *walk-forward* com grid alargado (em branch de pesquisa, sobre candles históricos em cache) e comparação treino vs. teste: se o retorno no teste cai sistematicamente para perto de zero / negativo enquanto o treino é positivo, H12 é suportada. Repetir com janelas e ativos diferentes.

### H13 — Excesso de WAIT por filtros de risco conservadores

- **Veredicto: Evidência encontrada — a hipótese mais suportada estaticamente.**
- **Evidência:** a cascata de vetos é longa e cada veto é falha fechada. Para uma compra executar, **todas** têm de passar: (1) MAGNUS não decidir WAIT (sem IA → WAIT por defeito; com `rules_fallback`, TREND=BUY + zero objeções); (2) CHALLENGER `status == "ok"` e SENTINEL sem objeções (pipeline); (3) cotação com ≤ 60 s e volatilidade conhecida e ≤ 8%; (4) desvio decisão/cotação ≤ 0,5%; (5) decisão dentro da validade (60 s ciclo / 180 s pipeline) **e** aprovação do verificador dentro de 5 s; (6) saldo, exposição por ativo (10%) e total (30%), máx. 3 posições; (7) perda diária < 3%, drawdown < 10%, sem *circuit breaker* (3 perdas + 240 min), ≥ 300 s desde a última compra do ativo; (8) quantidade > 0 após `budget = cash × 5% / price` arredondado para baixo a 6 casas. Basta **um** falhar para a ordem ser recusada — e a recusa é registada como `risk_reasons`, não como erro.
- **Agravante de desenho:** o *cooldown* de 240 min após 3 perdas consecutivas e o limite de perda diária de 3% são **bloqueios temporais**: depois de uma sequência má, o sistema fica horas sem poder comprar mesmo que o sinal volte — o que, em recuperação de mercado, transforma proteção em custo de oportunidade. **Não verificado** se isso ocorreu — exigiria ler `risk_reasons` por período.
- **Teste:** sobre ordens recusadas gravadas (`orders` com `status='recusada'`), tabular `reasons` por frequência. Se as razões dominantes são de risco (volatilidade, cotação, *cooldown*, exposição) e não de sinal, H13 é a causa dominante do WAIT. Se dominam razões de sinal ("evidência insuficiente"), a causa é H6/H9, não H13.

---

## 5. Hipóteses da Fase 05 (H14–H26) — ampliação

As hipóteses abaixo foram acrescentadas na Fase 05. Cada uma segue a mesma convenção de evidência do §1.3. Nenhuma foi executada; nenhuma afirma ocorrência.

### H14 — Entradas atrasadas (o sinal chega, a execução chega tarde)

- **Veredicto: Evidência encontrada (mecanismo de atraso) + Não verificável (ocorrência).**
- **Evidência:** há pelo menos quatro fontes de atraso por desenho: (1) o serviço só analisa **um símbolo por novo candle fechado** (`service.py::run_once`: "Uma análise por símbolo a cada NOVO candle fechado (não repete decisões)") — com intervalo de 1 h (defeito `PALACIO_INTERVAL=1h`), o sinal só pode nascer de hora em hora; (2) o backtest impõe `latency_bars ≥ 1` e executa na **abertura do candle seguinte** (`backtest/engine.py`); (3) a decisão expira em 60 s (ciclo) / 180 s (pipeline) e a aprovação em 5 s (`verifier.py`) — se a análise com IA demorar (timeout de 30 s por agente em `config/models.yaml`, vários agentes em sequência), a cotação usada na decisão pode já estar velha quando chega à execução, e o `execute` do pipeline faz `refresh()` das cotações antes de executar, o que **revalida** o preço — se o preço se moveu mais de 0,5% (`max_price_deviation_pct`), a ordem é recusada (H13), não executada tarde; (4) `service.py::_idle` dorme até `cycle_seconds × 2^falhas` (máx. 900 s) entre ciclos.
- **Nuance importante:** o desenho **prefere recusar a executar tarde** (desvio > 0,5% → veto). Portanto, "entrada atrasada" no sentido de *executar a preço pior* é improvável por desenho; o sintoma esperado de atraso é **oportunidade perdida / WAIT**, não prejuízo por execução tardia. Prejuízo por entrada atrasada exigiria que o preço se movesse **a favor do veto mas contra a posição** dentro da tolerância de 0,5% — possível, mas estreito.
- **Teste:** sobre atas + fills, medir `duration_ms` da reunião, o intervalo entre `created_at` da decisão e `created_at` do fill, e a diferença entre o preço da decisão e o preço do fill; tabular recusas por `"preço da decisão distante da cotação atual"` e por `"decisão expirada"`. Se essas recusas são frequentes após reuniões longas, H14 explica WAIT; se os fills têm sistematicamente preço pior que o da decisão (dentro de 0,5%), H14 explica parte do prejuízo.

### H15 — Saídas antecipadas (stop-loss / take-profit cortam o movimento)

- **Veredicto: Evidência encontrada (parâmetros fixos e estreitos).**
- **Evidência:** `config/risk_limits.yaml`: `stop_loss_pct: 3`, `take_profit_pct: 6` — **fixos, iguais para BTC e ETH, sem adaptação a volatilidade ou regime**. `broker.py::_levels` calcula `stop = custo × 0,97`, `take = custo × 1,06`; `protect()` dispara `CLOSE` quando o preço toca um dos níveis, sem confirmação (sem esperar fecho de candle, sem filtro de volume). O stop é sobre o **custo médio com taxas** — o preço tem de cair 3% *além* dos custos. Com ATR típico de cripto, um movimento intradiário de 3% não é raro — ver H6/H13: o limite de volatilidade é 8% (ATR/preço), ou seja, o sistema **aceita comprar** um ativo com ATR de 8% e depois **vende-o compulsivamente** a −3%.
- **Assimetria:** rácio take/stop = 2:1 (6% vs. 3%) é razoável em teoria, mas com stop fixo e sem *trailing*, uma posição pode bater no stop por ruído e depois recuperar — o prejuízo realiza-se e o sistema fica em *cooldown* (H13). A saída por `take_profit` também é "antecipada" por desenho: vende a +6% mesmo que a tendência continue.
- **Teste:** sobre fills com `origin = stop_loss / take_profit` (`evaluation.py::window_report` já conta `exits` por origem), medir: (a) % de saídas por stop vs. take; (b) para cada stop, o preço 24 candles depois (horizonte de `evaluation.py`) — se o preço recuperou acima do custo em proporção relevante, a saída foi "antecipada" no sentido de custo de oportunidade; (c) distribuição do tempo entre entrada e saída — se a maioria dos stops ocorre em poucas horas, o stop está apertado para o intervalo de 1 h.

### H16 — Falsos rompimentos (o preço rompe, o sinal dispara, o preço volta)

- **Veredicto: Parcial — o código reconhece o risco, mas a defesa é fraca.**
- **Evidência:** a única defesa contra falso rompimento no ciclo mínimo é a confirmação por volume (CHALLENGER veta se o volume do último candle < média de 20) e por SMA100. Não há: confirmação por fecho de candle subsequente, filtro de *breakout* com margem (% acima da resistência), nem confirmação por livro de ofertas — embora `analysts.py::levels` calcule suporte/resistência (máx./mín. dos 21 candles anteriores) e `flow` calcule *spread* e desequilíbrio do livro, **nenhum deles veta a compra** no pipeline (só SENTINEL/CHALLENGER vetam, e por falha de dados / objeções, não por rompimento não confirmado). `levels` emite apenas texto ("rompimento" / "perda de suporte" / "dentro da faixa"). O backtest executa na abertura do candle seguinte ao sinal — o que, por si, já é uma forma de confirmação diferida — mas a simulação executa sobre a cotação corrente, sem esperar o fecho.
- **Teste:** sobre fills de compra, verificar quantos ocorreram com o preço acima da resistência de 21 candles (`levels`) e qual o retorno 24 candles depois vs. compras sem rompimento; se as compras por rompimento têm retorno pior, H16 é suportada. Teste estático complementar: contar, sobre candles históricos em cache, quantos cruzamentos SMA10/30 revertem no candle seguinte (taxa de whipsaw).

### H17 — Excesso de operações (overtrading)

- **Veredicto: Sem evidência no código lido; Não verificável sem fills.**
- **Evidência:** o desenho **limita** a frequência, não a incentiva: uma análise por novo candle fechado por símbolo; mín. 300 s entre compras do mesmo ativo; máx. 3 posições; *budget* de 5% do caixa por compra; *cooldown* de 240 min após 3 perdas. Não há mecanismo que force operar (não há meta de nº de trades, nem bónus por operar). O `walk_forward` e o `monte_carlo` não premiam frequência.
- **Contraponto:** "excesso" é relativo ao *edge*: se não há edge (H11), **qualquer** frequência acima de zero é excessiva após custos. E se o sinal SMA10/30 inverter com frequência em *range* (H6), o sistema pode operar muito mesmo com os travões — cada inversão é um novo ciclo com potencial de trade. **Não verificado** quantas operações ocorreram — sem ler `fills`, não se pode afirmar overtrading.
- **Teste:** sobre fills de um período, calcular nº de trades por semana, tempo médio entre trades, e `fees + slippage` por trade vs. `expectancy` (`evaluation.py::window_report` já devolve estes campos). Se `expectancy < 0` e o nº de trades é alto, H17+H7 combinadas explicam o prejuízo; se o nº de trades é baixo, H17 está refutada para esse período.

### H18 — Taxas / slippage (custo por operação)

- **Veredicto: Evidência encontrada (ver H7, aprofundada aqui).**
- **Evidência:** ver H7. Aprofundamento: o custo de ida-e-volta é de **~0,3%** (0,1% + 0,05% na compra + 0,1% + 0,05% na venda, ignorando *spread* no backtest) — ou seja, uma operação precisa de ganhar **> 0,3% só para empatar**, antes do stop de 3% / take de 6% sequer entrarem na conta. Com take de 6%, o custo representa 5% do lucro-alvo; com stop de 3%, representa 10% da perda — a assimetria agrava-se em operações curtas. O backtest acrescenta metade do *spread* (0,01% por lado), mas a simulação **não modela *spread*** — apenas slippage fixo. Se o *spread* real for maior que 0,02%, a simulação **subestima** o custo.
- **Teste:** o mesmo de H7, com ênfase na comparação simulação vs. backtest para o mesmo período e os mesmos candles: se o backtest (com *spread*) é sistematicamente pior que a simulação, a diferença é o *spread* não modelado — e a simulação está otimista.

### H19 — Estratégias incompatíveis (entre si / com o objetivo)

- **Veredicto: Evidência encontrada (incompatibilidade de horizontes e de critérios).**
- **Evidência:** há pelo menos três horizontes em conflito no mesmo sistema: (a) o sinal de entrada é de **tendência de curto/médio prazo** (SMA10/30 em candles de 1 h); (b) o julgamento de sinais é de **24 candles** (`evaluation.py::HORIZON_CANDLES = 24`, ou seja, 24 h no intervalo de 1 h); (c) o stop/take é de **±3%/+6% sem horizonte** (dispara quando toca, seja em minutos ou dias). Uma estratégia que acerta a direção em 24 h pode ainda assim bater no stop de 3% no caminho — o julgamento diria "sinal correto" e a carteira diria "prejuízo". (d) `rsi_reversion` (comprar RSI < 30) é **contrária** à SMA (comprar tendência de alta) — as duas estratégias existem em `STRATEGIES`, mas **não há regra estática que diga qual vigora em produção**; o pipeline usa SMA (via TREND), não RSI. (e) `neural.py` prevê a direção do **candle seguinte** (1 h), enquanto o MAGNUS decide para uma posição que pode durar dias — horizontes incompatíveis sem reconciliação.
- **Teste:** para cada fill, comparar o veredicto do sinal a 24 candles (`predictions.correct`) com o `realized_pnl` do fill correspondente: se há divergência sistemática (sinal "correto" + PnL negativo, ou vice-versa), H19 é suportada — o sistema está a otimizar o critério errado.

### H20 — Indicadores redundantes (o mesmo sinal contado várias vezes)

- **Veredicto: Evidência encontrada.**
- **Evidência:** ver H4. Aprofundamento: SMA, RSI, MACD, Bollinger, ATR e ADX são todos calculados **sobre os mesmos fechamentos** — são transformações correlacionadas da mesma série, não fontes independentes. Quando o MAGNUS (IA) recebe relatórios de VISION (MACD+RSI+Bollinger), TREND (SMA+ADX), VOLUME (OBV+VWAP) e ATLAS (ATR+correlação), está a receber **o mesmo facto (o preço subiu/desceu) descrito 4 vezes** — o que pode inflacionar a confiança aparente (ver §6, "Independência das fontes"). No ciclo mínimo, a redundância é explícita: TREND decide por SMA10/30 e CHALLENGER veta por SMA100 — duas médias da mesma série.
- **Teste:** correlação entre os indicadores sobre candles históricos em cache (matriz de correlação SMA/RSI/MACD/ADX); e, sobre atas, contar quantas evidências `Kind.FACT` distintas suportam cada decisão vs. quantas são reformulações do mesmo fecho de preço. Se a maioria das evidências colapsa para 1–2 factos, H20 é suportada.

### H21 — Dados desatualizados (variante de H1, focada em *staleness* de fontes não-Binance)

- **Veredicto: Evidência encontrada (TTL e frescura explícitos, mas longos).**
- **Evidência:** `data/intelligence.py` usa TTL de **1800 s (30 min)** para notícias/on-chain/macro, e `news()` aceita manchetes com até **24 h** (`max_age_hours = 24`). Ou seja, uma decisão pode basear-se numa manchete de há 23 h como se fosse atual. O `Intelligence._cached` guarda **falhas em cache por 90% do TTL** (27 min) — durante esse tempo, a fonte é reportada como indisponível sem nova tentativa. `service.py` só carrega `intelligence` se `PALACIO_PUBLIC_SOURCES=1` — por defeito, ORACLE/PULSE/LEVIATHAN/MACRO **não têm dados** e devolvem `missing` (ver `pipeline.py::_external`: sem itens, `missing("nenhuma fonte de dados integrada")`).
- **Distinção de H1:** H1 é sobre candles/cotações (60 s); H21 é sobre **contexto** (notícias/macro/on-chain) — que pode estar desatualizado sem vetar a ordem, porque o veto de *staleness* só se aplica a cotações, não a notícias.
- **Teste:** sobre atas, verificar `published_at` das notícias citadas como evidência vs. `at` da reunião; se a idade mediana das manchetes citadas é > 6 h, H21 é suportada como fator de interpretação (H9), não como veto.

### H22 — Erros matemáticos (variante de H8, focada em métricas e simulação)

- **Veredicto: Sem evidência de erro de fórmula; Parcial para duas armadilhas específicas.**
- **Evidência:** além de H8: (a) `backtest/engine.py::run_backtest` — o `Trade.return_pct` é calculado como `sold_value / original × 100`, onde `original = cash − sold_value` (caixa antes da venda menos o resultado da venda) — isto é, o capital investido é inferido por diferença, não registado na entrada; se houver vendas parciais (`qty` limitado pelo teto de volume, `cap`), o `cost_share` é proporcional, o que está correto, mas o cálculo depende de `entry_cost` ser atualizado corretamente em cada venda parcial — um ponto que merece teste unitário dedicado; (b) `monte_carlo.py::market_scenarios` usa `rng.choice(returns, …)` — **bootstrap independente** (sem blocos), que destrói a dependência temporal (o próprio `assumptions` admite: "ignora dependência temporal e mudança de regime"); (c) `evaluation.py::window_report` — ver H10(c) sobre a ordem da série de equity.
- **Teste:** teste de invariância sobre o backtest: (i) venda parcial seguida de venda total deve devolver o mesmo `return_pct` que uma venda única (a menos de arredondamento); (ii) `monte_carlo` com `block=1` vs. `block=3` sobre os mesmos retornos — se a probabilidade de perda muda materialmente, o resultado é sensível à hipótese de independência, não robusto.

### H23 — Vazamento de dados futuros (lookahead)

- **Veredicto: Sem evidência no código lido — as defesas são explícitas e testadas.**
- **Evidência:** as defesas são fortes e declaradas: (a) `backtest/engine.py` — "A estratégia vê apenas candles fechados até i; a ordem executa na abertura de i + latency_bars", com `latency_bars < 1` a levantar `ValueError`; (b) `neural.py` — "normalização só com o treino (sem vazamento) e previsão feita para o candle SEGUINTE ao último conhecido"; (c) `walk_forward` escolhe parâmetros só no treino; (d) `data/binance.py::sync` — "Baixa candles FECHADOS" e descarta candles em formação (`candle.open_time + step > end_ms`); (e) `tests/test_data_backtest.py` tem dois testes dedicados a lookahead (`test_orders_execute_on_next_open_not_current_close`, `test_future_prices_do_not_change_past_equity`).
- **Ressalvas (não são vazamento, mas merecem vigilância):** (a) `service.py::_price` usa `client.price()` (ticker corrente) para a cotação, enquanto os candles são fechados — misturar preço corrente com indicadores de candles fechados **não** é lookahead, mas é uma inconsistência de *timestamp* que deve ser registada (a cotação tem `observed_at` próprio, o que mitiga); (b) `evaluation.py::record_signals` usa `candles[-1].close` como preço do sinal — se o último candle ainda não fechou no momento da reunião, o preço é provisório; `service.py` só analisa após `sync` de candles fechados, o que mitiga, mas a garantia depende do `sync` ter corrido antes (ver `service.py::_candles`); (c) o `Stream` (`data/stream.py`) entrega o preço por WebSocket com o horário da corretora (`E`) — correto — mas `service.py::_price` prefere o stream quando disponível e o REST quando não, sem registar qual a fonte usada em cada decisão (a `Quote.source` regista, mas a ata pode não a preservar).
- **Teste:** teste de *timestamp*: sobre atas + candles, verificar que nenhuma decisão usa `open_time` de candle com `open_time + step > at` da reunião; e teste de sensibilidade: deslocar todos os preços um candle para a frente e verificar que o backtest muda (se não mudar, há vazamento).

### H24 — Agentes que prejudicam decisões (agente(s) com sinal sistematicamente errado)

- **Veredicto: Não verificável sem `scorecard` de um período; Parcial para o mecanismo.**
- **Evidência do mecanismo:** o pipeline **não pondera** agentes por desempenho passado — o MAGNUS recebe todos os relatórios com o mesmo estatuto, e `evaluation.py::scorecard` existe justamente para medir acerto por agente, mas **não há leitura estática de que o `scorecard` alimente nenhuma decisão** (nenhum ficheiro lido usa `scorecard()` para vetar, ponderar ou silenciar um agente). Ou seja, um agente sistematicamente errado continuaria a ser ouvido indefinidamente. O CHALLENGER pode vetar uma compra (H13), mas não há mecanismo simétrico que vete um agente.
- **Candidatos a investigar (não acusados):** VISION (só 2 candles para padrão de engolfo), PULSE (um único índice), ORACLE por regras (palavras-chave), NEURAL (sem calibração — o próprio analista marca "não calibrada" / "não supera a referência; não usar", mas a marca é texto, não veto).
- **Teste:** `scorecard` por agente sobre o `Store` de um período: `accuracy_pct` e `average_return_pct` por agente/modo/modelo, com `judged ≥ 30`. Se um agente tem acurácia significativamente < 50% ou retorno médio negativo consistente, H24 é suportada **para esse agente** — e a correção é ponderação/remoção, não remoção do sistema inteiro. Se nenhum agente se destaca, H24 está refutada para esse período.

### H25 — Divergências frontend / backend

- **Veredicto: Não verificável (frontend com 404).**
- **Evidência:** (a) o repositório do frontend retornou **404** na leitura via API em 13/12/2026 — nenhum ficheiro do frontend foi lido, nenhuma rota, nenhum cálculo de exibição; (b) no backend, há **pelo menos três fontes de números que o frontend poderia exibir**: `service.py::wallet()` (PnL, equity, drawdown), `evaluation.py::window_report()` (janelas 1h/24h/7d/30d/90d) e `evaluation.py::scorecard()` (retorno **bruto, sem custos** — H10(a)); se o frontend exibir o `scorecard` como "rentabilidade", exibirá um número **maior** que o `wallet()`; (c) `service.py::wallet` usa `marks` (último preço marcado) para o PnL não realizado — se o frontend usar outro preço (ex.: ticker corrente), os números divergem sem erro de nenhum dos lados; (d) `scripts/run_simulation.py` imprime números **sintéticos** — se qualquer demonstração do frontend usar esses números, a divergência é total (sintético vs. real).
- **Teste (depende de acesso ao frontend, fora desta auditoria):** comparar, para o mesmo instante, `wallet()` vs. `window_report()` vs. o que o frontend exibe, campo a campo, com *timestamp* e fonte registados. Sem o frontend, **nenhuma afirmação sobre divergência pode ser feita** — e este documento não a faz.

### H26 — Diferenças simulado vs. backtest

- **Veredicto: Evidência encontrada (diferenças de desenho que garantem divergência).**
- **Evidência:** as diferenças são estruturais, não acidentais:

| Dimensão | Simulação (`broker.py` + `service.py`) | Backtest (`backtest/engine.py`) |
|---|---|---|
| Preço de execução | Cotação corrente ± slippage 0,05% | Abertura do candle seguinte (`latency_bars=1`) |
| Custos | Taxa 0,1% + slippage 0,05%; **sem spread** | Taxa 0,1% + slippage 0,05% + metade do spread (0,01%) |
| Liquidez | Sem teto de volume | Teto de 1% do volume do candle anterior |
| Decisão | MAGNUS / regras, com risco, *cooldown*, HALT | Estratégia fixa (`sma_cross` / `rsi_reversion` / `buy_and_hold`), sem risco, sem HALT |
| Stop / take | 3% / 6%, vigilância a cada 5 s | **Não existe** — a posição só sai quando a estratégia manda |
| Universo | BTCUSDT, ETHUSDT (limites) | Qualquer série de candles passada |
| Dados | Candles fechados + ticker/stream corrente | Só candles fechados |

- **Implicação:** mesmo com os mesmos candles e a mesma estratégia, os dois **devem** divergir — o backtest não tem stop/take nem risco, e a simulação não tem teto de volume nem *spread*. Um backtest lucrativo **não implica** simulação lucrativa, e vice-versa. Comparar os dois diretamente, sem ajustar estas diferenças, é erro de interpretação (H9).
- **Teste:** executar (em branch de pesquisa, sobre candles históricos em cache) o **mesmo** `sma_cross(10,30)` nos dois motores, com os mesmos custos, e tabular a diferença de retorno / nº de trades / drawdown; depois, ligar/desligar cada diferença (stop, *spread*, teto de volume) uma a uma para atribuir a divergência a cada fator.

---

## 6. Qualidade das decisões

Esta secção responde a: *"mesmo sem saber se houve prejuízo, a decisão foi bem tomada com o que se sabia na altura?"* A resposta é por dimensão, com o que o código permite avaliar e o que **não** permite — sem inventar confiança.

### 6.1 Incerteza — o que o sistema regista, e o que não regista

- **Regista:** `Decision.uncertainties` (tuplo, em `cycle.py` e `pipeline.py`), `AgentReport.uncertainties` por agente, e `objections` do CHALLENGER. O MAGNUS recebe as incertezas de todos os relatórios (`pipeline.py::decide` agrega `uncertainties` com deduplicação).
- **Não regista (por leitura estática):** nenhuma **probabilidade calibrada** por decisão (a NEURAL devolve `next_up_probability`, mas o próprio analista marca "não calibrada"); nenhuma **intervalo de confiança**; nenhuma **probabilidade de perda** por decisão (o `monte_carlo` devolve `probability_of_loss` para a amostra, não para a decisão corrente). Ou seja, a incerteza existe como **texto**, não como número que o risco possa usar.
- **Consequência:** o risco veta por regras (volatilidade, exposição, *cooldown*), não por incerteza quantificada. Uma decisão "incerta" e uma "confiante" passam pelos mesmos vetos — a incerteza não altera o tamanho da posição (o *budget* é sempre `cash × 5%`, independentemente da confiança).

### 6.2 Qualidade das evidências

- **Boa prática encontrada:** `Evidence` tem `statement`, `source`, `observed_at` e `kind` (`FACT` / `HYPOTHESIS` / `PREDICTION`); o pipeline só inclui `Kind.FACT` nas evidências da decisão final (`pipeline.py::decide`: `facts = tuple(e … if e.kind is Kind.FACT)`); a origem é registada (`origin_of` distingue `public_source` / `internal` / `binance_rest` / `test`); o `verifier.py` rejeita decisão sem evidência? — **não verificado**: `tests/test_risk.py::test_order_without_evidence_is_invalid` mostra que uma `Decision` sem evidência levanta `ValidationError` no esquema — ou seja, a exigência de evidência é **estrutural** (no *schema*), não opcional.
- **Fragilidade:** a qualidade da evidência não é pontuada. Uma evidência `FACT` pode ser "último fechamento X" (forte, verificável) ou "Fear & Greed 42/100" (fraca, agregada) — ambas contam como `FACT`. Não há *score* de evidência, nem registo de que a evidência foi **verificada independentemente** (o `verifier.py` verifica a carteira, não as evidências).
- **Teste:** sobre atas, classificar as evidências de cada decisão por tipo (preço/candle, indicador, notícia, índice agregado, livro) e medir a taxa de acerto posterior por tipo (horizonte 24 candles). Se um tipo tem acerto ≈ 50%, a sua qualidade como evidência é nula, por mais que pareça informativa.

### 6.3 Independência das fontes

- **Veredicto: Baixa independência efetiva.**
- **Evidência:** a maioria dos analistas lê **os mesmos candles da Binance** (H20). As únicas fontes genuinamente independentes são: notícias RSS (ORACLE), Fear & Greed (PULSE), on-chain (LEVIATHAN, `blockchain.info`), macro (MACRO, BLS + Treasury) e livro de ofertas (FLOW, `depth`). Mas: (a) estas fontes são **opcionais** — por defeito (`PALACIO_PUBLIC_SOURCES` diferente de `1`), nem sequer são carregadas; (b) quando carregadas, devolvem `None` se indisponíveis, e a decisão prossegue sem elas; (c) ORACLE/PULSE dependem de IA para interpretar — sem IA, são triagem por palavras-chave / um número.
- **Consequência:** em operação sem IA e sem fontes públicas, **todas** as evidências colapsam para uma única fonte (candles Binance). A decisão é, na prática, mono-fonte — e a diversidade aparente de 24 agentes é diversidade de *transformações*, não de *fontes* (H4/H20).

### 6.4 Contradições — o que acontece quando os agentes discordam

- **Veredicto: O sistema tem um mecanismo de contradição, mas só para um caso.**
- **Evidência:** o CHALLENGER existe para objetar (SMA100, volume) e o seu veto **bloqueia a compra** no ciclo mínimo e no pipeline (`pipeline.py::decide`: BUY bloqueado se `challenger.status != "ok"`). O SENTINEL veta por falha de dados. Mas **não há regra geral de resolução de contradições**: se TREND diz BUY e VISION diz "engolfo de baixa", ou se EINSTEIN diz "não significativo" e CHRONOS mostra retorno positivo *in-sample*, **não há leitura estática de que o MAGNUS pondere ou resolva** — a resolução é delegada à IA (ou às regras, no `rules_fallback`, que só olham TREND + CHALLENGER).
- **Teste:** sobre atas, contar decisões em que pelo menos um analista emite `signal` contrário ao do MAGNUS, e medir o resultado posterior dessas decisões vs. decisões unânimes. Se as decisões com contradição têm pior resultado, o mecanismo de resolução (ou a sua ausência) é parte da causa.

### 6.5 Dados ausentes — o que falta, e o que o sistema faz com a falta

- **Veredicto: Falha fechada para dados de mercado; falha aberta para dados de contexto.**
- **Evidência:** para candles/cotações, a falta **veta** (H1/H13). Para contexto (notícias, on-chain, macro, livro), a falta **é registada como `missing` e a decisão prossegue** (`analysts.py::leviathan/macro/flow`, `pipeline.py::_external`). Para IA, a falta **vira WAIT** (MAGNUS) ou `missing` (analistas de IA). Para indicadores, a falta **vira `None` → `missing`** (ex.: TREND sem 30 candles, NEURAL sem 150 candles).
- **Risco:** a assimetria significa que o sistema pode decidir **sem contexto** (sem notícias, sem macro, sem livro) mas **nunca sem preço**. Isso é defensável (preço é indispensável, contexto é complementar), mas deve ser **explicitado na ata**: uma decisão tomada sem ORACLE/PULSE/LEVIATHAN/MACRO/FLOW devia ser marcada como "decisão sem contexto externo" — **não verificado** se a ata o faz (o `meeting` regista os relatórios, mas não um campo agregado de "fontes ausentes").

### 6.6 Expectativa após custos — o que se pode afirmar sem inventar

- **Afirmação permitida:** a expectativa **bruta** de um sinal é medida pelo `scorecard` (`average_return_pct`, bruto, sem custos) e a expectativa **líquida** de uma operação é `realized_pnl` (com taxas e slippage) em `window_report`. A expectativa **antes** de operar pode ser estimada por `monte_carlo` (probabilidade de perda, percentis) e por `market_scenarios` — com as limitações declaradas (H11).
- **Afirmação proibida (e não feita aqui):** qualquer número de expectativa para o sistema em produção — porque não há amostra de sinais julgados nem de fills lidos. Em particular, **não se pode afirmar** que a expectativa é positiva, negativa ou nula.
- **Regra de decisão proposta (para o laboratório, não para o sistema oficial):** uma estratégia só deve ser considerada para promoção se, em *walk-forward* fora da amostra, a sua **expectativa líquida por trade** (após taxa + slippage + *spread*) for positiva **e** o intervalo de confiança excluir zero **e** o nº de trades for suficiente para o teste-t de EINSTEIN (`|t| ≥ 1,96`). Até lá, a expectativa é **não verificada**.

### 6.7 WAIT permanece válido

- **WAIT não é falha.** O código trata WAIT como decisão legítima: é o defeito sem IA, o resultado de objeções do CHALLENGER, de veto do SENTINEL, de falta de dados e de risco. Um sistema que faz WAIT quando não tem vantagem **está a proteger o capital** — o custo é de oportunidade, não de perda.
- **Quando WAIT deixa de ser válido:** (a) quando é causado por **falha de dados** que devia ser corrigida (H1/H21) e não por ausência de sinal; (b) quando é causado por **limites demasiado conservadores** para o objetivo declarado (H13) — nesse caso, o problema é o limite, não o WAIT; (c) quando o WAIT é **sistemático e indefinido** (o sistema nunca opera), caso em que o sistema não está a "proteger", está **parado** — e a questão passa a ser de desenho, não de decisão.
- **Como distinguir:** tabular `risk_reasons` e `rationale` de WAIT por período (H13). WAIT por "evidência insuficiente" (sinal) é legítimo; WAIT por "cotação desatualizada" / "volatilidade desconhecida" / "sistema em HALT" é **falha operacional**; WAIT por *cooldown* é proteção com custo conhecido.

### 6.8 Confiança — o que não se pode inventar

- **Não há, neste documento, nenhum número de confiança** (ex.: "70% de certeza de que a causa é X") — porque não há amostra. Qualquer confiança afirmada seria inventada.
- **O que se pode afirmar com confiança:** apenas as leituras estáticas citadas com ficheiro (ex.: "o stop é 3%, fixo" — confiança alta, porque é configuração lida; "o sistema perdeu dinheiro por H6" — confiança **nula**, porque não há dados de execução).
- **Regra para o laboratório:** cada conclusão futura deve declarar (i) a fonte (ficheiro lido / registo lido), (ii) o tamanho da amostra, e (iii) o que a falsificaria. Sem estes três, a conclusão não entra no relatório oficial.

---

## 7. Desenho de memória experimental (para o Quant Research Lab)

> **Propósito:** registar decisões e os seus resultados **fora do sistema oficial**, para aprender sem contaminar a operação. Esta memória é **experimental** — não alimenta o `Store` oficial, não altera limites, não promove estratégias automaticamente.
>
> **Regra de ouro: nenhuma promoção automática ao sistema oficial sem validação independente.** Uma estratégia / regra / parâmetro só sai do laboratório para o sistema oficial após (i) validação fora da amostra (§6.6), (ii) revisão humana, e (iii) aprovação do proprietário (Isaac Ariel). O laboratório **não** escreve em `config/risk_limits.yaml`, `config/models.yaml`, nem em nenhuma branch oficial — trabalha apenas em `muse/quant-research-lab` (staging em `~/workspace/quant-research-lab/` nesta fase).

### 7.1 Registo por decisão (um registo por decisão, não por ciclo)

Cada decisão do laboratório (ou cada decisão oficial **observada** e copiada para o laboratório, com origem marcada) regista:

| Campo | Conteúdo | Fonte |
|---|---|---|
| `experiment_id` | UUID do registo experimental | Laboratório |
| `decision_id` | ID da decisão oficial (se observada) ou do laboratório | `Decision.id` / gerado |
| `at` | Data/hora da decisão (UTC + America/Sao_Paulo) | `Decision.created_at` |
| `symbol` / `interval` | Ex.: BTCUSDT / 1h | `Decision` / `Context` |
| `action` | BUY / SELL / CLOSE / HOLD / WAIT / HALT | `Decision.action` |
| `price_decision` / `quantity` | Preço e quantidade decididos | `Decision` |
| `mode` | `ia` / `regras` / `observado` | `AgentReport.mode` |
| `model` | Modelo de IA, se aplicável | `AgentReport.model` |
| **Informações disponíveis no momento** | Ver §7.2 — *snapshot* do que se sabia **na altura**, não depois | Atas / candles / fontes |
| **Agentes favoráveis / contrários** | Ver §7.3 | Relatórios da ata |
| `risk_approved` / `risk_reasons` | Aprovado? Por que vetos? | `broker.execute` / ata |
| `fill` | Fill, se executado (preço, taxa, slippage, `realized_pnl`) | `fills` |
| **Resultado posterior** | Ver §7.4 — medido a 24 candles, e no fecho da posição | `evaluation.py` + fills |
| **Causa provável do erro** | Ver §7.5 — hipótese, com grau de confiança declarado | Análise posterior |
| **Condições de mercado** | Ver §7.6 — regime, volatilidade, volume | Candles / indicadores |
| **Lições** | Ver §7.7 — o que muda no desenho | Revisão humana |

**Regra anti-lookahead do registo:** o campo "Informações disponíveis no momento" é **congelado** no momento da decisão. O resultado posterior é registado **noutra secção, com *timestamp* distinto**, e nunca é copiado para a secção de informações. Qualquer registo em que o resultado posterior apareça como "informação disponível" é inválido e deve ser marcado como contaminado.

### 7.2 Informações disponíveis no momento (snapshot)

Registar, para cada decisão:

- Últimos candles fechados (nº, `open_time` do último, fecho, ATR/volatilidade, volume vs. média de 20).
- Cotação usada (`price`, `observed_at`, `source`, idade em segundos).
- Indicadores calculados (SMA10/30/100, RSI, MACD, ADX, Bollinger) — com `None` quando faltam dados.
- Notícias / Fear & Greed / on-chain / macro disponíveis (com `published_at` e idade; `None` se indisponível — a **ausência** é informação).
- Livro de ofertas (se disponível: *spread*, desequilíbrio).
- Estado da carteira (caixa, posições, `consecutive_losses`, `cooldown` ativo?, HALT?).
- Relógio (`clock_skew_seconds`, se conhecido).

### 7.3 Agentes favoráveis / contrários

Para cada agente que participou (com `status == "ok"`):

- `agent`, `signal` (BUY/SELL/WAIT/HOLD/none), `summary` (resumido), `objections`, `uncertainties`.
- Classificação: **favorável** (sinal = ação final), **contrário** (sinal oposto), **neutro/abstenção** (WAIT / sem sinal / `missing`).
- Registar também os **ausentes** (`status != "ok"`, `"sem_dados"`, `"desconectado"`) — a ausência é um dado, não um vazio.

A ata oficial já contém `reports` — o laboratório **copia** (não reinterpreta) e acrescenta a classificação favorável/contrário, que é uma camada de análise, não um dado oficial.

### 7.4 Resultado posterior

Medir **dois** resultados, sem os confundir:

1. **Resultado do sinal** (H19): variação do preço 24 candles depois do sinal (`evaluation.py::HORIZON_CANDLES`), com o preço de referência registado. Julgamento: correto/incorreto segundo a regra de `evaluation.py` (`resolve_signals`).
2. **Resultado da operação** (se executada): `realized_pnl` líquido (com taxas e slippage), tempo até à saída, origem da saída (`stop_loss` / `take_profit` / `CLOSE` por sinal / `liquidacao`), e preço 24 candles depois da saída (para H15 — a saída foi antecipada?).

Se a decisão foi WAIT / vetada, o resultado posterior é **o que teria acontecido** (contrafactual): preço 24 candles depois, e se um BUY teria batido no stop ou no take. O contrafactual é marcado como tal — não é PnL.

### 7.5 Causa provável do erro

Quando o resultado é negativo (sinal errado ou PnL negativo), atribuir **uma** causa provável da lista H1–H26 (ou "desconhecida"), com:

- Hipótese (ex.: H15 — saída antecipada por stop de 3%).
- **Evidência** que a suporta (ex.: preço recuperou acima do custo 24 candles depois do stop).
- **Grau de confiança declarado** (ex.: "baixa — n=3, amostra insuficiente") — nunca sem amostra.
- **O que a falsificaria** (ex.: "se os próximos 10 stops não recuperarem, H15 é refutada para este regime").

**Proibido:** atribuir causa sem evidência, ou atribuir a mesma causa a todos os erros. Se a causa é "desconhecida", regista-se "desconhecida" — é um resultado válido.

### 7.6 Condições de mercado

Classificar cada decisão por:

- **Regime:** tendência de alta / baixa / *range* (critério pré-registado, ex.: ADX ≥ 25 = tendência, preço acima/abaixo da SMA100, ou classificação por *walk-forward* — o critério deve ser fixado **antes** de olhar os resultados).
- **Volatilidade:** ATR/preço (%) no momento, por tercil.
- **Volume:** volume do último candle vs. média de 20 (acima/abaixo).
- **Contexto:** notícias relevantes nas 24 h anteriores (sim/não), evento macro (sim/não).

A classificação por regime permite testar H6 (estratégia inadequada ao regime) sem *cherry-picking*.

### 7.7 Lições

Cada registo fechado (com resultado posterior) termina com:

- **Lição** (uma frase, ex.: "Stop de 3% é apertado para ATR > 5% em 1 h").
- **Mudança proposta** (ex.: "Testar stop adaptativo = 1× ATR em *walk-forward*") — **proposta**, não implementada.
- **Estado:** `proposta` / `em teste` / `validada` / `refutada` / `promovida (com aprovação)` — ver §7.8.

### 7.8 Promoção — o que nunca é automático

1. **Nenhuma promoção automática.** Nenhum script, agente ou regra do laboratório promove uma estratégia, parâmetro ou regra ao sistema oficial.
2. **Validação independente:** a validação é feita por **pessoa diferente** de quem propôs a mudança (ou, no mínimo, por um segundo método: *walk-forward* + Monte Carlo + *scorecard* fora da amostra), sobre dados **não usados** na proposta.
3. **Critérios mínimos de promoção** (todos cumulativos): (a) expectativa líquida positiva fora da amostra (§6.6); (b) nº de trades/sinais julgados ≥ 30 por agente/estratégia; (c) robustez a *walk-forward* em mais de um regime; (d) custos incluídos (taxa + slippage + *spread*); (e) revisão humana registada; (f) aprovação do proprietário.
4. **Rastreabilidade:** a promoção regista: o que mudou, porquê, com que evidência, quem aprovou, e quando. A mudança entra numa branch de pesquisa primeiro (`muse/quant-research-lab`), nunca diretamente em `main`.
5. **Reversão:** toda a promoção tem critério de reversão pré-definido (ex.: "se o drawdown exceder X% ou a acurácia cair abaixo de Y% em Z sinais, reverte-se").

### 7.9 Formato de armazenamento (proposta, não implementada)

- Um ficheiro JSONL por mês em `~/workspace/quant-research-lab/` (staging), um registo por linha, com os campos do §7.1.
- **Sem dados pessoais, sem credenciais, sem chaves.** Apenas decisões, preços públicos e métricas.
- O laboratório **não** escreve no `Store` oficial (`palacio.db` / PostgreSQL) — a memória experimental é separada por desenho.

---

## 8. Tabela-resumo — 26 hipóteses

| # | Hipótese | Veredicto | Principal evidência / limitação |
|---|---|---|---|
| H1 | Dados desatualizados/atrasados (candles/cotação) | Evidência (mecanismo) / Não verificável (ocorrência) | Vetos de 60 s, `candles atrasados`, *clock skew* 10 s — sintoma é WAIT, não trade errado |
| H2 | Indicadores incorretos | Sem evidência (fórmulas) / Parcial (desenho) | Fórmulas clássicas; `volume_profile` por fecho é aproximação |
| H3 | Duplicação | Sem evidência (proteção forte) | Dedupe 3 camadas + concessão; **não verificado** em fills |
| H4 | Agentes redundantes | Evidência (redundância) | TREND duplicado, CHRONOS=MULTIVERSE, mesmos candles |
| H5 | Falhas de comunicação | Parcial | Isolamento por `_safe`, mas falha silenciosa não veta |
| H6 | Estratégias inadequadas | Evidência | Uma só estratégia (SMA10/30), sem distinção por regime/ativo |
| H7 | Custos operacionais | Evidência | Taxa+slippage modelados, não calibrados |
| H8 | Problemas matemáticos | Sem evidência (grave) / Parcial | `Decimal` + tolerâncias; mistura `Decimal`/`float` em leitura |
| H9 | Erros de interpretação | Evidência | ORACLE por palavras-chave, PULSE = 1 número, origem corrigida |
| H10 | Falhas no cálculo de rentabilidade | Parcial | Cálculo correto no essencial; `scorecard` é bruto sem custos; ordem da série de equity a testar |
| H11 | Ausência de vantagem estatística | Evidência (ónus da prova) / Não verificável (edge) | Mín. 30 sinais, teste-t, baseline da maioria — sem amostra, inconclusivo |
| H12 | Sobreajuste | Parcial | Defesas existem (*walk-forward*, sem vazamento); parâmetros fixos sem origem registada |
| H13 | Excesso de WAIT por risco conservador | **Evidência (mais suportada)** | Cascata de vetos (8 camadas), *cooldown* 240 min, validade 60 s/5 s |
| H14 | Entradas atrasadas | Evidência (mecanismo) / Não verificável | 1 ciclo/candle fechado, latência 1 candle, expiração — prefere recusar a executar tarde |
| H15 | Saídas antecipadas | Evidência | Stop 3% / take 6% fixos, sem confirmação, sem *trailing* |
| H16 | Falsos rompimentos | Parcial | Defesa só por volume+SMA100; `levels`/`flow` não vetam |
| H17 | Excesso de operações | Sem evidência / Não verificável | Desenho limita frequência; sem fills, não se pode afirmar |
| H18 | Taxas/slippage | Evidência | Ida-e-volta ~0,3%; simulação sem *spread* |
| H19 | Estratégias incompatíveis | Evidência | Horizontes em conflito (1 h vs. 24 candles vs. stop sem horizonte); RSI vs. SMA |
| H20 | Indicadores redundantes | Evidência | Mesmos fechamentos, 4 descrições do mesmo facto |
| H21 | Dados desatualizados (fontes não-Binance) | Evidência | TTL 30 min, notícias até 24 h; falta de contexto não veta |
| H22 | Erros matemáticos (métricas/simulação) | Sem evidência / Parcial | `Trade.return_pct` por diferença; bootstrap independente em `market_scenarios` |
| H23 | Vazamento de dados futuros | **Sem evidência (defesas fortes)** | Latência ≥ 1, só candles fechados, normalização só no treino, 2 testes dedicados |
| H24 | Agentes que prejudicam decisões | Não verificável / Parcial (mecanismo) | Sem ponderação por desempenho; `scorecard` não alimenta decisão |
| H25 | Divergências frontend/backend | **Não verificável (404)** | Frontend não lido; 3 fontes de números no backend podem divergir |
| H26 | Diferenças simulado vs. backtest | Evidência | 7 diferenças estruturais (preço, custos, liquidez, stop, risco) — divergência garantida |

**Contagem:** com evidência (total ou parcial): H1, H4, H6, H7, H9, H13, H14, H15, H18, H19, H20, H21, H26 (+ parciais H2, H5, H8, H10, H12, H22) — **19 de 26** têm algum apoio estático. Sem evidência: H2 (fórmulas), H3, H8 (grave), H17, H22 (fórmulas), H23 — **6**, das quais H23 é a mais forte (defesas explícitas). Não verificável (depende de dados de execução ou do frontend): H1 (ocorrência), H3 (fills), H11 (edge), H17, H24, H25 — **6** (com sobreposição).

---

## 9. Os 3 achados mais importantes

1. **O excesso de WAIT é estrutural e explicável — e é a hipótese mais suportada (H13).** Três camadas independentes (MAGNUS decide WAIT sem IA; CHALLENGER/SENTINEL vetam por objeção ou falha de dados; o motor de risco veta por cotação > 60 s, volatilidade, expiração, exposição, *cooldown*) somam-se para que uma compra exija que **tudo** passe ao mesmo tempo. Antes de "corrigir o WAIT", é preciso tabular as razões de recusa — porque WAIT por sinal é proteção legítima, WAIT por falha de dados é falha operacional, e WAIT por limite conservador é decisão de desenho do proprietário.
2. **Simulação, backtest e frontend não são comparáveis sem ajuste (H26 + H25 + H10).** A simulação tem stop/take e risco mas não tem *spread* nem teto de volume; o backtest tem *spread* e teto mas não tem stop/take nem risco; o `scorecard` é bruto sem custos; o frontend não foi verificado (404). Qualquer número que misture estas fontes — em particular, qualquer "rentabilidade" que venha do `scorecard` ou de demonstração sintética — **sobrestima ou distorce** o resultado. A primeira tarefa do laboratório é fixar **uma** definição de rentabilidade líquida e usá-la em todo o lado.
3. **Não há base para afirmar vantagem estatística — nem a favor nem contra (H11 + H24).** O sistema exige 30 sinais julgados para ser conclusivo, compara-se com a baseline da maioria e marca "não significativo" quando o teste-t falha — mas o `scorecard` não alimenta nenhuma decisão, e nenhum agente é ponderado ou silenciado por mau desempenho. Com o excesso de WAIT, a amostra cresce devagar. A prioridade não é "provar que há edge", é **medir**: ler fills/atas/`scorecard` de um período, classificar por regime, e só depois decidir se o problema é a estratégia, o risco, os dados ou a ausência de amostra.

---

## 10. Recomendações (ordem proposta, sem executar o backend)

1. **Medir primeiro:** ler `orders` (recusadas, por `reasons`), `fills`, `scorecard` e eventos `cycle_error` de um período — é o teste de H13/H1/H11/H24 e não exige rodar o serviço.
2. **Fixar a definição de rentabilidade líquida** (após taxa + slippage + *spread*) e proibir a exibição do `scorecard` bruto como "rentabilidade".
3. **Reconciliar simulado vs. backtest** (H26): correr a mesma estratégia nos dois motores sobre os mesmos candles em branch de pesquisa, ligando/desligando cada diferença.
4. **Testar o stop/take** (H15): *walk-forward* com stop adaptativo (ex.: 1× ATR) vs. fixo de 3%/6%, por regime.
5. **Registar a memória experimental** (§7) a partir de agora — sem ela, cada investigação futura recomeça do zero.
6. **Não promover nada ao sistema oficial** sem os critérios do §7.8.

---

## 11. Limitações e próximos passos

- **Limitação central:** nenhuma hipótese de ocorrência (H1, H11, H17, H24, H25) pode ser decidida sem dados de execução ou acesso ao frontend. Este documento é um **mapa de hipóteses com grau de evidência**, não um diagnóstico de causa raiz.
- **Próximo passo imediato:** a leitura dos registos (recomendação 1) — que é trabalho de auditoria de dados, não de execução de código.
- **Documentos companion:** `REAL_DATA_AUDIT.md` (dados reais vs. simulados) e `DATA_QUALITY.md` (completude, atraso, duplicação, consistência, rastreabilidade), no mesmo diretório.

---

*Fim de LOSS_INVESTIGATION.md — Fase 05. Nenhum código do repositório foi executado. Nenhum número de resultado financeiro foi afirmado. Branch `muse/quant-research-lab` existe desde 13/12/2026; este documento permanece em staging, sem push.*
