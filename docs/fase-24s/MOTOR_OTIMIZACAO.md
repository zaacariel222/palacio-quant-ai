# Missão 5 — Otimização do motor (gravações de `agent_state` e COMMITs por ciclo)

Produção **não alterada**. Tudo é experimental em `src/palacio/aprimoramento/office_s.py` (`OfficeS`, `CacheEstado`) e ativável só no ambiente de homologação (`Ambiente(motor=...)`; padrão `base` = código de produção).

## Diagnóstico (medido, SQLite, mercado sintético, 100 ciclos × 5 repetições por configuração)
Por ciclo, no motor base: **90 gravações de `agent_state`**, **115 SELECTs de `agent_state`** (um por gravação, para ler UMA linha das 24) e **187 COMMITs** no total (≈ 72 explícitos do `Office` + ≈ 115 de gravações em autocommit). O "72 commits por ciclo" citado na diretriz corresponde aos COMMITs explícitos; o total real medido é 187.

## Alternativas (cumulativas)
| Motor | O que muda | Risco |
|---|---|---|
| `base` | código de produção | — |
| `leitura` | estado dos agentes em cache de memória; **escrita continua imediata** | só vale com UM escritor (garantido pela trava de 24-Q) |
| `coalescido` | + só grava na hora o que a recuperação precisa (`status`, `current_meeting_id`); gravações idênticas puladas; resto descarregado em `fechar()` | texto/atividade de agente pode ficar defasado em disco entre gravações |
| `atomico` | + estado e evento do escritório no MESMO commit | transação mais longa por passo |
| ~~`ciclo_unico`~~ | um BEGIN em volta do ciclo inteiro | **REPROVADO** (abaixo) |

## Resultados (média ± desvio entre 5 repetições de 100 ciclos; Windows, SQLite, **ms por ciclo**)
Fonte: `research/fase24/excelencia_24s/RESULTADO_MOTOR.json`.

| Configuração | ms/ciclo | p95 | COMMITs/ciclo | grav. `agent_state` | SELECT `agent_state` | SQL total | Auditoria íntegra |
|---|---|---|---|---|---|---|---|
| base · synchronous=FULL | 287,8 ± 7,5 | 357 | 187,1 | 90 | 115 | 494 | sim (5/5) |
| leitura · FULL | 235,0 ± 5,2 | 292 | 187,1 | 90 | 0 | 379 | sim |
| coalescido · FULL | 292,0 ± 129,9 | 372 | 167,1 | 70 | 0 | 359 | sim |
| atomico · FULL | 224,3 ± 75,0 | 279 | 97,0 | 70 | 0 | 359 | sim |
| base · NORMAL (**apenas medido, não autorizado**) | 154,0 ± 0,8 | 191 | 187,1 | 90 | 115 | 494 | sim |
| atomico · NORMAL (**apenas medido, não autorizado**) | 109,2 ± 1,7 | 147 | 97,0 | 70 | 0 | 359 | sim |

Leitura honesta:
* **`leitura`** é ganho claro e estável: −18% de tempo (desvio baixo), 115 SELECTs → 0, sem mudar durabilidade nem número de commits.
* **`atomico`** corta os COMMITs quase pela metade (187 → 97) sem enfraquecer durabilidade; média 224 ms, **mas desvio de 75 ms** (variou de 171 a 364 ms entre repetições) — o ganho em tempo é plausível, **não está estatisticamente estabelecido** com 5 repetições nesta máquina. O corte de COMMITs é determinístico e não depende disso.
* **`coalescido`** reduz gravações (90 → 70) mas o desvio (130 ms; mín. 212, máx. 547) torna o resultado de tempo **inconclusivo**; o motor não mostra vantagem de tempo sobre `leitura`, e traz o custo de estado defasado em disco. **Não recomendado.**
* **`synchronous=NORMAL`** reduz o tempo em ~46% (base) — **mas você não autorizou em produção e este relatório NÃO o recomenda**: NORMAL em modo WAL pode perder as últimas transações num desligamento de energia/queda do SO. Medido só para dimensionar o custo da durabilidade. (O PostgreSQL de produção usa `synchronous_commit=on`; este benchmark é SQLite — **a transferência dos números para o PostgreSQL da VPS NÃO está verificada**.)
* Os tempos são de uma máquina Windows de desenvolvimento sob outras cargas; servem para **comparar configurações entre si**, não para prever a VPS.

## Consistência e recuperação após queda REAL (`crash_motor.py`)
O processo-filho morre com `os._exit(9)` (sem `finally`, sem flush) após K emissões de evento do escritório (K = 3, 40, 100, 350, 560), para cada motor; um segundo processo reabre a pasta, chama `recover()`, termina 8 ciclos e verifica.
Resultado (`RESULTADO_CRASH.json`): **20/20 casos íntegros**, 20/20 quedas confirmadas (código 9). Em todos: cadeia de auditoria verificada, 8 reuniões únicas (nenhuma duplicada), `seq` de eventos estritamente crescente, **0 agentes presos "working" depois da recuperação**.
**Limite:** matar o processo não simula perda de energia/SO; portanto esta prova **não** diferencia FULL de NORMAL (essa diferença só aparece com queda do SO, que não foi — e não será — provocada na VPS).

## Achado negativo importante: `ciclo_unico` causa DEADLOCK
Envolver o ciclo inteiro em uma transação (`db.transaction()` na thread principal) trava: as threads de `pipeline.analyze` (`ThreadPoolExecutor`) precisam de `db.lock`, que a transação da thread principal já segura. O trace do `faulthandler` mostrou a thread principal esperando as workers e as workers esperando o lock. **Opção descartada e removida do código.** (Como o travamento é perigoso, não há teste automatizado que o reproduza; fica registrado aqui.)

## Recomendação (não aplicada)
1. `leitura` é candidato de baixo risco para a próxima janela de mudança (ganho estável, durabilidade intacta).
2. `atomico` é o melhor candidato para reduzir COMMITs, sujeito a repetir a medição em **PostgreSQL** e com mais repetições antes de qualquer decisão.
3. Nada disso é ativado em produção sem autorização; o teste oficial de 30 dias segue com o código atual.
Testes: `tests/test_fase24s_motor.py` (decisões, ordens e auditoria idênticas ao `base`; estado final igual; 0 SELECTs de estado; padrão = produção).
