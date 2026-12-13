# DATA QUALITY — Qualidade dos dados — Palácio Quant AI

**Projeto:** Palácio Quant AI — Isaac Ariel / Palácio Digital (GitHub `zaacariel222`)
**Repositório auditado:** `zaacariel222/palacio-quant-ai`, público, `main` em `b1ca974` (13/12/2026)
**Data da auditoria:** 13/12/2026 — Fase 05
**Auditor:** QUANT RESEARCH LAB — auditoria estática
**Idioma:** pt-BR

## 0. Contexto e limites

- Branch `muse/quant-research-lab` **existe** desde 13/12/2026 (criada a partir de `main b1ca974`). Este documento é produzido **apenas em staging** (`~/workspace/quant-research-lab/`); **nenhum push** foi feito.
- **Método:** apenas análise estática por leitura de texto via API do GitHub (`get_file_contents`, ref `b1ca974`). **Nenhum código foi executado, nenhum banco de dados foi lido, nenhum dado foi descarregado.**
- **Consequência:** as dimensões abaixo são avaliadas quanto ao **desenho** (que controlos existem no código) e quanto a **lacunas de desenho** (que controlos faltam). **Nenhuma métrica de qualidade foi medida** — não há, neste documento, % de completude, nº de lacunas, atraso médio ou taxa de duplicados de um cache real. Cada dimensão termina com **como medir** (sobre registos/cache existentes, sem executar o backend oficial) e com o **limiar** que faria a dimensão passar/falhar quando medida.
- Frontend `zaacariel222/palacio-quant-ai-9174984f`: **não verificado** (404 em 13/12/2026).
- Documentos companion: `LOSS_INVESTIGATION.md` (hipóteses H1–H26) e `REAL_DATA_AUDIT.md` (dados reais vs. simulados). As referências cruzadas usam esses números.

### Arquivos lidos

`src/palacio/data/binance.py`, `src/palacio/data/validation.py`, `src/palacio/data/intelligence.py`, `src/palacio/data/stream.py`, `src/palacio/data/__init__.py` (vazio), `src/palacio/store.py`, `src/palacio/db.py`, com apoio de `src/palacio/service.py`, `src/palacio/evaluation.py`, `src/palacio/risk/engine.py`, `src/palacio/quant/indicators.py`, `src/palacio/orchestrator/analysts.py` e `tests/test_data_backtest.py`. Nenhum retornou 404.

---

## 1. Resumo executivo

| Dimensão | Desenho | Medido? |
|---|---|---|
| 1. Completude | Bom — deteção de lacunas + preenchimento, sem interpolação | **Não medido** |
| 2. Atraso (*freshness* / *staleness*) | Bom para mercado (60 s / 10 s), fraco para contexto (30 min / 24 h) | **Não medido** |
| 3. Duplicação | Bom — PK + contagem + dedupe de ordens | **Não medido** |
| 4. Consistência | Parcial — validação por candle forte, sem guarda de lacunas nos indicadores, sem reconciliação de versões | **Não medido** |
| 5. Rastreabilidade | Parcial — `source` + `fetched_at` + auditoria encadeada, mas sem hash de resposta, sem versões de candles, sem fonte stream-vs-REST por decisão | **Não medido** |
| 6. Validade / exatidão | Bom — validação em camadas + validador dedicado, mas validador não cobre o cache persistente | **Não medido** |
| 7. Disponibilidade / cobertura | Parcial — fonte única por tipo de contexto, *fallback* só para IA (não para dados) | **Não medido** |

**Leitura em uma frase:** o desenho trata bem os **erros que deteta** (candle inválido, duplicado, lacuna, cotação velha) e mal os **erros que não deteta** (candle errado mas válido, série com buraco tratada como contínua, contexto velho tratado como atual, reescrita silenciosa de candle).

---

## 2. Dimensão 1 — Completude

### 2.1 Definição

Completude = proporção de candles esperados que existem no cache, por símbolo/intervalo/período, sem lacunas.

### 2.2 Controlos existentes (evidência)

- `data/binance.py::find_gaps` — deteta intervalos ausentes entre candles consecutivos.
- `data/binance.py::sync` — constrói `ranges` a partir do início pedido **+** lacunas do cache **+** cauda após o último candle, e preenche-as; devolve `gaps` restantes em `SyncResult`.
- `data/binance.py::SyncResult` — conta `received`, `rejected`, `duplicates` e `gaps` por sincronização.
- `analysts.py::sentinel` — objeta se houver lacunas nos últimos 200 candles.
- `validation.py::history` — exige `received ≥ candles−1` **e** zero lacunas para passar.
- **Sem interpolação:** nada no código lido estima, interpola ou preenche uma lacuna com valor sintético — a lacuna é reportada, não disfarçada.

### 2.3 Lacunas de desenho

- O `sync` só preenche lacunas que **deteta por `open_time`** — se o cache estiver vazio no início, o `sync` assume `start_ms` como início; não há verificação de que o histórico pedido cobre o período pretendido (ex.: se `start_ms` for demasiado recente, a "completude" é 100% de uma janela curta).
- Não há **métrica persistida** de completude por período — o `SyncResult` é devolvido a quem chamou, não é gravado em tabela nem em auditoria (por leitura estática, `service.py::_candles` chama `sync` e **descarta** o resultado).
- Não há limiar de completude que vete a análise — o SENTINEL objeta por lacunas, mas a objeção só veta a **compra** (via `pipeline.py::decide`), não o cálculo dos indicadores.

### 2.4 Como medir (sem executar o backend)

Sobre o `market.db` existente (leitura só de leitura, em cópia):

```text
Para cada (symbol, interval) em uso:
  esperado = (último_open_time − primeiro_open_time) / step + 1
  existente = COUNT(*) em candles
  completude = existente / esperado
  lacunas = find_gaps(candles, interval)   # mesma função, em script de pesquisa
```

**Limiar proposto:** completude ≥ 99,5% por símbolo/intervalo no período de análise; qualquer lacuna nos últimos 200 candles → decisão marcada como "com dados incompletos" (não necessariamente vetada, mas marcada).

### 2.5 Veredicto

**Desenho: adequado. Medido: não verificado.**

---

## 3. Dimensão 2 — Atraso (*freshness* / *staleness*)

### 3.1 Definição

Atraso = idade dos dados no momento em que são usados para decidir (cotação, último candle fechado, notícia, indicador).

### 3.2 Controlos existentes

| Dado | Limite no código | Efeito se excedido |
|---|---|---|
| Cotação (risco) | ≤ 60 s (`max_data_age_seconds`), não no futuro (`< −5 s`) | Ordem recusada (`risk/engine.py`) |
| Cotação (verificador) | ≤ 60 s, aprovação ≤ 5 s | Execução recusada (`risk/verifier.py`) |
| *Tick* de stream | ≤ 10 s, `healthy` (< 30 s sem mensagem) | `tick()` devolve `None` → *fallback* para REST (`service.py::_price`) |
| Último candle | ≤ 2× step + 60 s | Ciclo suspenso (`service.py::_candles`: `"candles atrasados"`) |
| Relógio local vs. Binance | ≤ 10 s (`MAX_CLOCK_SKEW`) | Recusa de operar (`service.py::_price`) |
| Notícias (frescura) | ≤ 24 h (`max_age_hours`) | Manchete excluída de `news()` |
| Inteligência (cache) | TTL 1800 s (30 min) | Re-*fetch* após TTL; falha em cache 27 min |
| Decisão | Validade 60 s (ciclo) / 180 s (pipeline) | `"decisão expirada"` |

### 3.3 Lacunas de desenho

- **Assimetria mercado vs. contexto:** o mercado tem limites de segundos; o contexto tem limites de horas (24 h para notícias). Uma manchete de há 23 h é "fresca" por definição — ver H21.
- **Falha em cache esconde recuperação:** `Intelligence._cached` guarda a falha por 90% do TTL (27 min) sem nova tentativa — durante esse tempo, a fonte é reportada como indisponível sem se saber se já voltou.
- **Sem *timestamp* de decisão por fonte:** a ata regista `observed_at` por evidência, mas não há um campo agregado "idade máxima das fontes usadas nesta decisão".
- ***Clock skew* verificado a cada 600 s** (`service.py::_monitor`) — entre verificações, um desvio do relógio pode crescer sem deteção (mitigado: o *skew* é verificado antes de cada `_price` se já conhecido, mas se o relógio derivar *após* a verificação, só é detetado 10 min depois).

### 3.4 Como medir

- Sobre atas + fills: idade da cotação usada (`now − observed_at`) por decisão; distribuição de `duration_ms` da reunião; contagem de recusas por `"desatualizada"` / `"expirada"`.
- Sobre o cache: `now − (último_open_time + step)` por símbolo/intervalo, ao longo do tempo.
- Sobre inteligência: `published_at` das manchetes citadas vs. `at` da reunião.

**Limiares propostos:** cotação p95 ≤ 30 s; último candle fechado p95 ≤ 1,5× step; manchete citada com idade mediana ≤ 6 h (ver `REAL_DATA_AUDIT.md` §8, recomendação 7).

### 3.5 Veredicto

**Desenho: adequado para mercado, fraco para contexto. Medido: não verificado.**

---

## 4. Dimensão 3 — Duplicação

### 4.1 Definição

Duplicação = o mesmo facto registado duas vezes (mesmo candle, mesma ordem, mesmo fill, mesmo evento) de forma a contar duas vezes.

### 4.2 Controlos existentes

- **Candles:** `PRIMARY KEY(symbol, interval, open_time)` + `ON CONFLICT … DO UPDATE` + contagem de `duplicates` em `sync` (dentro da página) + teste dedicado.
- **Ordens:** `orders.decision_id PRIMARY KEY`, `dedupe_key UNIQUE`, `is_duplicate` antes da execução, `dedupe_key` por candle em `pipeline.py`.
- **Fills:** `fills.decision_id UNIQUE`.
- **Eventos de escritório:** `events.event_id UNIQUE`.
- **Auditoria:** `log` com `serialize()` (bloqueio de serialização) + encadeamento por hash.
- **Ciclo:** `last:{symbol}:{interval}` impede re-análise do mesmo candle.

### 4.3 Lacunas de desenho

- O `ON CONFLICT … DO UPDATE` **reescreve** em vez de duplicar — o que evita duplicados, mas **apaga a versão anterior** sem registo (ver §5.3). Duplicação e reescrita são problemas distintos; o desenho resolve o primeiro e esconde o segundo.
- `is_duplicate` só consulta ordens `executada` — uma ordem recusada e re-tentada não é "duplicada", mas **pode ser contada duas vezes** em métricas que somem `orders` sem filtrar por `status`.
- Não há verificação de duplicados **entre** `market.db` e `palacio.db` (são bases distintas por defeito; se `DATABASE_URL` for usado, partilham a mesma base — **não verificado** qual a configuração em produção).

### 4.4 Como medir

- `SELECT symbol, interval, open_time, COUNT(*) FROM candles GROUP BY 1,2,3 HAVING COUNT(*) > 1` — deve devolver zero (a PK impede, mas a verificação confirma a integridade).
- `SELECT decision_id, COUNT(*) FROM fills GROUP BY 1 HAVING COUNT(*) > 1` — deve devolver zero.
- `SELECT dedupe_key, COUNT(*) FROM orders WHERE status='executada' GROUP BY 1 HAVING COUNT(*) > 1` — deve devolver zero.
- Comparar `COUNT(*) FROM orders WHERE status='executada'` com `COUNT(*) FROM fills` — devem coincidir (cada execução tem um fill e vice-versa).

**Limiar:** zero duplicados em todas as verificações. Qualquer duplicado é falha, não ruído.

### 4.5 Veredicto

**Desenho: adequado. Medido: não verificado.**

---

## 5. Dimensão 4 — Consistência

### 5.1 Definição

Consistência = os dados não se contradizem entre si nem com as regras do domínio (ex.: `high ≥ low`, preço do fill próximo da cotação, carteira = soma dos fills, indicadores coerentes com os candles).

### 5.2 Controlos existentes

- **Por candle:** `Candle.valid` (ver `REAL_DATA_AUDIT.md` §4.1).
- **Carteira vs. fills:** `broker.py::reconcile` — refaz caixa e posições a partir dos fills; divergência → `halt` + `reconciliation_failed`.
- **Carteira projetada vs. real:** `verifier.py` — verifica que `after.cash` e `after.positions` conferem com o fill (`TOLERANCE = 0,00000001`).
- **Decisão vs. aprovação vs. fill:** `verifier.py` — `decision_id`, `fingerprint`, validade de 5 s, símbolo e quantidade iguais.
- **Preço vs. livro:** `validation.py::book` — `bid < ask`.
- **Preço vs. fecho:** `validation.py::price` — desvio < 10%.
- **Salto:** `service.py::_candles` — variação > 25% entre candles consecutivos → dado sob suspeita.

### 5.3 Lacunas de desenho

1. **Indicadores não verificam lacunas.** Uma série com um buraco é tratada como contínua — SMA/EMA/RSI/ATR são calculados sobre pontos não adjacentes sem aviso. O SENTINEL deteta a lacuna, mas os indicadores não.
2. **Reescrita silenciosa de candles** (ver §3.3 e `REAL_DATA_AUDIT.md` §5.3): sem versões, não há como saber se um candle mudou após ter sido usado numa decisão — e, se mudou, a decisão foi tomada sobre um dado que já não existe.
3. **Ordem da série de equity** em `evaluation.py::window_report` — ver `LOSS_INVESTIGATION.md` H10(c): a correção depende de `events()` devolver do mais novo para o mais antigo; se a ordem estiver invertida, o drawdown está errado. É um ponto que exige teste unitário, não inspeção visual.
4. **`Trade.return_pct` por diferença** — ver H22(a): o capital investido é inferido (`cash − sold_value`), não registado na entrada.
5. **Mistura `Decimal`/`float`** em leitura (`wallet()`, `mark()`) — aceitável para exibição, mas se um consumidor reutilizar o `float` para decidir, a consistência degrada-se sem aviso.
6. **Sem reconciliação candles vs. stream:** o preço por WebSocket e o fecho do candle podem divergir (o *tick* é corrente, o candle é fechado) sem que nenhum controlo os compare — salvo o `validation.py::price` (< 10%), que só corre no validador, não em produção.

### 5.4 Como medir

- `reconcile()` sobre o `Store` de um período — deve devolver `None` (sem divergência).
- Recalcular indicadores sobre candles com lacunas vs. sem lacunas e medir a diferença.
- Comparar `wallet().total_pnl` com `equity − initial` e com `Σ realized_pnl + Σ unrealized_pnl` (ver H10, teste).
- Verificar a ordem cronológica da série de equity usada em `window_report` (teste de invariância: o drawdown não pode ser negativo; o pico deve ser não decrescente no tempo).

**Limiar:** `reconcile()` sem divergência; zero candles reescritos sem registo (após implementação do controlo de versões); drawdown ≥ 0 e pico monotónico.

### 5.5 Veredicto

**Desenho: parcial — forte na carteira, fraco nos indicadores e nas versões. Medido: não verificado.**

---

## 6. Dimensão 5 — Rastreabilidade (*lineage*)

### 6.1 Definição

Rastreabilidade = para cada decisão/fill/métrica, ser possível responder: que dados, de que fonte, com que *timestamp*, e que transformações sofreram.

### 6.2 Controlos existentes

- **Candles:** `source` (domínio) + `fetched_at` por candle, no cache.
- **Evidências:** `Evidence(statement, source, observed_at, kind)` — cada evidência tem fonte e *timestamp*.
- **Decisões:** `Decision` com `evidence`, `uncertainties`, `created_at`, `valid_until`, `dedupe_key`, `fingerprint`.
- **Atas:** `meeting` com `reports`, `messages` (hierarquia quem→quem), `decision`, `risk_reasons`, `fill`, `ai_cost_usd`, `duration_ms`.
- **Auditoria:** trilha encadeada por hash (`store.py::log`, `verify_audit`).
- **Ordens/fills:** `decision_id`, `origin` (`conselho` / `stop_loss` / `take_profit` / `liquidacao`), `created_at`.
- **Origem corrigida:** `pipeline.py::origin_of` distingue `public_source` / `internal` / `binance_rest` / `test` (correção de rotulagem anterior — ver H9(e)).

### 6.3 Lacunas de desenho

1. **Sem hash da resposta da Binance** — não é possível provar que o candle guardado é o que a Binance enviou (ver `REAL_DATA_AUDIT.md` §4.2).
2. **Sem versões de candles** — uma reescrita apaga a linhagem (ver §5.3).
3. **Sem fonte stream-vs-REST por decisão** — a `Quote.source` distingue, mas **não verificado** se a ata a preserva por decisão (H23(c)).
4. **Sem registo do `SyncResult`** — `service.py::_candles` descarta o resultado do `sync` (ver §2.3).
5. **Sem registo do peso de rate limit** — ver `REAL_DATA_AUDIT.md` §3.2.
6. **Auditoria não deteta corte do final** — `verify_audit` deteta edição/remoção no meio, não corte do final (declarado no docstring de `store.py`).
7. **Memória truncada** — a memória coletiva é truncada a 3 registos e 400–500 caracteres por registo; a linhagem de contexto entre ciclos perde-se.
8. **`data/__init__.py` vazio** — o pacote `palacio.data` não exporta nada; a linhagem de *imports* depende de importações diretas por módulo (não é um problema de dados, mas dificulta auditar "que módulo lê que fonte").

### 6.4 Como medir

- Para uma amostra de decisões, tentar reconstruir a linhagem completa (candles → indicadores → relatórios → decisão → fill) apenas a partir dos registos — registar quantas decisões têm linhagem completa vs. incompleta.
- Verificar `verify_audit()` sobre o `Store` — deve devolver `True`.
- Verificar que cada fill tem `decision_id` com ordem correspondente e vice-versa.

**Limiar proposto:** 100% das decisões executadas com linhagem completa (fonte + *timestamp* + *fingerprint*); `verify_audit() == True`.

### 6.5 Veredicto

**Desenho: parcial — boa base (evidências + auditoria), com buracos em versões, hash e *fallback* de fonte. Medido: não verificado.**

---

## 7. Dimensão 6 — Validade / exatidão

### 7.1 Definição

Validade = os dados respeitam o formato e o domínio esperado; exatidão = os dados correspondem ao valor real do mercado.

### 7.2 Controlos existentes

Ver `REAL_DATA_AUDIT.md` §4.1 (validação em camadas) e `LOSS_INVESTIGATION.md` H2/H8/H22 (fórmulas).

### 7.3 Lacunas de desenho

- **Validade é verificada; exatidão é assumida.** Nenhum controlo compara o candle guardado com uma **segunda fonte** independente (ex.: outro *exchange* ou outro endpoint da Binance) — a exatidão repousa na confiança na Binance.
- O validador (`validate-binance`) **não cobre o cache persistente** (usa `:memory:`) — ver `REAL_DATA_AUDIT.md` §4.3.
- O limiar de "salto anormal" (25%) é **alto** — um erro de 10% num candle passaria sem deteção (o `validation.py::price` usa 10% como limiar, mas só no validador, não em produção).

### 7.4 Como medir

- Correr o validador contra a Binance real e registar o resultado (com *timestamp*).
- Correr o validador contra o cache persistente (proposta — ver `REAL_DATA_AUDIT.md` §8.1).
- Validação cruzada: comparar o fecho de um candle com o *ticker* no mesmo instante (tolerância proposta: 0,5% — o mesmo que `max_price_deviation_pct`).

**Limiar:** validador `ok == True`; zero candles com desvio > 0,5% face ao *ticker* no mesmo instante.

### 7.5 Veredicto

**Desenho: parcial. Medido: não verificado.**

---

## 8. Dimensão 7 — Disponibilidade / cobertura

### 8.1 Definição

Disponibilidade = as fontes estão acessíveis quando necessárias; cobertura = os dados cobrem os símbolos/intervalos/fontes de que o sistema precisa.

### 8.2 Controlos existentes

- *Retries* + *backoff* + respeito a 429/418 (Binance).
- Reconexão do WebSocket com *backoff* exponencial (1 s → 60 s) e registo de `last_error` / `reconnects`.
- *Fallback* de preço: stream → REST (`service.py::_price`).
- *Fallback* de IA: rota por agente com múltiplos provedores (`config/models.yaml`: `default: [claude, openai, grok, gemini, local]`).
- *Fallback* de decisão: `rules_fallback` para CHALLENGER/MAGNUS quando a IA está desconectada.

### 8.3 Lacunas de desenho

- **Fonte única por tipo de contexto:** uma fonte RSS por órgão (CoinDesk, Cointelegraph, Fed), uma fonte de sentimento (`alternative.me`), uma de on-chain (`blockchain.info`), uma de macro por indicador (BLS, Treasury). Se uma falhar, **não há segunda fonte** — o agente fica sem dados (`missing`).
- **Sem *fallback* de dados de mercado:** se a Binance falhar, não há segundo *exchange* — o ciclo é suspenso (correto, mas é indisponibilidade total, não degradação graciosa).
- **Inteligência desativada por defeito:** `PALACIO_PUBLIC_SOURCES=1` é necessário para carregar `intelligence` — por defeito, ORACLE/PULSE/LEVIATHAN/MACRO não têm dados.

### 8.4 Como medir

- Taxa de sucesso do `sync` por período (a partir de `worker_errors` / `cycle_error`).
- `reconnects` e `last_error` do stream (`services()` / `health()`).
- `intelligence.errors` por fonte, por período.

**Limiar proposto:** sucesso do `sync` ≥ 99% dos ciclos; stream `healthy` ≥ 99% do tempo; cada fonte de contexto com erro em < 5% das consultas.

### 8.5 Veredicto

**Desenho: parcial. Medido: não verificado.**

---

## 9. Matriz-resumo e plano de medição

### 9.1 Matriz

| Dimensão | Desenho | Risco se não medida | Prioridade de medição |
|---|---|---|---|
| Completude | Adequado | Decidir sobre série incompleta sem saber | Alta |
| Atraso (mercado) | Adequado | WAIT excessivo / oportunidade perdida | Alta |
| Atraso (contexto) | Fraco | Decidir com manchete de há 23 h | Média |
| Duplicação | Adequado | Contar o mesmo trade duas vezes | Alta (verificação barata) |
| Consistência (carteira) | Adequado | PnL errado | Alta |
| Consistência (indicadores) | Fraco | Indicador sobre série com buraco | Alta |
| Rastreabilidade | Parcial | Não conseguir reconstruir uma decisão | Média |
| Validade / exatidão | Parcial | Candle errado mas válido | Média |
| Disponibilidade | Parcial | Fonte única em falha silenciosa | Média |

### 9.2 Plano de medição (sem executar o backend oficial)

Ordem proposta — cada passo é leitura de registos/cache existentes, em cópia, com script de pesquisa (não o backend):

1. **Integridade básica (1 h):** `verify_audit()`, `reconcile()`, contagens de duplicados (§4.4) — passa/falha binário.
2. **Completude (1 h):** `find_gaps` por símbolo/intervalo sobre o `market.db` (§2.4).
3. **Atraso (1 h):** idade da cotação e do último candle por decisão, a partir de atas (§3.4).
4. **Consistência de PnL (2 h):** recalcular `realized_pnl` / `fees` / `slippage` a partir dos fills e comparar com `wallet()` / `window_report()` (H10).
5. **Linhagem (2 h):** amostra de 20 decisões — reconstruir a linhagem completa (§6.4).
6. **Validador (30 min, com rede):** correr `validate-binance` contra a Binance real e registar o resultado; e, separadamente, contra o cache persistente (proposta).

**Nenhum passo exige executar o serviço, operar dinheiro real ou escrever no banco oficial.** Os resultados alimentam a memória experimental (`LOSS_INVESTIGATION.md` §7) e decidem quais as hipóteses H1–H26 que passam de "não verificado" a "suportada/refutada".

---

## 10. Recomendações (consolidadas com REAL_DATA_AUDIT.md §8)

1. Persistir o `SyncResult` por sincronização (completude, rejeitados, duplicados, lacunas) em auditoria.
2. Verificar lacunas antes de calcular indicadores (`None`/`missing` se houver buraco na janela).
3. Registar hash da resposta da Binance e versões de candles (sem reescrita silenciosa).
4. Registar, na ata, fonte stream-vs-REST e idade máxima das fontes usadas.
5. Encurtar a frescura de notícias para decisão (6 h) ou ponderar por idade.
6. Segunda fonte de contexto por tipo, ou marcação "fonte única" na ata.
7. Persistir o peso de rate limit e alertar a 80%.
8. Alargar a janela de candles (500–1000) ou separar *warm-up* de análise.
9. Correr o validador contra o cache persistente, não só `:memory:`.
10. Emitir evento (não só `log.warning`) quando uma fonte de inteligência fica em cache de falha.

---

*Fim de DATA_QUALITY.md — Fase 05. Nenhum código foi executado. Nenhuma métrica de qualidade foi medida — apenas o desenho foi avaliado, com o plano de medição no §9.2.*
