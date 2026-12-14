# AGENT_MATRIX_05_2 — Matriz individual dos 24 agentes (Fase 05.2)

**Projeto:** Palácio Quant AI — Palácio Digital, Isaac Ariel (GitHub `zaacariel222`)
**Trabalhador:** W1 — Auditoria completa dos 24 agentes — Fase 05.2 do Quant Research Lab
**Data:** 13/12/2026
**Base auditada:** repositório `zaacariel222/palacio-quant-ai`, branch `muse/quant-research-lab`, head `7dfdd3e`
**Documento anterior corrigido/continuado:** `~/workspace/quant-research-lab/AGENT_AUDIT.md` (Fase 05) e `LOSS_INVESTIGATION.md` — este documento **não reinicia** o trabalho: relê integralmente os arquivos que a Fase 05 não tinha lido (`pipeline.py` e os demais da §0.1) e corrige as contagens da Fase 05 (§2).
**Método:** apenas análise estática por leitura de texto via API do GitHub (`get_file_contents`). Não foi executado código do repositório, não houve clone, `pip install`, `pytest`, Docker, scripts ou hooks, e nenhum `git` foi rodado dentro de `~/workspace/palacio-quant-ai`. Nenhum push, nenhuma modificação em `main`, nenhum merge.
**Âmbito:** somente pesquisa/simulação. Nenhuma credencial foi exposta, nenhum serviço pago foi contratado, nenhum dinheiro real foi usado. Não há promessa de rentabilidade neste documento.

> Regra de leitura: tudo o que não foi verificado em arquivo lido está marcado como **não verificado**. Nenhum resultado financeiro, métrica de agente ou desempenho foi inventado. Não há, nos arquivos lidos, logs de produção, atas de reuniões reais nem resultados de backtest executados — portanto não há números de desempenho a reportar. Números citados são parâmetros de configuração ou constantes do código, identificados como tal.

## 0. Arquivos lidos (51) e arquivos 404

**Todos os 51 arquivos solicitados foram lidos com sucesso (`ok: true`). Nenhum deu 404.**

| Grupo | Arquivos lidos (ref `muse/quant-research-lab`) |
|---|---|
| Configs dos 24 agentes | `config/agents/01_atlas.yaml` … `config/agents/24_auditor.yaml` (24 arquivos) |
| Orquestração | `src/palacio/orchestrator/pipeline.py`, `analysts.py`, `cycle.py`, `graph.py` |
| Registro / IA | `src/palacio/agents/registry.py`, `src/palacio/ai/gateway.py`, `src/palacio/ai/providers.py` |
| Simulação / persistência | `src/palacio/simulation/broker.py`, `src/palacio/store.py`, `src/palacio/db.py` |
| Risco | `src/palacio/risk/engine.py`, `risk/verifier.py`, `risk/limits.py` |
| Quant / backtest / avaliação | `src/palacio/backtest/engine.py`, `src/palacio/quant/indicators.py`, `quant/monte_carlo.py`, `quant/neural.py`, `src/palacio/evaluation.py`, `src/palacio/research.py` |
| Serviço / dados | `src/palacio/service.py`, `src/palacio/data/binance.py`, `data/validation.py`, `data/intelligence.py`, `data/stream.py` |
| Configuração | `config/models.yaml`, `config/risk_limits.yaml`, `config/universal_rules.md` |

SHAs (12 primeiros caracteres, conforme devolvido pela API) — prova de leitura no ref `muse/quant-research-lab`: `pipeline.py 92ba54f2c63c`, `analysts.py ef700c5bea25`, `registry.py f15219ab9a62`, `cycle.py 79455575af1f`, `graph.py 425f706f88e5`, `gateway.py 08dda9c4d98e`, `providers.py 843fbd759b34`, `broker.py 7210d63ffb28`, `store.py fcf45d9a9df0`, `risk/engine.py e953c9d078a8`, `risk/verifier.py 1363a1c42edb`, `risk/limits.py 8b71aba47b77`, `backtest/engine.py 158bc361e904`, `quant/indicators.py 00b32329a2b7`, `quant/monte_carlo.py 14d4d9dac58c`, `quant/neural.py 61c004d793c5`, `evaluation.py 2a48e12c819f`, `research.py 66349a52874d`, `service.py 8cb505b0480e`, `data/binance.py cd9abed4576a`, `data/validation.py f6b3ccc4c326`, `data/intelligence.py 61c614d2764a`, `data/stream.py 5b2b7e341541`, `db.py f0c33e8d133b`, `models.yaml aec60910d5df`, `risk_limits.yaml 41262bc2b484`, `universal_rules.md 025539438217`. YAMLs 01–24: `01 ddcbeae2478c`, `02 a212e0ad44ce`, `03 1b1c92758415`, `04 1d8ed8d7f2b2`, `05 40bb10a5818d`, `06 dcab899509a1`, `07 f370e8859d6b`, `08 d5a270b53b4b`, `09 b16deadd1c5e`, `10 51434d031055`, `11 168f3b556f88`, `12 a553ea8dd81a`, `13 b5df4acaca6c`, `14 b0fd44690808`, `15 f55fa2ac20aa`, `16 4279997c7ff1`, `17 7c847f9df635`, `18 42b8b3a141d6`, `19 2e13a163aecd`, `20 494ed1249c57`, `21 7d93da90e3c2`, `22 2f629e00c398`, `23 0843a1bdf20f`, `24 99b21a8aa2c0`.

**404: nenhum.** (O frontend `zaacariel222/palacio-quant-ai-9174984f` continua **não verificado** — 404 na Fase 05 — e não faz parte desta tarefa.)

**Diferença para a Fase 05:** a Fase 05 não tinha lido `pipeline.py` (nem `broker.py`, `store.py`, `risk/*`, `backtest/*`, `quant/*`, `service.py`, `data/*`, `evaluation.py`, `research.py`, `db.py`). Por isso, várias afirmações da Fase 05 marcadas como "não verificado" ficam agora verificadas — e duas ficam corrigidas (ver §1.3 e §2): (a) SUPERVISOR/STRATEGIST/MAGNUS/CHALLENGER **têm** implementação de fluxo no `pipeline.py` (`_council`/`_ai`), embora não tenham função em `analysts.py`; (b) EXECUTOR/AUDITOR **têm** relatórios sintéticos no `pipeline.py` (`execute()`/`record()`), embora não decidam nem executem nada por si.

## 1. Os dois fluxos de decisão — ciclo mínimo vs. ciclo completo

Confundir os dois fluxos é a fonte mais comum de leitura errada do sistema. Eles coexistem no código e têm participantes, regras e garantias diferentes.

### 1.1. Ciclo mínimo de demonstração — `orchestrator/cycle.py` (109 linhas)

Docstring literal: *"Ciclo de análise mínimo, com REGRAS DETERMINÍSTICAS (sem IA generativa). Participam apenas ATLAS, TREND, CHALLENGER e MAGNUS. Os demais agentes estão configurados, mas não implementados, e por isso não aparecem na ata."*

| Passo | O que acontece | Evidência |
|---|---|---|
| ATLAS | Relatório de preço + ATR (`atr(high, low, closes)`, volatilidade %) — **reimplementado aqui**, não é a função `analysts.atlas` | `cycle.py:run_cycle`, `atlas = AgentReport(...)` |
| TREND | SMA10 vs SMA30 (`BUY`/`SELL`/`WAIT`) — **reimplementado aqui**, sem o ADX de `analysts.trend` | `cycle.py`, `fast, slow = sma(closes, 10), sma(closes, 30)` |
| CHALLENGER | Lista determinística de objeções: preço abaixo da SMA100; volume do último candle abaixo da média de 20; ou "sem 100 candles" | `cycle.py`, `objections = []` |
| MAGNUS | **Não decide.** A decisão já foi tomada por regras antes dele existir no fluxo; MAGNUS é apenas um `AgentReport(summary=f"{action}: {rationale}")` criado **depois** da decisão, para memória. Atenção: `Meeting.reports` contém só 3 relatórios (ATLAS, TREND, CHALLENGER) — MAGNUS **não está na ata**, só na memória (`store.remember`) | `cycle.py`, `meeting = Meeting(reports=reports...)`, `for report in (*reports, AgentReport(agent="MAGNUS"...)): store.remember(...)` |
| Decisão | `CLOSE` se há posição e TREND=`SELL`; `HOLD` se há posição; `BUY` se TREND=`BUY` e zero objeções (quantidade = metade do limite por ativo sobre o caixa); senão `WAIT` ("evidência insuficiente ou contestada"). Validade 60 s | `cycle.py`, `Decision(... valid_until=now + 60s)` |
| Execução | `broker.execute(decision, quotes, now)` direto, com motor de risco + verificador; sem EXECUTOR identificável | `cycle.py`, `broker.execute` |
| IA | **Nenhuma.** Nenhuma chamada ao gateway | `cycle.py` não importa `gateway` nem `registry.AI_AGENTS` |

### 1.2. Ciclo completo de produção — `orchestrator/pipeline.py` (293 linhas) + `service.py`

`Pipeline.STAGES = ("validate", "analyze", "consolidate", "challenge", "strategize", "decide", "execute", "record")` (`pipeline.py:Pipeline`). `graph.py` apenas embrulha estes mesmos 8 estágios num grafo LangGraph (dependência opcional); `service.py` tenta importar `build_graph` e, se falhar (`ImportError`), usa o pipeline sequencial — o grafo **não acrescenta agentes nem estágios**.

| Estágio | Quem participa (de facto) | O que acontece | Evidência |
|---|---|---|---|
| `validate` | — (código) | Exige candles e cotação do símbolo; exige cotação de cada posição aberta; `broker.mark(quotes)`; abre a reunião (`office.meeting_started`) | `pipeline.py:validate` |
| `analyze` | **18 agentes de campo, em paralelo** (`ThreadPoolExecutor(max_workers=6)`): as 16 funções de `ANALYSTS` + ORACLE + PULSE. Cada um envolto em `_safe` (exceção vira `missing` + log `agent_error`, sem derrubar o ciclo) | `pipeline.py:analyze`; `FIELD_AGENTS = tuple(fn.__name__.upper() for fn in ANALYSTS) + ("ORACLE", "PULSE")` |  |
| `consolidate` | SUPERVISOR (via `_council`) | Recebe os 18 relatórios de campo + memória coletiva (últimos 3 registos de `_COLETIVA`); chama o LLM via `_ai` — ou devolve `missing("desconectado")` se o gateway não estiver conectado | `pipeline.py:consolidate`, `_council`, `HIERARCHY["SUPERVISOR"] = FIELD_AGENTS` |
| `challenge` | CHALLENGER | Com `rules_fallback` e sem IA: relatório sintético por regras agregando **todas** as objeções dos relatórios (`objections` de cada um). Sem fallback e sem IA: `_council` → `missing("desconectado")` | `pipeline.py:challenge`; `HIERARCHY["CHALLENGER"] = ("SUPERVISOR", *FIELD_AGENTS)` |
| `strategize` | STRATEGIST (via `_council`) | Recebe SUPERVISOR + CHALLENGER + 4 de risco; LLM ou `missing` | `pipeline.py:strategize`; `HIERARCHY["STRATEGIST"]` |
| `decide` | MAGNUS (via `_council`, ou por regras) | Sem IA e sem `rules_fallback`: `magnus.status != "ok"` → `action = WAIT`. Com `rules_fallback` e sem IA: decisão por regras (sinal TREND + objeções CHALLENGER). Com IA: `action = magnus.signal` (resposta LLM). **Travas de código sobre a IA:** BUY com posição → HOLD; SELL/CLOSE sem posição → WAIT; BUY vetado se CHALLENGER `status != "ok"` **ou** SENTINEL tiver objeções. Quantidade BUY: `budget = cash × max_position_fraction / 2`, arredondada para baixo a 6 casas; quantidade zero → WAIT. Validade 180 s; `dedupe_key = symbol:interval:open_time:action` | `pipeline.py:decide` |
| `execute` | **Código, não o agente EXECUTOR.** `broker.execute(decision, quotes, now)` — com `ctx.refresh()` das cotações antes de executar (a análise com IA demora; o preço é revalidado). O "EXECUTOR" é só um relatório sintético com o texto do resultado | `pipeline.py:execute`; `broker.py:execute` (deduplicação → risco → projeção → `verifier.verify` → gravação atómica) |
| `record` | AUDITOR (relatório sintético) + `Store` | Conta relatórios válidos e lista "sem contribuição"; grava a ata (`store.log("meeting", ...)`); **grava memória**: cada relatório `status == "ok"` vira `store.remember(agente, resumo[:500])` e a decisão vira `remember(_COLETIVA, ...[:400])` | `pipeline.py:record` |

**Quem alimenta o quê no pipeline (HIERARCHY, `pipeline.py`):**

- SUPERVISOR ouve: 18 de campo (16 `ANALYSTS` + ORACLE + PULSE).
- CHALLENGER ouve: SUPERVISOR + 18 de campo.
- STRATEGIST ouve: SUPERVISOR + CHALLENGER + GUARDIAN + CAPITAL + SHIELD + SENTINEL.
- MAGNUS ouve: SUPERVISOR + CHALLENGER + STRATEGIST + GUARDIAN + CAPITAL + SHIELD + SENTINEL.
- EXECUTOR "ouve" MAGNUS e AUDITOR "ouve" EXECUTOR apenas em `hierarchy_messages` (registo de auditoria de quem entregou a quem) — **não é fluxo de dados**: EXECUTOR e AUDITOR recebem a lista de relatórios/resultado, não relatórios uns dos outros para decidir.

**Serviço contínuo (`service.py`):** `Service._analyse` corre **uma análise por símbolo a cada novo candle fechado** (marca `last:{symbol}:{interval}` antes de orquestrar, para não operar o mesmo candle duas vezes); constrói o `Context` com candles do `CandleCache`, cotações (`_requote`), pares (`_peers`, 300 candles dos outros símbolos), livro (`_book`, `client.depth`, `None` se falhar), e fontes públicas **só se `PALACIO_PUBLIC_SOURCES=1`** — por defeito `intelligence=None`, logo `news=[]`, `social=[]`, `onchain=None`, `macro=None` (`service.py:92`, `_analyse`). `protect()` (stop-loss 3% / take-profit 6% / liquidação) corre numa thread própria a cada `PALACIO_MONITOR_SECONDS` (defeito 5 s) e a docstring de `broker.protect` é explícita: *"Regra de código: nenhum agente participa ou impede."* O `Lease` (`db.py:Lease`, `service.py`) impede dois processos de operarem a mesma carteira.

### 1.3. Correções à Fase 05 que a leitura do `pipeline.py` impõe

1. **SUPERVISOR, STRATEGIST, MAGNUS e CHALLENGER não são "só configuração" no sistema completo** — são "só configuração *em `analysts.py`*". No `pipeline.py` têm fluxo real (`_council` → `_ai` → `Gateway.ask`), com entrada definida (`HIERARCHY`), memória lida (`shared_memory` + memória própria via gateway) e saída registada na ata. O que continua sem implementação é o *conteúdo* da consolidação/contestação/estratégia/decisão por LLM: ele vive no prompt + no modelo, não em código — e a conexão ao vivo continua **não verificada** (§4.4).
2. **EXECUTOR e AUDITOR produzem relatórios em todas as reuniões do pipeline** (sintéticos, de 1 frase) — mas não executam nem auditam nada por si: a execução é do `broker.py` e a "auditoria" é uma contagem. A Fase 05 dizia que não tinham "nenhuma implementação nos arquivos lidos"; correto é: não têm função de agente nem lógica própria — têm apenas um carimbo no pipeline.
3. **O risco `oracle()`/`pulse()` acederem a lista vazia (`ctx.news[0]` / `ctx.social[0]`) está mitigado no pipeline**: `_external` só chama o fallback por regras se `items` for não vazio; sem itens devolve `missing`. A chamada direta fora do pipeline continua sem essa guarda — **não verificado** se existe outro chamador.
4. **A rota `default` de `models.yaml` é código morto na prática**: `Gateway.route()` devolve `[]` para qualquer agente fora de `AI_AGENTS` **antes** de consultar a rota (`gateway.py:route`). Logo Grok/OpenAI/Gemini, que só constam na rota `default`, nunca são usados por nenhum agente — nem sequer como fallback.

## 2. CORREÇÃO das contagens da Fase 05 — categorias principais mutuamente exclusivas

### 2.1. O erro da Fase 05

`AGENT_AUDIT.md` §5.1 somava **6 (IA) + 9 (matemática) + 4 (estatística) + 5 (regras) + 5 (só-configuração) = 29 para 24 agentes**. O erro: as cinco categorias misturavam **dois eixos diferentes** — *natureza do cálculo* (matemática/estatística/regras) e *estado de implementação* (IA por desenho / só-configuração) — e um mesmo agente podia cair em duas. Cinco agentes foram contados duas vezes (ver reconciliação em §2.3). A categoria "regras (fallback) fora de `ANALYSTS`" (ORACLE, PULSE, 2 agentes) foi corretamente excluída da soma na Fase 05 — era a única sobreposição assinalada — mas as outras quatro sobreposições não foram.

### 2.2. Categorias PRINCIPAIS (mutuamente exclusivas — cada agente contado exatamente uma vez)

Critério principal: **o que existe em código lido para o agente** (`analysts.py` → `pipeline.py`/`cycle.py` → só YAML). Dentro da categoria P1, a subdivisão segue a classificação de `registry.py:intelligence()`.

| # | Categoria principal | Agentes | N |
|---|---|---|---|
| P1a | **Função de cálculo matemático determinístico em `ANALYSTS`** (`analysts.py`, tupla `ANALYSTS`; `registry.py:intelligence()` = `mathematical`) | ATLAS, VISION, TREND, VOLUME, FLOW, LEVELS, GUARDIAN, CAPITAL, SHIELD | **9** |
| P1b | **Função de cálculo estatístico em `ANALYSTS`** (`intelligence()` = `statistical`) | EINSTEIN, CHRONOS, MULTIVERSE, NEURAL | **4** |
| P1c | **Função por regras determinísticas em `ANALYSTS`** (`intelligence()` = `deterministic_rules`) | LEVIATHAN, MACRO, SENTINEL | **3** |
| P2 | **Função de fallback por regras fora de `ANALYSTS`, com rota de IA** (existe `oracle()`/`pulse()` em `analysts.py`, mas não entram em `ANALYSTS`; o pipeline chama-as só quando não há IA conectada e há dados externos) | ORACLE, PULSE | **2** |
| P3 | **Sem função em `analysts.py`, com substituto determinístico em `cycle.py` e/ou `pipeline.py`** (CHALLENGER: objeções por regras no ciclo mínimo e no `challenge()` com `rules_fallback`; MAGNUS: decisão por regras no `decide()` com `rules_fallback` e carimbo no ciclo mínimo) | CHALLENGER, MAGNUS | **2** |
| P4 | **Sem função em `analysts.py` e sem substituto de decisão — só YAML + relatório sintético de 1 frase no `pipeline.py`** (SUPERVISOR e STRATEGIST só existem via `_council`→LLM; EXECUTOR e AUDITOR só existem como carimbo em `execute()`/`record()`) | SUPERVISOR, STRATEGIST, EXECUTOR, AUDITOR | **4** |
| | **TOTAL** | | **24** |

Verificação: 9 + 4 + 3 + 2 + 2 + 4 = **24**. Nenhum agente aparece em duas linhas: P1 é "tem função em `ANALYSTS`", P2 é "tem função fora de `ANALYSTS`", P3/P4 é "não tem função" (distinguidos por terem ou não substituto determinístico).

### 2.3. Tabela de reconciliação com a Fase 05

| Categoria da Fase 05 (§5.1) | N (Fase 05) | Para onde vai cada agente na correção | Sobreposição que inflacionava a soma |
|---|---|---|---|
| IA real por desenho (6) | 6 | ORACLE, PULSE → **P2**; CHALLENGER, MAGNUS → **P3**; SUPERVISOR, STRATEGIST → **P4** | 3 agentes (SUPERVISOR, STRATEGIST, MAGNUS) estavam também em "só-configuração" |
| Matemática (9) | 9 | Todos → **P1a** (sem alteração) | nenhuma |
| Estatística (4) | 4 | Todos → **P1b** (sem alteração) | nenhuma |
| Regras (5 = 3 em `ANALYSTS` + 2 sem função) | 5 | LEVIATHAN, MACRO, SENTINEL → **P1c**; EXECUTOR, AUDITOR → **P4** | 2 agentes (EXECUTOR, AUDITOR) estavam também em "só-configuração" |
| Só-configuração (5 + 1 parcial) | 5 | SUPERVISOR, STRATEGIST → **P4**; EXECUTOR, AUDITOR → **P4**; MAGNUS → **P3** (o "+1 parcial", CHALLENGER, vai para **P3**) | estes 5 já estavam contados em IA (3) ou Regras (2) |
| **Soma Fase 05** | **29** | **Soma corrigida: 24** | **Excesso de 5 = 3 (IA ∩ só-config) + 2 (regras ∩ só-config)** |

Os 5 agentes contados duas vezes na Fase 05: **SUPERVISOR, STRATEGIST, MAGNUS** (IA + só-config) e **EXECUTOR, AUDITOR** (regras por classificação + só-config). CHALLENGER, assinalado como "+1 parcial" na Fase 05, não entrava na soma de 29 — na correção vai para P3, sem dupla contagem. ORACLE e PULSE continuam contados uma única vez (P2); a Fase 05 já os excluía corretamente da dupla contagem como "fallback".

### 2.4. Categorias SECUNDÁRIAS (não exclusivas — **não somar**)

Estas categorias cruzam a tabela principal por um segundo eixo. Um agente pode pertencer a várias; os totais abaixo **não** somam 24, por desenho.

| Categoria secundária | Agentes | N | Nota |
|---|---|---|---|
| S1. IA por desenho (`registry.py:AI_AGENTS` + rota em `models.yaml`) | ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS | 6 | Conexão ao vivo **não verificada** (§4.4) |
| S2. Em `ANALYSTS` (campo do pipeline) | ATLAS, LEVIATHAN, MACRO, VISION, TREND, VOLUME, FLOW, LEVELS, EINSTEIN, CHRONOS, MULTIVERSE, NEURAL, GUARDIAN, CAPITAL, SHIELD, SENTINEL | 16 | P1a+P1b+P1c |
| S3. Com função em `analysts.py` (em ou fora de `ANALYSTS`) | Os 16 de S2 + ORACLE, PULSE | 18 | P1+P2 |
| S4. Nomeados no ciclo mínimo (`cycle.py`) | ATLAS, TREND, CHALLENGER, MAGNUS | 4 | Mas MAGNUS não está em `Meeting.reports` (§1.1) |
| S5. Produzem relatório de campo no pipeline | Os 18 de S3 | 18 | Via `analyze()` |
| S6. Produzem relatório de conselho no pipeline | SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS | 4 | Via `_council`/`_ai` (LLM) ou `missing` / regras |
| S7. Produzem relatório sintético no pipeline | EXECUTOR, AUDITOR | 2 | 1 frase cada; sem lógica própria |
| S8. Têm veto codificado sobre BUY em `pipeline.decide()` | CHALLENGER (`status != "ok"`), SENTINEL (objeções) | 2 | Mais as travas de código (posição, validade — §1.2) |
| S9. Emitem sinal BUY/SELL que alimenta decisão por regras ou julgamento | TREND (regras + julgamento); ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS (só julgamento, via LLM, se conectados) | 1 + 6 | Os outros 17 emitem `WAIT` por omissão (`AgentReport` default) e nunca são julgados em `evaluation.py:record_signals` |
| S10. Escrevem memória no pipeline (`record()`, se `status == "ok"`) | Até 22 nomes (18 de campo + 4 de conselho + EXECUTOR + AUDITOR) | ≤22 | Escrever ≠ ler (§4.5) |
| S11. Lêem memória (própria e/ou coletiva) | Só os 6 de S1, e só quando conectados (via `gateway.ask` / `_council`) | 6 | Os 18 de cálculo/regras nunca lêem memória |
| S12. Dependem de fontes públicas gratuitas (só existem se `PALACIO_PUBLIC_SOURCES=1`) | ORACLE, PULSE, LEVIATHAN, MACRO | 4 | Por defeito devolvem `missing`/`desconectado` |
| S13. Dependem de livro de ofertas (`ctx.book`) | FLOW | 1 | `None` se `client.depth` falhar |
| S14. Classificados `deterministic_rules` em `registry.py` | LEVIATHAN, MACRO, EXECUTOR, AUDITOR, SENTINEL | 5 | EXECUTOR/AUDITOR não têm função — a classificação é declarativa |

## 3. Matriz individual dos 24 agentes

Legenda das colunas: **Prim.** = categoria principal (§2.2). **IA** = IA por desenho (rota + gateway; conexão ao vivo **não verificada**). **Ciclo mín.** = participa do ciclo mínimo. **Pipeline** = como participa do ciclo completo. **Memória** = escreve (E) / lê (L). **Incompleto?** = o que o prompt promete sem implementação no código lido. Cada célula cita arquivo e evidência; "não verificado" marca o que o código lido não estabelece.

| # | Agente | Prim. | IA | Ciclo mín. | Pipeline (efetivo?) | Memória | Incompleto? |
|---|---|---|---|---|---|---|---|
| 01 | ATLAS | P1a | Não | **Sim** (reimplementado) | Campo em `analyze()`; texto p/ conselho + evidência FACT na decisão | E; não lê | Regimes, anomalias, spread: sem implementação |
| 02 | ORACLE | P2 | Sim | Não | Campo via `_external`; LLM se conectado, fallback regras se há notícias, `missing` se não há | E; L (3) só se conectado | Autenticidade, confiabilidade, impacto: só no LLM |
| 03 | PULSE | P2 | Sim | Não | Campo via `_external`; igual a ORACLE | E; L (3) só se conectado | X/Reddit/manipulação: só 1 índice agregado |
| 04 | LEVIATHAN | P1c | Não | Não | Campo em `analyze()`; texto p/ conselho | E; não lê | Carteiras, concentração, fluxos de corretora: não |
| 05 | MACRO | P1c | Não | Não | Campo em `analyze()`; texto p/ conselho | E; não lê | Dólar, Fed, calendário, liquidez global: não |
| 06 | VISION | P1a | Não | Não | Campo em `analyze()`; texto p/ conselho | E; não lê | Estrutura de mercado, outros padrões: não |
| 07 | TREND | P1a | Não | **Sim** (reimplementado) | Campo; **único sinal lido pela decisão por regras**; julgado em `evaluation.py` | E; não lê | "Curto/médio/longo prazo" = SMA 10/30/100 |
| 08 | VOLUME | P1a | Não | Não (só a sua objeção, reescrita) | Campo; objeção só vira veto em `rules_fallback` (agregada a CHALLENGER) | E; não lê | Volume financeiro em valor: não |
| 09 | FLOW | P1a | Não | Não | Campo; `missing` sem livro | E; não lê | Só spread + desequilíbrio |
| 10 | LEVELS | P1a | Não | Não | Campo; texto p/ conselho | E; não lê | Consolidação: não detetada explicitamente |
| 11 | EINSTEIN | P1b | Não | Não | Campo; texto p/ conselho; veredito **não veta** | E; não lê | Distribuição, volatilidade realizada, regimes: não |
| 12 | CHRONOS | P1b | Não | Não | Campo; texto HYPOTHESIS p/ conselho | E; não lê | Taxas/slippage/fora da amostra: não nesta função |
| 13 | MULTIVERSE | P1b | Não | Não | Campo; texto PREDICTION p/ conselho | E; não lê | Simula só retornos dos trades SMA 10/30 |
| 14 | NEURAL | P1b | Não | Não | Campo; texto PREDICTION p/ conselho; aviso "não usar" **não veta** | E; não lê | Comparação de modelos, calibração, degradação: não |
| 15 | GUARDIAN | P1a | Não | Não | Campo; objeção **não lida** por `decide()` (só texto/agregada em regras) | E; não lê | Não solicita bloqueio; `risk_halt` não invocada |
| 16 | CAPITAL | P1a | Não | Não | Campo; texto de 1 linha p/ conselho | E; não lê | Distribuição por ativo, concentração: não |
| 17 | SHIELD | P1a | Não | Não | Campo; texto PnL p/ conselho | E; não lê | Limites/proteção: não monitorizados aqui |
| 18 | SENTINEL | P1c | Não | Não | Campo; **objeções vetam BUY** em `decide()` | E; não lê | APIs, saldos, duplicatas, anomalias: não |
| 19 | SUPERVISOR | P4 | Sim | Não | Conselho via `_council`; `missing` sem IA; sinal não lido | E; L (3+coletiva 3) só se conectado | Consolidação/ponderação: só no LLM |
| 20 | CHALLENGER | P3 | Sim | **Sim** (regras) | Conselho; objeções/status **vetam BUY**; regras em `challenge()` se fallback | E; L só se conectado (LLM) | Contestação LLM: não verificada |
| 21 | STRATEGIST | P4 | Sim | Não | Conselho via `_council`; `missing` sem IA; sinal não lido | E; L (3+coletiva 3) só se conectado | Comparação de oportunidades: só no LLM |
| 22 | MAGNUS | P3 | Sim | **Sim** (carimbo) | **Decide** (LLM, ou regras se fallback, ou WAIT se nada) | E; L (5+coletiva 3) só se conectado | Ponderação LLM: não verificada |
| 23 | EXECUTOR | P4 | Não | Não | **Não executa**: relatório sintético em `execute()`; a execução é `broker.execute()` | E; não lê | Ordens/cancelamentos/conciliação: é o `broker.py` |
| 24 | AUDITOR | P4 | Não | Não | **Não audita**: relatório sintético em `record()` (contagem) | E; não lê | Investigação de perdas, desempenho por agente, relatórios periódicos: não |

### 3.1. Fichas individuais (as 8 perguntas por agente)

**Como ler cada ficha:** *Só-config?* / *Implementação* / *IA preparada?* / *Participa efetivamente? (em qual fluxo)* / *Recebe informações de quem?* / *Produz o que ninguém usa?* / *Duplica quem?* / *Memória funcional?* / *Incompleto?*

#### 01 — ATLAS (mercado · Diretor de monitoramento de mercado) — P1a
- **Só-config?** Não. Função `atlas(ctx)` em `analysts.py`, em `ANALYSTS`.
- **Implementação:** matemática — exige ≥ 25 candles; variação % em 24 candles + ATR (`quant/indicators.py:atr`); correlação de Pearson com pares só se ≥ 30 pares de retornos sobrepostos (`analysts.py:_correlation`).
- **IA preparada?** Não — fora de `AI_AGENTS` (`registry.py`); `Gateway.configure` recusaria configurá-lo ("este agente não usa IA").
- **Participa efetivamente?** Sim, nos dois fluxos — mas de forma diferente: no pipeline, relatório de campo em `analyze()`; no ciclo mínimo, **reimplementado** em `cycle.py` (preço + ATR, sem correlação).
- **Recebe de quem?** `ctx.candles` (Binance, via `service._candles`) e `ctx.peers` (`service._peers`: fechos dos outros símbolos, 300 candles). Ferramenta declarada: `market_data` (`01_atlas.yaml`).
- **Produz o que ninguém usa?** Em parte: o texto e a evidência FACT entram na decisão (`decide`: `facts` de todos os relatórios) e no input do conselho; mas o seu `signal` é `WAIT` por omissão, logo **nunca é julgado** por `evaluation.py:record_signals` (só regista BUY/SELL). A correlação só aparece se houver pares suficientes.
- **Duplica quem?** EINSTEIN (correlação/regimes), VISION/TREND (leitura de preço), VOLUME (volume/liquidez). É o único que olha para *vários* ativos.
- **Memória funcional?** Escreve (`pipeline.record`: `remember("ATLAS", resumo[:500])`, se `status == "ok"`; no ciclo, `remember` do resumo). **Nunca lê**: nenhum código lê a memória de ATLAS (`store.recall` só é chamado por `gateway._user` — só agentes de IA — e para `_COLETIVA` no `_council`).
- **Incompleto?** Sim: o prompt promete regimes, movimentos anormais e spread — nenhum tem implementação; "entregar lista de ativos" não acontece (o relatório é sobre o símbolo do ciclo, não uma lista de mercado).

#### 02 — ORACLE (mercado · Analista de notícias internacionais) — P2
- **Só-config?** Não — mas é o caso-limite: tem função (`oracle()` em `analysts.py`) **fora** de `ANALYSTS`, e rota de IA.
- **Implementação:** duas — (a) LLM via `pipeline._ai`/`gateway.ask` (resposta JSON `AIAnswer`); (b) fallback por regras: conta manchetes por categoria e cita a mais recente (`analysts.py:oracle`).
- **IA preparada?** Sim, por desenho: `AI_AGENTS`, rota `["claude:claude-haiku-5-5", local]` (`models.yaml`), 500 tokens de saída, 100 000/dia, 3 memórias. Conexão ao vivo **não verificada** (§4.4).
- **Participa efetivamente?** Sim, no pipeline (`_external`): se conectado e há notícias → LLM; se desconectado e há notícias → fallback; se não há notícias → `missing("nenhuma fonte de dados integrada")`. Não participa do ciclo mínimo.
- **Recebe de quem?** `ctx.news` — `Intelligence.news()` (`data/intelligence.py`: RSS, até 12 manchetes com ≤ 24 h, TTL 1800 s). **Mas** `service.py` só cria `Intelligence` se `PALACIO_PUBLIC_SOURCES=1`; por defeito `news=[]` e ORACLE devolve sempre `missing`/desconectado.
- **Produz o que ninguém usa?** O seu `signal` (só no modo LLM) não é lido por `decide()` — só é julgado por `evaluation.py` se for BUY/SELL. O texto entra no input do conselho e nas evidências FACT da decisão.
- **Duplica quem?** Parcialmente PULSE (narrativa externa) e MACRO (bancos centrais). É o único com fonte externa de texto.
- **Memória funcional?** Escreve se `status == "ok"`; **lê a própria memória (3 entradas) só via `gateway._user`, quando conectado**.
- **Incompleto?** Sim: verificar autenticidade, classificar relevância/confiabilidade/atualidade/impacto — sem implementação fora do LLM; o fallback é triagem por palavras-chave (`data/intelligence.py:classify` + contagem) e declara-o ("triagem por palavras-chave, sem interpretação de conteúdo").

#### 03 — PULSE (mercado · Especialista em sentimento social) — P2
- **Só-config?** Não — igual a ORACLE: função `pulse()` fora de `ANALYSTS` + rota de IA.
- **Implementação:** duas — (a) LLM via `_ai`; (b) fallback por regras: lê **um único** índice agregado, `ctx.social[0]` (`analysts.py:pulse`).
- **IA preparada?** Sim, por desenho: rota `["claude:claude-haiku-5-5", local]`, 400 tokens de saída, 80 000/dia, 3 memórias. Conexão ao vivo **não verificada**.
- **Participa efetivamente?** Sim, no pipeline (`_external`), nas mesmas 3 condições de ORACLE. Não participa do ciclo mínimo.
- **Recebe de quem?** `ctx.social` — `Intelligence.social()` (`data/intelligence.py`): **um único** registo, Fear & Greed Index (`api.alternative.me`). Sem `PALACIO_PUBLIC_SOURCES=1`, `social=[]`.
- **Produz o que ninguém usa?** Como ORACLE: `signal` só julgado (se BUY/SELL no modo LLM); texto para o conselho e evidências.
- **Duplica quem?** Parcialmente ORACLE (narrativa) e ATLAS (movimentos anormais). É o agente com a evidência mais frágil do sistema: uma única métrica agregada.
- **Memória funcional?** Escreve se ok; lê 3 entradas só se conectado.
- **Incompleto?** Sim: X, Reddit, comunidades, buscas, campanhas coordenadas, deteção de manipulação — **nada** disto é lido no código; a incerteza declara-o ("um único índice agregado; redes sociais não são lidas").

#### 04 — LEVIATHAN (mercado · Analista de grandes investidores) — P1c
- **Só-config?** Não. Função `leviathan(ctx)` em `ANALYSTS`.
- **Implementação:** regras — se `onchain` é nulo, `missing("fonte on-chain indisponível")`; senão reporta só `transactions_24h` e `btc_sent_24h` da rede Bitcoin (`analysts.py:leviathan`, `mode="regras"`).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo. Não participa do ciclo mínimo.
- **Recebe de quem?** `ctx.onchain` — `Intelligence.onchain()` (`api.blockchain.info/stats`); sem `PALACIO_PUBLIC_SOURCES=1`, `None` → sempre `missing`.
- **Produz o que ninguém usa?** Texto para o conselho + evidência FACT; `signal` WAIT (nunca julgado). A incerteza ("fluxo de corretoras exige fonte paga; não estimado") é a única parte que o conselho pode pesar.
- **Duplica quem?** Baixo; sobreposição temática com ATLAS (fluxos/liquidez) e FLOW (fluxo), mas com fonte distinta.
- **Memória funcional?** Escreve se ok; nunca lê.
- **Incompleto?** Sim: grandes transferências, fluxos de corretoras, concentração, carteiras públicas — sem implementação.

#### 05 — MACRO (mercado · Economista-chefe) — P1c
- **Só-config?** Não. Função `macro(ctx)` em `ANALYSTS`.
- **Implementação:** regras — se `macro` é nulo, `missing`; senão só CPI YoY EUA e juro médio das Treasury Bills (`analysts.py:macro`, `mode="regras"`).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo. Não participa do ciclo mínimo.
- **Recebe de quem?** `ctx.macro` — `Intelligence.macro()` (BLS `CUUR0000SA0` + Treasury FiscalData); sem `PALACIO_PUBLIC_SOURCES=1`, `None` → sempre `missing`.
- **Produz o que ninguém usa?** Texto para o conselho; `signal` WAIT (nunca julgado).
- **Duplica quem?** Parcialmente ORACLE (bancos centrais/notícias macro).
- **Memória funcional?** Escreve se ok; nunca lê.
- **Incompleto?** Sim: dólar, Fed, calendário de divulgações, liquidez global, relações entre mercados — sem implementação; incerteza declarada ("dado mensal, sem calendário de divulgações").

#### 06 — VISION (técnica · Especialista em gráficos) — P1a
- **Só-config?** Não. Função `vision(ctx)` em `ANALYSTS`.
- **Implementação:** matemática — só 2 padrões (engolfo de alta/baixa) nos últimos 2 candles, mais RSI, histograma MACD e bandas de Bollinger (`analysts.py:vision`, `quant/indicators.py`).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo. Não participa do ciclo mínimo.
- **Recebe de quem?** `ctx.candles` (Binance). Ferramentas declaradas: `market_data`, `indicators`.
- **Produz o que ninguém usa?** Texto para o conselho; `signal` WAIT (nunca julgado). É um dos 4 relatórios que descrevem o mesmo fecho de preço (ver §5).
- **Duplica quem?** **Alta** com TREND (tendência/momentum), LEVELS (estrutura/suportes) e VOLUME (confirmação). VISION e TREND partilham os mesmos indicadores de base.
- **Memória funcional?** Escreve se ok; nunca lê.
- **Incompleto?** Sim: "estrutura de mercado" e outros padrões além do engolfo — sem implementação.

#### 07 — TREND (técnica · Especialista em tendências) — P1a
- **Só-config?** Não. Função `trend(ctx)` em `ANALYSTS` **e** lógica duplicada em `cycle.py`.
- **Implementação:** matemática — SMA10 vs SMA30 (`BUY`/`SELL`/`WAIT`), ADX, objeção de divergência com a SMA100 (`analysts.py:trend`). É o **único agente de campo cujo `signal` alimenta diretamente a decisão** (modo regras).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, nos dois fluxos — e é o agente mais consequente do sistema: no pipeline com `rules_fallback`, `decide()` lê `by_name["TREND"].signal`; no ciclo mínimo, a decisão é `TREND + CHALLENGER`. Além disso é julgado por `evaluation.py` (horizonte 24 candles, mínimo 30 sinais para ser conclusivo).
- **Recebe de quem?** `ctx.candles`. Ferramentas: `market_data`, `indicators`.
- **Produz o que ninguém usa?** Não — o seu sinal é usado (regras) e julgado; o texto vai para o conselho. Mas no pipeline **com IA ligada**, o sinal de TREND **não** é lido por `decide()` — só o texto chega ao MAGNUS via conselho. Ou seja: com IA, TREND vira informante; sem IA (fallback), vira decisor.
- **Duplica quem?** **Alta e circular** com CHRONOS (que faz backtest exatamente da regra SMA 10/30 que TREND executa) e com VISION/LEVELS.
- **Memória funcional?** Escreve se ok (nos dois fluxos); nunca lê.
- **Incompleto?** Parcial: "curto/médio/longo prazo" reduzido a SMA 10/30/100; divergências registadas só contra a SMA100.

#### 08 — VOLUME (técnica · Especialista em volume) — P1a
- **Só-config?** Não. Função `volume(ctx)` em `ANALYSTS`.
- **Implementação:** matemática — rácio volume atual vs SMA20, OBV, VWAP(24); objeção "volume abaixo da média" se rácio < 1 (`analysts.py:volume`).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo. A sua objeção **não** é lida diretamente por `decide()`; só produz efeito de duas formas indiretas: (a) como texto no input do conselho LLM (efeito não verificado); (b) com `rules_fallback`, `challenge()` agrega **todas** as objeções dos relatórios no relatório CHALLENGER — e aí a objeção de volume bloqueia o BUY. No ciclo mínimo, a mesma regra existe reescrita em `cycle.py` ("volume não confirma o movimento"), sem chamar a função `volume()`.
- **Recebe de quem?** `ctx.candles` (volume). Ferramentas: `market_data`, `indicators`.
- **Produz o que ninguém usa?** Em modo LLM, a objeção só existe como texto; o `signal` é WAIT (nunca julgado).
- **Duplica quem?** Média com FLOW (liquidez) e ATLAS (volume/liquidez).
- **Memória funcional?** Escreve se ok; nunca lê.
- **Incompleto?** Parcial: "volume financeiro" sem valor monetário — só rácios e OBV/VWAP.

#### 09 — FLOW (técnica · Especialista em fluxo de ordens) — P1a
- **Só-config?** Não. Função `flow(ctx)` em `ANALYSTS`.
- **Implementação:** matemática — exige `book` com `bids`/`asks`; calcula spread e desequilíbrio do livro; `missing` ("livro de ofertas indisponível/inconsistente") caso contrário (`analysts.py:flow`).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo — **quando há livro**. A disponibilidade do livro em produção está **não verificada** (depende de `client.depth`, que `service._book` envolve em `try/except` e devolve `None` se falhar).
- **Recebe de quem?** `ctx.book` — `service._book` → `BinanceClient.depth(symbol)` (REST, `data/binance.py:depth`). Ferramenta declarada: `order_book`.
- **Produz o que ninguém usa?** Texto para o conselho; `signal` WAIT (nunca julgado). Se o livro está quase sempre indisponível, o relatório é quase sempre `missing` — ver teste de ablação (§6).
- **Duplica quem?** Média com VOLUME (liquidez/confirmação) e LEVIATHAN (fluxos), com fonte distinta (livro).
- **Memória funcional?** Escreve se ok; nunca lê. (Se `missing`, não escreve memória — `record()` só regista relatórios `status == "ok"`.)
- **Incompleto?** Parcial: só spread + desequilíbrio agregado; sem análise de profundidade por nível nem de fluxo agressor.

#### 10 — LEVELS (técnica · Especialista em níveis) — P1a
- **Só-config?** Não. Função `levels(ctx)` em `ANALYSTS`.
- **Implementação:** matemática — janela de 21 candles (excluindo o último): máximo = resistência, mínimo = suporte, Fibonacci 61,8%; estado "rompimento / perda de suporte / dentro da faixa" (`analysts.py:levels`).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo. Não participa do ciclo mínimo.
- **Recebe de quem?** `ctx.candles`. Ferramentas: `market_data`, `indicators`.
- **Produz o que ninguém usa?** Texto para o conselho; `signal` WAIT (nunca julgado). O estado "rompimento" **não veta nem autoriza nada** por código — só texto.
- **Duplica quem?** **Alta** com VISION (estrutura) e TREND (rompimento de tendência).
- **Memória funcional?** Escreve se ok; nunca lê.
- **Incompleto?** Parcial: consolidação não é detetada explicitamente (só inferível de "dentro da faixa").

#### 11 — EINSTEIN (quant · Cientista de dados quantitativos) — P1b
- **Só-config?** Não. Função `einstein(ctx)` em `ANALYSTS`.
- **Implementação:** estatística — exige ≥ 30 retornos; teste-t da média dos retornos, limiar |t| ≥ 1,96, "supondo independência" (hipótese que o próprio relatório enuncia) (`analysts.py:einstein`).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo. Não participa do ciclo mínimo.
- **Recebe de quem?** `ctx.candles` (retornos). Ferramentas: `market_data`, `statistics`.
- **Produz o que ninguém usa?** O veredito "não significativo" **não veta a compra** — é apenas texto no relatório; `signal` WAIT (nunca julgado). É um travão desenhado que não está ligado a nada.
- **Duplica quem?** Com ATLAS (correlação/regimes) e MULTIVERSE (distribuição/incerteza).
- **Memória funcional?** Escreve se ok; nunca lê.
- **Incompleto?** Sim: distribuição de retornos, volatilidade realizada e regimes — prometidos no prompt, sem implementação.

#### 12 — CHRONOS (quant · Especialista em backtesting) — P1b
- **Só-config?** Não. Função `chronos(ctx)` em `ANALYSTS`.
- **Implementação:** estatística — exige ≥ 100 candles; corre **um único** backtest (`run_backtest(sma_cross(10, 30))`, `backtest/engine.py`) e reporta retorno vs. comprar-e-manter e nº de operações, como `HYPOTHESIS`, com incerteza "dentro da amostra; não prevê o futuro" (`analysts.py:chronos`).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo. Não participa do ciclo mínimo.
- **Recebe de quem?** `ctx.candles`, `ctx.interval`. Ferramenta: `backtester`.
- **Produz o que ninguém usa?** Texto para o conselho; `signal` WAIT (nunca julgado). O número *in-sample* é exibido ao MAGNUS como evidência, apesar da incerteza declarada.
- **Duplica quem?** **Alta e circular** com TREND (mesma regra SMA 10/30) e MULTIVERSE (reexecuta o mesmo backtest para obter as operações).
- **Memória funcional?** Escreve se ok; nunca lê.
- **Incompleto?** Sim: taxas, slippage, latência, crises, fora da amostra, viés de sobrevivência, sobreajuste e vazamento — prometidos no prompt, **não aparecem nesta função**. Existem, em parte, em `research.py:evaluate()` (holdout 30%, walk-forward, Monte Carlo, sensibilidade a custos) — mas **nenhuma chamada a `research.evaluate()` foi encontrada nos arquivos lidos** (nem `pipeline.py`, nem `service.py`, nem `analysts.py` a importam).

#### 13 — MULTIVERSE (quant · Especialista em Monte Carlo) — P1b
- **Só-config?** Não. Função `multiverse(ctx)` em `ANALYSTS`.
- **Implementação:** estatística — se houver ≥ 10 operações do backtest SMA 10/30, corre `monte_carlo(..., simulations=10_000, seed=0)` (bootstrap em blocos, `block=3`, `quant/monte_carlo.py`); senão usa `market_scenarios` (p1/p99, prob. de queda) (`analysts.py:multiverse`).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo. Não participa do ciclo mínimo.
- **Recebe de quem?** `ctx.candles` (via `run_backtest`, que reexecuta o backtest SMA 10/30 — 2.ª execução do mesmo backtest no mesmo ciclo, a par de CHRONOS). Ferramenta: `monte_carlo`.
- **Produz o que ninguém usa?** Texto `PREDICTION` (prob. de perda, p5, drawdown p95) para o conselho; `signal` WAIT (nunca julgado). É o **único agente que quantifica cauda** — mas nenhuma trava de código lê a sua saída.
- **Duplica quem?** Com CHRONOS (mesma fonte: operações do SMA 10/30) e EINSTEIN (distribuição/incerteza).
- **Memória funcional?** Escreve se ok; nunca lê.
- **Incompleto?** Parcial: só simula sobre os retornos dos trades da SMA 10/30; `market_scenarios` "ignora dependência temporal e mudança de regime" (declarado em `monte_carlo.py`).

#### 14 — NEURAL (quant · Especialista em machine learning) — P1b
- **Só-config?** Não. Função `neural(ctx)` em `ANALYSTS`.
- **Implementação:** estatística (não IA generativa) — exige `MIN_CANDLES = 150`; corre `logistic_baseline(closes)` (`quant/neural.py`: regressão logística por gradiente descendente, 300 iterações, features RSI + SMA8/20 + retornos, normalização só com o treino, previsão do candle seguinte); reporta acerto no teste vs. acerto da maioria e `next_up_probability` (`analysts.py:neural`).
- **IA preparada?** Não — é o único agente com modelo preditivo treinado, mas o modelo é código, não LLM; fora de `AI_AGENTS`.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo. Não participa do ciclo mínimo.
- **Recebe de quem?** `ctx.candles`. Ferramentas: `market_data`, `model_training`.
- **Produz o que ninguém usa?** Texto `PREDICTION` para o conselho; a incerteza "não supera a referência; não usar" (quando sem edge) **não impede nada** — é só texto; `signal` WAIT (nunca julgado).
- **Duplica quem?** Com TREND (direção) e EINSTEIN (significância); é o único com modelo preditivo treinado.
- **Memória funcional?** Escreve se ok; nunca lê.
- **Incompleto?** Sim: comparação simples-vs-avançado, monitorização de degradação e calibração — sem implementação; incerteza declarada "não calibrada".

#### 15 — GUARDIAN (risco · Diretor de risco) — P1a
- **Só-config?** Não. Função `guardian(ctx)` em `ANALYSTS`.
- **Implementação:** matemática — património e drawdown vs. `peak_equity`; objeção "drawdown no limite" quando `drawdown >= limits.max_drawdown_pct` (10%) (`analysts.py:guardian`).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo — e é ouvido pelo STRATEGIST e pelo MAGNUS (`HIERARCHY`, `RISK_AGENTS`). A sua objeção **não** é lida por `decide()` (só CHALLENGER e SENTINEL o são); com `rules_fallback`, a objeção é agregada ao relatório CHALLENGER e aí bloqueia o BUY. Não participa do ciclo mínimo.
- **Recebe de quem?** `ctx.portfolio`, `ctx.quotes`, `ctx.limits` (`service._analyse` passa `broker.snapshot()`). Ferramentas declaradas: `portfolio_read`, `risk_halt` — mas **`risk_halt` não é invocada nesta função**.
- **Produz o que ninguém usa?** Em modo LLM, a objeção é só texto para o conselho. O travão real de drawdown vive no `risk/engine.py` (que recusa a ordem), não neste agente.
- **Duplica quem?** **Alta** com CAPITAL (exposição) e SHIELD (perdas/limites) — os três lêem o mesmo portfólio.
- **Memória funcional?** Escreve se ok; nunca lê.
- **Incompleto?** Sim: "solicitar bloqueios quando necessário" — não solicita bloqueio nenhum; só reporta. (Não alterar limites está correto por desenho.)

#### 16 — CAPITAL (risco · Gestor de capital) — P1a
- **Só-config?** Não. Função `capital(ctx)` em `ANALYSTS`.
- **Implementação:** matemática — **uma linha**: exposição % = (património − caixa)/património e nº de ativos (`analysts.py:capital`).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo; ouvido por STRATEGIST e MAGNUS. Não participa do ciclo mínimo. A quantidade da ordem deriva do caixa e do limite por ativo (`decide`), **não** de CAPITAL.
- **Recebe de quem?** `ctx.portfolio`, `ctx.quotes`. Ferramenta: `portfolio_read`.
- **Produz o que ninguém usa?** Texto para o conselho; `signal` WAIT (nunca julgado). Nenhuma etapa de código lê o seu relatório.
- **Duplica quem?** **Alta** com GUARDIAN e SHIELD (mesmo `portfolio_read`, mesmo património).
- **Memória funcional?** Escreve se ok; nunca lê.
- **Incompleto?** Sim: distribuição de recursos por ativo e concentração (HHI ou similar) — sem implementação.

#### 17 — SHIELD (risco · Especialista em proteção de posições) — P1a
- **Só-config?** Não. Função `shield(ctx)` em `ANALYSTS`.
- **Implementação:** matemática — se não há posição no símbolo, "sem posição"; senão, PnL % sobre o custo médio (`analysts.py:shield`).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo; ouvido por STRATEGIST e MAGNUS. Não participa do ciclo mínimo. O stop-loss/take-profit real é `broker.protect()` — **nenhum agente participa** (docstring de `broker.py:protect`).
- **Recebe de quem?** `ctx.portfolio`, `ctx.quotes`. Ferramentas: `portfolio_read`, `risk_halt` (não invocada).
- **Produz o que ninguém usa?** Texto para o conselho; `signal` WAIT (nunca julgado).
- **Duplica quem?** **Alta** com GUARDIAN (drawdown/limites) e CAPITAL (exposição).
- **Memória funcional?** Escreve se ok; nunca lê.
- **Incompleto?** Sim: monitorizar limites e mecanismos de proteção — sem implementação nesta função.

#### 18 — SENTINEL (risco · Diretor de segurança operacional) — P1c
- **Só-config?** Não. Função `sentinel(ctx)` em `ANALYSTS`.
- **Implementação:** regras — verifica lacunas nos últimos 200 candles (`find_gaps`, `data/binance.py`) e cotações atrasadas (`max_data_age_seconds` = 60 s) (`analysts.py:sentinel`).
- **IA preparada?** Não.
- **Participa efetivamente?** Sim, no pipeline, como relatório de campo — e é o **único agente de campo com veto codificado**: `decide()` transforma BUY em WAIT se `by_name["SENTINEL"].objections` for não vazio (`pipeline.py:decide`). Não participa do ciclo mínimo (o ciclo mínimo não verifica integridade de dados).
- **Recebe de quem?** `ctx.candles`, `ctx.quotes`, `ctx.limits`. Ferramentas: `health_read`, `risk_halt` (não invocada).
- **Produz o que ninguém usa?** Não — as objeções são lidas e vetam. O texto ("dados íntegros" ou lista de problemas) vai para o conselho.
- **Duplica quem?** Baixa hoje; sobreposição futura com o proposto ARGUS (27), que é a sua extensão para integridade de dados.
- **Memória funcional?** Escreve se ok; nunca lê.
- **Incompleto?** Sim: APIs indisponíveis, saldos divergentes, ordens duplicadas, erros e comportamentos anormais — **não são verificados nesta função** (a deduplicação de ordens é do `broker.py`/`store.py`, não do SENTINEL).

#### 19 — SUPERVISOR (executivo · Gerente-geral dos analistas) — P4
- **Só-config?** Em `analysts.py`, sim — sem função. No `pipeline.py`, **não**: tem fluxo real via `_council` (`pipeline.py:consolidate`).
- **Implementação:** só LLM (por desenho). Sem IA conectada, produz `missing("desconectado")` via `_ai` — e continua a constar da ata como "sem contribuição" (`record()`).
- **IA preparada?** Sim, por desenho: rota `["claude:claude-haiku-5-5", local]`, 700 tokens de saída, 150 000/dia, 3 memórias (`models.yaml`). Conexão ao vivo **não verificada**.
- **Participa efetivamente?** Sim, no pipeline, **se a IA estiver conectada**: recebe os 18 relatórios de campo + memória coletiva (3 registos) e devolve `AIAnswer`. Sem IA, participa como relatório `missing` — que conta para a contagem de "sem contribuição" do AUDITOR, mas não influencia a decisão (o MAGNUS, sem IA, decide WAIT na mesma). Não participa do ciclo mínimo.
- **Recebe de quem?** Dos 18 agentes de campo (`HIERARCHY["SUPERVISOR"] = FIELD_AGENTS`) + memória coletiva (`store.recall(_COLETIVA, 3)`).
- **Produz o que ninguém usa?** O seu `signal` não é lido por `decide()` — só é julgado por `evaluation.py` se for BUY/SELL. O seu texto é input do CHALLENGER, do STRATEGIST e do MAGNUS (se conectados). Sem IA ligada, **nada** do que "produz" (um `missing`) é usado — exceto a contagem do AUDITOR.
- **Duplica quem?** Com STRATEGIST e MAGNUS (três camadas LLM sobre os mesmos relatórios — risco de "lavagem de consenso") e com AUDITOR (revisão de qualidade).
- **Memória funcional?** Escreve se `status == "ok"` (só no modo LLM); **lê a própria memória (3 entradas, via `gateway._user`) e a coletiva (3 registos, via `_council`) — só quando conectado**.
- **Incompleto?** Sim: *como* consolida, pondera, deteta divergências/duplicados — **não existe em código**; vive no prompt + no modelo (não verificado).

#### 20 — CHALLENGER (executivo · Diretor de contestação estratégica) — P3
- **Só-config?** Em `analysts.py`, sim — sem função. Mas tem **três** implementações de fluxo: (a) LLM via `_council`; (b) regras no `pipeline.challenge()` com `rules_fallback` (agrega todas as objeções dos relatórios); (c) determinístico no ciclo mínimo (`cycle.py`).
- **Implementação:** LLM por desenho + substitutos determinísticos verificados.
- **IA preparada?** Sim, por desenho: rota `["claude:claude-sonnet-5-5", local]`, 700 tokens, 150 000/dia, 3 memórias. Conexão ao vivo **não verificada**.
- **Participa efetivamente?** Sim, nos dois fluxos — e é o único contrapeso do sistema: no pipeline, o seu `status` e as suas objeções **vetam BUY** (`decide()`); no ciclo mínimo, as objeções bloqueiam o BUY. Sem IA e sem `rules_fallback`, produz `missing("desconectado")` — e, como `status != "ok"`, **veta sempre o BUY** (efeito colateral: sem IA e sem fallback, nenhum BUY passa).
- **Recebe de quem?** SUPERVISOR + 18 de campo (`HIERARCHY["CHALLENGER"]`); no modo regras, recebe as objeções de todos os relatórios.
- **Produz o que ninguém usa?** Não — as objeções/status são lidos. O seu `signal` (modo LLM) não é lido por `decide()` — só julgado se BUY/SELL.
- **Duplica quem?** É o único contrapeso a SUPERVISOR/STRATEGIST/MAGNUS; sobreposição parcial com EINSTEIN (correlações falsas/significância).
- **Memória funcional?** Escreve se ok; lê própria (3) + coletiva (3) **só no modo LLM conectado**. No modo regras, não lê memória.
- **Incompleto?** Sim: a contestação por LLM (riscos ocultos, manipulação, correlações falsas, hipóteses alternativas) está **não verificada** sem IA ligada; o substituto por regras só repete objeções já emitidas pelos analistas.

#### 21 — STRATEGIST (executivo · Diretor de estratégias) — P4
- **Só-config?** Em `analysts.py`, sim — sem função. No `pipeline.py`, tem fluxo via `_council` (`strategize`).
- **Implementação:** só LLM (por desenho). Sem IA, `missing("desconectado")`.
- **IA preparada?** Sim, por desenho: rota `["claude:claude-sonnet-5-5", local]`, 700 tokens, 100 000/dia, 3 memórias. Conexão ao vivo **não verificada**.
- **Participa efetivamente?** Sim, no pipeline, **se conectado**: recebe SUPERVISOR + CHALLENGER + 4 de risco e devolve recomendação (`AIAnswer`). Sem IA, participa como `missing`. Não participa do ciclo mínimo.
- **Recebe de quem?** SUPERVISOR, CHALLENGER, GUARDIAN, CAPITAL, SHIELD, SENTINEL (`HIERARCHY["STRATEGIST"]`) + memória coletiva.
- **Produz o que ninguém usa?** O seu `signal` não é lido por `decide()` — só julgado se BUY/SELL. O texto é input do MAGNUS (se conectado). Sem IA, nada é usado.
- **Duplica quem?** **Alta** com SUPERVISOR (consolida) e MAGNUS (decide) — camada intermédia de três.
- **Memória funcional?** Escreve se ok (só LLM); lê própria (3) + coletiva (3) só se conectado.
- **Incompleto?** Sim: comparação de oportunidades e recomendação — **não existem em código**; vivem no prompt + no modelo.

#### 22 — MAGNUS (executivo · CEO e autoridade de decisão estratégica) — P3
- **Só-config?** Em `analysts.py`, sim — sem função. Mas é o **decisor** nos dois fluxos.
- **Implementação:** três formas — (a) LLM via `_council` (`decide`); (b) regras com `rules_fallback` (sinal TREND + objeções CHALLENGER); (c) carimbo no ciclo mínimo (decisão já tomada por regras, MAGNUS só resume — e nem sequer entra em `Meeting.reports`).
- **IA preparada?** Sim, por desenho: rota `["claude:claude-sonnet-5-5", local]`, 700 tokens, 120 000/dia, **5 memórias** (o maior). Conexão ao vivo **não verificada**.
- **Participa efetivamente?** Sim — **é o único agente cuja saída vira decisão**: `action = magnus.signal if magnus.status == "ok" else Action.WAIT` (`pipeline.py:decide`), com as travas de código (§1.2). Sem IA e sem fallback, decide sempre WAIT (docstring do `pipeline.py`: "Sem IA conectada, o MAGNUS decide WAIT").
- **Recebe de quem?** SUPERVISOR + CHALLENGER + STRATEGIST + 4 de risco (`HIERARCHY["MAGNUS"]`) + memória coletiva; no modo regras, recebe TREND + CHALLENGER.
- **Produz o que ninguém usa?** Não — o seu sinal é a decisão; o seu resumo é a justificativa (`rationale`) e vai para a ata, para a memória coletiva e para o `scorecard` (se BUY/SELL, é julgado).
- **Duplica quem?** Com SUPERVISOR/STRATEGIST em *camadas* — mas não é redundante em *papel*: é o único com autoridade de decisão.
- **Memória funcional?** Escreve se ok; lê própria (**5** entradas) + coletiva (3) **só no modo LLM conectado**. No modo regras, não lê memória.
- **Incompleto?** Sim: a ponderação por LLM (pesar evidências, não decidir por votos) está **não verificada**; as guardas do prompt (`WAIT` sem evidência; sem chaves; sem ultrapassar o risco) são reforçadas por código (`gateway.ask` anula o sinal para WAIT se o resumo contiver números que não estavam nos dados; `decide` aplica as travas).

#### 23 — EXECUTOR (execução · Responsável pela execução) — P4
- **Só-config?** Em `analysts.py`, sim — sem função. No `pipeline.py`, tem apenas um carimbo (`execute()`).
- **Implementação:** nenhuma lógica própria. `pipeline.execute()` chama `broker.execute(decision, quotes, now)` **diretamente**; depois cria `AgentReport(agent="EXECUTOR", summary=text)` com o texto do resultado ("ordem simulada executada" / "vetada: ..." / "nenhuma ordem").
- **IA preparada?** Não — classificado `deterministic_rules` em `registry.py`, mas a classificação é declarativa: não há função de regras.
- **Participa efetivamente?** **Não, como agente.** O nome "EXECUTOR" aparece na ata, mas quem executa é o `broker.py` (deduplicação → `risk/engine.py` → projeção → `risk/verifier.py` → gravação atómica em `store.py`). Não participa do ciclo mínimo (o ciclo chama `broker.execute` direto).
- **Recebe de quem?** Da decisão do MAGNUS e do resultado do broker (via closure em `pipeline.execute`), não de um `Context` nem de outros agentes.
- **Produz o que ninguém usa?** **Tudo o que produz não é usado por ninguém**: o relatório sintético só existe na ata (`meeting["reports"]`) e na memória (`remember`, se `status == "ok"` — o relatório sintético tem o status padrão `ok`). Nenhuma etapa lê o relatório EXECUTOR.
- **Duplica quem?** Ninguém — é o único com a ferramenta declarada `simulated_broker`.
- **Memória funcional?** Escreve (o carimbo); **nunca lê**.
- **Incompleto?** Sim, totalmente por implementar como agente: envio de ordens, cancelamentos, execuções parciais, identificadores, conciliação e histórico — tudo isto é do `broker.py`/`store.py`, não do agente. **Nenhum método de cancelamento de ordem foi encontrado no `broker.py` lido.**

#### 24 — AUDITOR (execução · Diretor de auditoria e melhoria contínua) — P4
- **Só-config?** Em `analysts.py`, sim — sem função. No `pipeline.py`, tem apenas um carimbo (`record()`).
- **Implementação:** nenhuma lógica própria. `pipeline.record()` cria `AgentReport(agent="AUDITOR", summary=f"{N} relatórios válidos; sem contribuição: {lista ou 'nenhum'}")`.
- **IA preparada?** Não — classificado `deterministic_rules` em `registry.py`, declarativamente.
- **Participa efetivamente?** **Não, como auditor.** O nome "AUDITOR" aparece na ata, mas quem avalia é `evaluation.py` (`record_signals`/`resolve_signals`/`scorecard`/`window_report`, chamados por `service.py` para registar/julgar sinais — e `scorecard`/`window_report` sem chamador encontrado nos arquivos lidos) e `store.py` (auditoria encadeada por hash). Não participa do ciclo mínimo nem da decisão.
- **Recebe de quem?** Da lista de relatórios do ciclo (`record()` conta `status != "ok"`). Ferramenta declarada: `audit_read`.
- **Produz o que ninguém usa?** **Tudo o que produz não é usado por ninguém**: a contagem só existe na ata e na memória. Nenhuma etapa lê o relatório AUDITOR.
- **Duplica quem?** Mandato sobreposto com SUPERVISOR (qualidade) e com os futuros SHERLOCK (25) e JUDGE (32) — sobreposição de mandato, não de implementação (nenhuma existe).
- **Memória funcional?** Escreve (o carimbo); **nunca lê**.
- **Incompleto?** Sim, totalmente por implementar como agente: investigar operações concluídas, causas de perdas/ganhos, desempenho por agente e estratégia, custo de APIs, relatórios diários/semanais/mensais — **nada disto existe nos arquivos lidos**.

## 4. Listas pedidas

### 4.1. Agentes só-configuração (P4 + leitura restrita)

Em sentido estrito — **sem função em `analysts.py` e sem substituto de decisão** (P4): **4 agentes — SUPERVISOR, STRATEGIST, EXECUTOR, AUDITOR**.

Em sentido lato — **sem função em `analysts.py`** (P3+P4): **6 agentes** — os 4 acima + **CHALLENGER, MAGNUS** (que têm substitutos determinísticos, §2.2). A Fase 05 contava 5 (+1 parcial) nesta rubrica; a correção separa os 2 com substituto (P3) dos 4 sem substituto (P4).

Nota: nenhum dos 24 existe *só* em YAML — todos entram em `registry.py:load_agents()` (que antepõe `config/universal_rules.md` ao prompt) e todos têm entrada em `models.yaml` (os 6 de IA) ou aparecem em `pipeline.py`/`cycle.py`. "Só-configuração" aqui significa: sem implementação de agente em código.

### 4.2. Agentes com código funcional

**18 agentes** têm função em `analysts.py` (P1+P2): ATLAS, ORACLE, PULSE, LEVIATHAN, MACRO, VISION, TREND, VOLUME, FLOW, LEVELS, EINSTEIN, CHRONOS, MULTIVERSE, NEURAL, GUARDIAN, CAPITAL, SHIELD, SENTINEL.

Destes, **16** estão em `ANALYSTS` e correm em paralelo em `pipeline.analyze()`; **2** (ORACLE, PULSE) são fallbacks chamados por `_external`.

**+ 2 agentes** têm substituto determinístico sem função em `analysts.py` (P3): CHALLENGER, MAGNUS — total de **20 agentes com alguma implementação de fluxo verificada**.

**4 agentes** não têm qualquer implementação de fluxo além do carimbo de 1 frase (P4): SUPERVISOR, STRATEGIST (só via LLM), EXECUTOR, AUDITOR.

Atenção ao que "código funcional" não significa: 9 dos 18 têm implementação **parcial** face ao prompt (ATLAS, ORACLE, PULSE, LEVIATHAN, MACRO, VISION, EINSTEIN, CHRONOS, NEURAL — ver §3.1, "Incompleto?"). Funcional ≠ completo.

### 4.3. Agentes que participam efetivamente do ciclo

Definição usada: o agente produz uma saída que **alguma etapa posterior lê** (não basta constar da ata).

| Fluxo | Participam efetivamente | Não participam efetivamente (só constam) |
|---|---|---|
| **Ciclo mínimo** (`cycle.py`) | **4**: ATLAS (preço+ATR, reimplementado), TREND (sinal), CHALLENGER (objeções), MAGNUS (a decisão é tomada por regras e MAGNUS resume-a — participa como carimbo da decisão, não como decisor) | 20 (não aparecem na ata) |
| **Pipeline com IA conectada** | **22**: 18 de campo (input do conselho + evidências da decisão) + SUPERVISOR + CHALLENGER + STRATEGIST + MAGNUS (conselho/decisão). CHALLENGER e SENTINEL têm veto codificado; MAGNUS decide | **2**: EXECUTOR e AUDITOR (carimbos; ninguém lê os seus relatórios) |
| **Pipeline sem IA, com `rules_fallback=1`** | **20**: 18 de campo (texto; TREND decide, CHALLENGER agrega objeções, SENTINEL veta) + CHALLENGER (regras) + MAGNUS (regras). SUPERVISOR e STRATEGIST produzem `missing` (não usados) | **4**: SUPERVISOR, STRATEGIST (missing), EXECUTOR, AUDITOR (carimbos) |
| **Pipeline sem IA e sem fallback** (defeito, se `PALACIO_RULES_FALLBACK` não for `1`) | **18 de campo produzem relatórios, mas a decisão é sempre WAIT** — ou seja, participam como informantes de uma decisão pré-determinada; o único efeito real dos seus relatórios é a ata, a memória e o julgamento de sinais (`evaluation.py`) | 6 de IA (todos `missing`), EXECUTOR, AUDITOR |

**Conclusão:** o número de agentes que *influenciam* uma decisão varia entre **3** (ciclo mínimo: TREND + CHALLENGER + MAGNUS-carimbo, com ATLAS como informante) e **22** (pipeline com IA) — e é **zero** no pipeline sem IA e sem fallback (decisão sempre WAIT). O discurso "24 agentes decidem" não corresponde a nenhum dos fluxos.

### 4.4. Agentes com IA conectada — **0 verificados ao vivo**

**Número verificado ao vivo: 0 (zero).** Nenhuma conexão a um provedor de IA foi verificada nesta auditoria estática — nem Claude, nem Grok, nem OpenAI, nem Gemini, nem modelo local. Explicação, com evidência:

- **Infraestrutura preparada (verificado em código):** `ai/providers.py` define 5 adaptadores HTTP reais (Claude `api.anthropic.com/v1/messages`, Grok `api.x.ai/v1/chat/completions`, OpenAI `api.openai.com/v1/chat/completions`, Gemini `generativelanguage.googleapis.com/v1beta/models`, local via `PALACIO_LOCAL_URL`); `ai/gateway.py` é a única porta de acesso, com reserva de custo/token no banco antes da chamada, `max_input_chars: 24000`, `timeout: 30s`, validação JSON `{summary, signal, objections, uncertainties}` e anulação do sinal para WAIT se o resumo contiver números fora dos dados; `config/models.yaml` dá rota a 6 agentes (ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS) e preços **só para Claude** (`claude-sonnet-5-5: [2.0, 10.0]`, `claude-haiku-5-5: [0.1, 0.5]`, `claude-opus-5-5: [4.0, 20.0]` USD por milhão de tokens); orçamento `daily_token_budget: 700000`, `daily_cost_budget_usd: 2.00`.
- **O que falta para uma chamada acontecer (tudo fora do repositório, logo não verificável estaticamente):** para cada agente, `Gateway.route()` exige **todos** os alvos desbloqueados (`gateway.py:blocked`): provedor `configured` (chave no servidor — `ANTHROPIC_API_KEY` etc. — ou `PALACIO_LOCAL_URL` para local), preço conhecido do modelo (só Claude tem preço no arquivo; Grok/OpenAI/Gemini ficariam bloqueados por "preço desconhecido" até o painel definir preço), `PALACIO_AI_MAX_DAILY_USD > 0` no servidor, `paid_calls_authorized = true` no painel, e teto de custo > 0. Sem isto, `cost_ceiling = 0.0` e `connected(agent) = False` (`gateway.py:cost_ceiling`, `connected`, `route`).
- **Grok/OpenAI/Gemini têm adaptador mas não têm rota útil:** só constam na rota `default` de `models.yaml`, que `Gateway.route()` nunca consulta para agentes fora de `AI_AGENTS` — e os 6 agentes de IA têm rotas explícitas só com Claude + local. Ou seja, mesmo com chaves e preços, **nenhum agente chamaria Grok/OpenAI/Gemini sem alterar `models.yaml`**.
- **Modelo local:** é o único fallback sem custo (`_cost` devolve 0 para `local`), mas depende de `PALACIO_LOCAL_URL` no servidor — **não verificado**.
- **O que provaria conexão ao vivo (fora do escopo estático):** linhas em `ai_calls` com `status='ok'` no `Store` de um ambiente em execução (`gateway.py:usage`, `evaluation.py:scorecard` — secção `ai_calls`), ou `gateway.connected(name) == True` num processo a correr. **Nenhum destes dados foi lido** (não há acesso ao banco em execução). Afirmar que Claude "está conectado" seria inventar.

### 4.5. Agentes com memória persistente

**Memória existe e é persistente** — `store.py`: tabela `memory(agent, content, created_at)`, `remember()` (INSERT) / `recall(agent, limit)` (últimos N, mais novos primeiro), tabela `agent_state` (ver abaixo) e memória coletiva `SHARED_MEMORY = "_COLETIVA"`. Mas "ter memória" divide-se em escrever e ler — e a divisão é assimétrica:

| Grupo | Agentes | Escreve? | Lê? |
|---|---|---|---|
| Campo de cálculo/regras (16 em `ANALYSTS`) | ATLAS, LEVIATHAN, MACRO, VISION, TREND, VOLUME, FLOW, LEVELS, EINSTEIN, CHRONOS, MULTIVERSE, NEURAL, GUARDIAN, CAPITAL, SHIELD, SENTINEL | **Sim** — `pipeline.record()`: `remember(agente, resumo[:500])` se `status == "ok"`; no ciclo mínimo, ATLAS/TREND/CHALLENGER/MAGNUS também escrevem | **Não** — nenhum código lê a memória individual destes agentes |
| Fallback por regras (2) | ORACLE, PULSE | **Sim** (se `status == "ok"`) | **Só no modo LLM conectado** (via `gateway._user`: `recall(agente, memory_entries)` = 3) |
| Conselho (4) | SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS | **Sim** (se `status == "ok"`, i.e. só no modo LLM; no modo regras, CHALLENGER/MAGNUS escrevem o relatório por regras) | **Sim, quando conectados**: memória própria (3 entradas; MAGNUS 5) via `gateway._user` + memória coletiva (últimos 3 registos de `_COLETIVA`) via `_council` |
| Carimbos (2) | EXECUTOR, AUDITOR | **Sim** (o relatório sintético tem `status == "ok"`, logo é registado) | **Não** |
| Memória coletiva | `_COLETIVA` (não é um agente) | **Sim** — `record()`: `remember(_COLETIVA, "símbolo data: AÇÃO (outcome) - rationale"[:400])` por ciclo | **Sim** — `_council` lê os últimos 3 registos e entrega-os aos 4 do conselho |

**Limitações verificadas da memória:** (a) truncada — 500 caracteres por registo individual, 400 por registo coletivo, 3 registos coletivos por conselho, 3–5 registos individuais por chamada de IA (`models.yaml:memory_entries`); (b) *write-only* para 18 dos 24 agentes — a memória deles é escrita mas nunca lida por ninguém, nem por eles próprios (só entra no conselho indiretamente, se o LLM a receber via `_COLETIVA`... e a coletiva só guarda decisões, não relatórios de campo); (c) `Store.save_agent()` / `agent_state` existem em `store.py`, mas **nenhuma chamada a `save_agent()` foi encontrada nos arquivos lidos** — a tabela está definida e sem uso verificado; (d) no ciclo mínimo não há leitura de memória nenhuma — só escrita.

**Veredito:** memória persistente funcional (escrita + leitura) existe **só para os 6 agentes de IA, e só quando conectados**. Para os outros 18, a memória é um registo de auditoria, não uma memória de trabalho.

## 5. Redundâncias e duplicações — atualização da Fase 05

A Fase 05 (§5.2) listava 10 pares/grupos. A leitura do `pipeline.py` confirma-os e permite graduar o que é redundância de *leitura* (vários relatórios sobre o mesmo facto) vs. redundância de *efeito* (vários agentes a mexer na mesma decisão).

| Par / grupo | Sobreposição | Tipo | Probabilidade | Impacto se fundido sem cuidado |
|---|---|---|---|---|
| VISION × TREND × LEVELS | Indicadores, tendência, estrutura, rompimento — todos sobre os mesmos fechos | Leitura | **Alta** | Baixo — fundir como campos de um relatório técnico |
| TREND × CHRONOS | A mesma regra SMA 10/30 (sinal vs. backtest) | Leitura **circular** | **Alta** | Alto — esconde que o "teste" valida a própria regra |
| CHRONOS × MULTIVERSE | Ambos reexecutam `run_backtest(sma_cross(10,30))` no mesmo ciclo (2 execuções) | Leitura + custo computacional | **Alta** | Médio — MULTIVERSE é o único que quantifica cauda |
| GUARDIAN × CAPITAL × SHIELD | Mesmo `portfolio_read`, património, exposição, PnL, drawdown | Leitura | **Alta** | Alto — são controlos de risco; fundir campos, não apagar o travão (o travão real está em `risk/engine.py`, não neles) |
| SUPERVISOR × STRATEGIST × MAGNUS | Três chamadas LLM sequenciais sobre os mesmos relatórios | Leitura + custo de IA | **Alta** | Médio — risco de lavagem de consenso; CHALLENGER é o contrapeso |
| ATLAS × EINSTEIN | Correlação, regimes, volatilidade | Leitura | Média | Baixo |
| VOLUME × FLOW | Liquidez/confirmação (volume vs. livro) | Leitura | Média | Baixo — fontes diferentes |
| ORACLE × PULSE | Narrativa externa (notícias vs. social) | Leitura | Média-baixa | Baixo — fontes diferentes |
| SENTINEL × (futuro ARGUS) | Integridade de dados | Leitura | Média (hoje baixa) | Alto — não apagar o alarme sem substituto |
| AUDITOR × SUPERVISOR | Revisão de qualidade/desempenho | Mandato | Média | Baixo — nenhum dos dois tem implementação lida |
| **NOVO — TREND (ciclo) × TREND (analista)** | SMA10/30 calculado duas vezes, com fórmulas diferentes (ciclo sem ADX; analista com ADX + objeção SMA100) | **Efeito**: os dois fluxos podem divergir sobre o mesmo símbolo/candle | **Alta** | Alto — dois "TREND" com o mesmo nome e sinais potencialmente diferentes; a ata não distingue qual decidiu |
| **NOVO — ATLAS (ciclo) × ATLAS (analista)** | Preço+ATR no ciclo vs. preço+ATR+correlação no pipeline | Leitura | **Alta** | Baixo — o ciclo ignora a correlação |

**As 3 redundâncias mais prováveis (inalteradas face à Fase 05):** (1) GUARDIAN × CAPITAL × SHIELD; (2) TREND × CHRONOS (circularidade SMA 10/30); (3) SUPERVISOR × STRATEGIST × MAGNUS. **Nova entrada:** a duplicação TREND-ciclo × TREND-analista — é a única redundância de *efeito* (não só de leitura) encontrada nesta fase.

**Independência das fontes (para o MAGNUS LLM):** SMA, RSI, MACD, Bollinger, ATR e ADX são transformações correlacionadas dos mesmos fechos. Quando o MAGNUS recebe VISION (MACD+RSI+Bollinger), TREND (SMA+ADX), VOLUME (OBV+VWAP) e ATLAS (ATR+correlação), recebe o mesmo facto (o preço subiu/desceu) descrito 4 vezes — o que pode inflacionar a confiança aparente. **Não verificado** se o LLM pondera isto (depende do modelo e do prompt).

## 6. Testes de ablação atualizados por agente

**Protocolo geral (atualizado face à Fase 05 §5.3):** (1) Congelar símbolo, intervalo, janela de candles, limites de risco e `seed` (Monte Carlo usa `seed=0`); (2) retirar **um agente por vez** (ou substituir por `WAIT`/`missing`, conforme a coluna "Remoção"); para controlos de risco (GUARDIAN, SENTINEL, CHALLENGER), **nunca retirar sem substituto** — usar teste de cobertura (injetar a condição e confirmar o veto); (3) correr em **dois modos separados**: (a) pipeline com IA conectada (só executável se §4.4 se verificar ao vivo — sem IA, os testes dos 6 agentes LLM não medem nada) e (b) pipeline com `rules_fallback=1` + ciclo mínimo; (4) medir sempre: taxa de mudança de decisão, nº de ordens simuladas, retorno fora da amostra (holdout 30%, `research.evaluate()`), drawdown máximo, taxa de `WAIT` justificado, tokens/custo de IA, latência, taxa de `sem_dados`/`missing`; (5) registar tudo — sem registo, a ablação é opinião.

**Critério geral de decisão (quantitativo):** manter se a remoção piorar o retorno fora da amostra após custos **ou** aumentar o drawdown máximo **ou** mudar > 5% das decisões sem justificação; fundir se a remoção mudar < 3% das decisões em ≥ 100 ciclos; remover/suspender se o agente responder `sem_dados`/`missing` em > 50% dos ciclos. Para agentes de risco, o critério é de **cobertura**, não de retorno (ver linhas 15/18/20).

**Nenhum destes testes foi executado nesta auditoria** (análise estática apenas); os resultados estão **não verificados**. Os limiares abaixo são critérios de decisão pré-registados, não resultados.

| # | Agente | Remoção (como retirar) | Métricas | Critério de decisão (manter / fundir / remover) |
|---|---|---|---|---|
| 01 | ATLAS | Retirar `atlas` de `ANALYSTS` (pipeline) e do ciclo | Ativos sinalizados/ciclo; decisões que mudam; falsos positivos | Manter se a remoção reduzir ≥ 20% os ativos investigados que depois geram decisão, ou se a taxa de decisão mudar > 5%; senão fundir a correlação em EINSTEIN |
| 02 | ORACLE | Retirar `_external("ORACLE")` (e o fallback); modo LLM e modo regras separados | Taxa de WAIT por "evidência insuficiente"; decisões sem contexto noticioso; `HALT` em janelas com notícias | Manter se a remoção aumentar decisões sem contexto noticioso em > 10% dos ciclos com notícias relevantes; se o fallback bastar (diferença < 5%), despromover o LLM |
| 03 | PULSE | Retirar `_external("PULSE")` | Mudança de decisão em ciclos de euforia/pânico (definidos pelo índice); correlação índice↔decisão | Manter só se mudar a decisão em ≥ 5% dos ciclos **e** essas mudanças não piorarem o retorno fora da amostra; senão rebaixar a "contexto informativo" sem voto |
| 04 | LEVIATHAN | Retirar `leviathan` de `ANALYSTS` | Decisões alteradas em janelas com picos de `btc_sent_24h`; taxa de `missing` | Manter se a fonte estiver disponível em ≥ 80% dos ciclos e mudar decisões em ≥ 3%; se quase sempre `missing`, suspender até haver fonte |
| 05 | MACRO | Retirar `macro` de `ANALYSTS` | Decisões em semanas de divulgação CPI/Fed vs. semanas sem divulgação | Manter se mudar decisões em ≥ 5% das janelas de divulgação; senão reduzir a campo de contexto |
| 06 | VISION | Retirar `vision` de `ANALYSTS` | Mudança de decisão e de confiança do conselho; acerto do engolfo no candle seguinte fora da amostra | Fundir com TREND se a remoção mudar < 3% das decisões; manter separado só se o engolfo prever a direção acima do acaso fora da amostra |
| 07 | TREND | Substituir o sinal por `WAIT` (pipeline regras + ciclo) | Nº de ordens, retorno fora da amostra, drawdown | **Teste mais importante do sistema**: se a remoção não piorar retorno/drawdown fora da amostra, a regra SMA 10/30 não tem valor e deve ser substituída; se piorar, manter e documentar a dependência |
| 08 | VOLUME | Retirar `volume` (e a objeção de volume no ciclo e no `challenge`) | Nº de BUY adicionais e o seu retorno subsequente | Manter se os BUY sem confirmação de volume tiverem retorno fora da amostra pior (ou drawdown maior) que os confirmados; senão é um filtro sem valor |
| 09 | FLOW | Retirar `flow` de `ANALYSTS` | Decisões com livro disponível vs. indisponível; taxa de `missing` | Se o livro estiver indisponível em > 50% dos ciclos, suspender até haver fonte; se disponível e mudar ≥ 3% das decisões, manter |
| 10 | LEVELS | Retirar `levels` de `ANALYSTS` | Saídas `CLOSE` atrasadas; drawdown por operação perto de suportes/resistências | Manter se a remoção aumentar saídas tardias (drawdown por operação) em > 5%; senão fundir em VISION como campo |
| 11 | EINSTEIN | Retirar `einstein` de `ANALYSTS` | Decisões tomadas com \|t\| < 1,96 e o seu desempenho | Manter se funcionar como travão (decisões sem significância com pior retorno fora da amostra); se nunca travar nada, é decorativo |
| 12 | CHRONOS | Retirar `chronos` de `ANALYSTS` | Mudança de decisão (esperado: nenhuma direta); uso de `research.evaluate()` | Manter **apenas** se passar a usar `research.evaluate()` (fora da amostra + walk-forward) em vez do backtest *in-sample*; na forma atual, o relatório é tautológico |
| 13 | MULTIVERSE | Retirar `multiverse` de `ANALYSTS` | Decisões sem informação de cauda; drawdown realizado subsequente | Manter se a informação de cauda evitar entradas antes de drawdowns (reduzir drawdown realizado em ≥ 10% sem reduzir retorno); senão ligar a saída a um travão explícito ou fundir em CHRONOS |
| 14 | NEURAL | Retirar `neural` de `ANALYSTS` | Decisões em que a prob. de alta divergia do sinal TREND; acurácia fora da amostra vs. maioria | Manter só se a acurácia fora da amostra superar a referência (maioria) de forma estável em janelas sucessivas; se `edge` for falso na maioria dos ciclos, confirmar que responde "não usar" |
| 15 | GUARDIAN | **Não retirar** — teste de cobertura: simular drawdown no limite | Objeção aparece? Decisão vira `HALT`/`WAIT`? | **Cobertura**: se a objeção nunca travar uma decisão, o travão está desligado — defeito, não redundância. Não fundir sem manter o veto |
| 16 | CAPITAL | Retirar `capital` de `ANALYSTS` | Decisões de dimensionamento (quantidade por ordem) em 30+ ciclos | Fundir em GUARDIAN como campo ("exposição %") se a remoção não mudar nenhuma decisão nem quantidade em 30+ ciclos; manter só se passar a calcular concentração por ativo |
| 17 | SHIELD | Retirar `shield` de `ANALYSTS` | Saídas `CLOSE` atrasadas (PnL a deteriorar-se sem saída) | Fundir em GUARDIAN como campo ("PnL da posição %") se a remoção não atrasar nenhuma saída; manter se o PnL por posição for o gatilho de alguma saída |
| 18 | SENTINEL | **Não retirar** — teste de cobertura: injetar lacunas e atraso | Decisão vira `WAIT`/`HALT` com dados estragados? | **Cobertura**: se decisões sobre dados estragados continuarem, o alarme não está ligado à decisão. Falha = defeito crítico |
| 19 | SUPERVISOR | Retirar `consolidate` (STRATEGIST lê os relatórios brutos); só testável com IA ligada | Qualidade das decisões (retorno fora da amostra, taxa de WAIT justificado); divergências detetadas | Manter só se a consolidação detetar divergências/duplicados que mudem ≥ 5% das decisões; se STRATEGIST decidir igual sem ele, fundir em STRATEGIST |
| 20 | CHALLENGER | **Não retirar sem substituto** — retirar as objeções (modo regras e modo LLM separados) | Taxa de BUY sem objeções e desempenho dessas entradas | Se as entradas sem objeção tiverem pior retorno fora da amostra que as entradas com objeção ultrapassada, o contrapeso tem valor; se as objeções determinísticas nunca travarem nada, ligar o LLM ou redefinir o papel |
| 21 | STRATEGIST | Retirar `strategize` (MAGNUS lê SUPERVISOR + CHALLENGER); só testável com IA ligada | Mudança de decisão e qualidade | Fundir em MAGNUS se a remoção mudar < 3% das decisões; manter só se a recomendação divergir de MAGNUS em casos documentados e essas divergências melhorarem o resultado fora da amostra |
| 22 | MAGNUS | Não aplicável "retirar" — **substituir** a decisão LLM pela decisão por regras (`cycle.py` / `rules_fallback`) | Taxa de WAIT, retorno fora da amostra, drawdown, nº de `HALT`, custo/latência de IA | Manter o LLM só se superar as regras fora da amostra com margem que justifique o custo (tokens + latência + risco de formato inválido); senão manter as regras e reservar o LLM para casos de divergência |
| 23 | EXECUTOR | Não retirar — **auditoria de conciliação**: verificar se cada decisão aprovada gera exatamente uma ordem | Ordens duplicadas, sem identificador, sem registo, em 100 ciclos | **Falha se houver 1 ordem duplicada, sem identificador ou sem registo em 100 ciclos** (o teste é do `broker.py`/`store.py`, não do "agente") |
| 24 | AUDITOR | Não aplicável como remoção — **cobertura de auditoria** após N ciclos simulados | (a) atribuição de cada perda a uma causa; (b) desempenho por agente; (c) custo de APIs | Se não produzir nenhum dos três, o papel é só um título e deve ser implementado (ou delegado a SHERLOCK/JUDGE) antes de se falar em "melhoria contínua" |

## 7. Principais achados (Fase 05.2)

1. **A correção das contagens fecha em 24** (9+4+3+2+2+4). O erro da Fase 05 era de eixo misturado: 5 agentes contados duas vezes (SUPERVISOR, STRATEGIST, MAGNUS em IA+só-config; EXECUTOR, AUDITOR em regras+só-config). A nova categoria principal usa um só eixo (o que existe em código) e as categorias secundárias ficam separadas, sem somar.
2. **O sistema tem dois "TREND" e dois "ATLAS"**: as funções de `analysts.py` e as reimplementações de `cycle.py` calculam o mesmo sinal com fórmulas diferentes (TREND com ADX vs. sem ADX). É a única redundância de *efeito* encontrada — os dois fluxos podem divergir sobre o mesmo símbolo e candle, e a ata não distingue qual decidiu.
3. **Sem IA e sem fallback, a decisão é sempre WAIT — por desenho.** O pipeline sem IA ligada produz 18 relatórios de campo, 4 `missing` de conselho e uma decisão WAIT. Os 18 agentes "participam", mas nada do que produzem muda a decisão (exceto ata, memória e julgamento de sinais). O discurso "24 agentes" só é verdadeiro no pipeline com IA ligada — e a IA ligada está **não verificada** (0 conexões ao vivo verificadas).
4. **Só 3 sinais chegam à decisão por código**: TREND (modo regras), CHALLENGER (status/objeções) e SENTINEL (objeções). Todos os outros 21 agentes produzem texto — que só pesa se um LLM o ler. EINSTEIN, NEURAL, GUARDIAN e VOLUME têm "travões" desenhados (significância, edge, drawdown, volume) que **não estão ligados a nenhum veto** em código.
5. **EXECUTOR e AUDITOR são carimbos, não agentes funcionais.** A execução é do `broker.py` e a avaliação é do `evaluation.py`/`store.py`. Qualquer auditoria de execução deve testar o broker, não o "agente EXECUTOR".
6. **A memória é *write-only* para 18 dos 24 agentes.** Só os 6 de IA lêem memória (própria + coletiva), e só quando conectados. A tabela `agent_state` (`save_agent`) está definida sem nenhum chamador nos arquivos lidos.
7. **CHRONOS e MULTIVERSE reexecutam o mesmo backtest SMA 10/30 no mesmo ciclo** — e `research.evaluate()` (a única avaliação honesta do repo: holdout 30%, walk-forward, Monte Carlo, sensibilidade a custos) **não é chamada por ninguém** nos arquivos lidos.
8. **As fontes públicas estão desligadas por defeito** (`PALACIO_PUBLIC_SOURCES` tem de ser `1`): sem isso, ORACLE, PULSE, LEVIATHAN e MACRO devolvem sempre `missing`/`desconectado` — 4 dos 24 agentes são, por defeito, inoperantes.
9. **A rota `default` de `models.yaml` é código morto**: Grok/OpenAI/Gemini nunca seriam chamados por nenhum agente sem alterar a configuração — só Claude (com preço) e local (sem custo) têm rota efetiva.

## 8. Pendências (não verificadas — exigem dados de execução ou acesso ao ambiente)

1. **Conexão ao vivo de IA (0 verificadas):** ler `ai_calls` com `status='ok'` no `Store` de um ambiente em execução, ou `gateway.connected()` num processo a correr; verificar `ANTHROPIC_API_KEY`, `PALACIO_AI_MAX_DAILY_USD`, `paid_calls_authorized` e `PALACIO_LOCAL_URL` no servidor (fora do repositório).
2. **Comportamento real do conselho LLM:** sem IA ligada, não se pode verificar se SUPERVISOR/CHALLENGER/STRATEGIST/MAGNUS ponderam, detetam duplicados ou contradizem — só o prompt existe.
3. **Disponibilidade real das fontes:** livro de ofertas (`FLOW`), RSS/macro/on-chain (`PALACIO_PUBLIC_SOURCES=1`), cotações em tempo real (`stream.py`, `PALACIO_STREAM=1`) — a taxa de `missing` por agente num período real é a medida que falta.
4. **Resultados:** nenhum teste de ablação foi executado; nenhum `scorecard`/`window_report` de um período foi lido; nenhum fill/ata/equity de produção foi lido. Todas as métricas de desempenho continuam **não verificadas**.
5. **Divergência ciclo × pipeline:** confirmar, com dados, se TREND-ciclo e TREND-analista divergem na prática e com que frequência.
6. **Chamadores não lidos:** `research.evaluate()`, `evaluation.scorecard()`/`window_report()`, `data/validation.py:validate()` e `Store.save_agent()` não têm chamador nos 51 arquivos lidos — verificar se são chamados por ficheiros fora desta lista (painel/API/CLI) ou se são código morto.
7. **Frontend:** continua 404 / não verificado; nada neste documento afirma números do frontend.

---

*Fim de AGENT_MATRIX_05_2.md — Fase 05.2, trabalhador W1. Método e limites no cabeçalho (§0). Correção das contagens da Fase 05 em §2. Matriz individual em §3. Listas em §4. Redundâncias em §5. Ablação em §6. Achados e pendências em §7–§8.*
