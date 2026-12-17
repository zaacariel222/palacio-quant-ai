# Fase 24-N — Blindagem operacional 24/7 (resiliência e autorrecuperação)

Branch `claude/fase-24n-resiliencia` (a partir da 24-M). **Nada foi alterado na produção**, nenhum serviço reiniciado, nenhuma chamada paga, nenhum Telegram real.
Código: `src/palacio/resiliencia/` · testes: `tests/test_fase24n_resiliencia.py` · simulações: `research/fase24/resiliencia_24n/`.

## O que foi implementado (e testado)
| Módulo | Função |
|---|---|
| `monitor.py` | Central de saúde dos 24 agentes: 8 estados (HEALTHY IDLE RUNNING DEGRADED RECOVERING BLOCKED OFFLINE UNKNOWN); ocioso sob demanda ≠ defeito; processo ligado ≠ saudável; nível coletivo SAUDÁVEL / DEGRADADO / NÃO CONFIÁVEL (agente crítico com problema → bloqueia novas entradas) |
| `recuperacao.py` | Timeout, retentativas limitadas (só erro transitório), espera exponencial com jitter, circuit breaker (fechado/aberto/meio-aberto), checkpoint atômico com SHA-256 e cópia `.bak`, idempotência persistente (janela limitada), efeito externo só com chave de idempotência, isolamento de falhas por agente |
| `contratos.py` | Contratos de entrada e de saída; **SENTINEL blindado** (listas vazias, NaN, infinitos, duplicados, incompletos, atrasados, futuros, mínimo de candles, sequência, preços e volumes inválidos, cotação ausente/atrasada/futura, **inconsistência entre fontes** > 2 %) |
| `oracle_blindado.py` | Validação de entrada, orçamento diário (núcleo) **e mensal**, estado DEGRADADO explícito (API fora, cota, resposta malformada), consumo por agente; nunca fabrica análise nem apresenta antiga como atual |
| `alertas.py` | Central de alertas (Telegram em mock): agrupamento, deduplicação, limite por hora, fila com descarte contado, remoção de segredos, falha do canal não derruba; relatório diário só com o que foi verificado |
| `supervisor_independente.py` | Detecta processo travado, ciclos perdidos, agente silenciosamente defeituoso, fila, conexão, memória, disco, erros repetidos, indisponibilidade prolongada, backup velho e **monitor mudo** (vigia dos vigias) |
| `laboratorio_falhas.py` | Simulação acelerada (24 h / 7 d / 30 d) com 12 tipos de falha |
| `verificacao.py` | 4 verificações por agente, para os 24 |

## Critérios de aceitação (Seção 10 da diretriz)
| Meta | Resultado | Evidência |
|---|---|---|
| 24 agentes monitorados | **Sim** (inventário de 24) | `test_inventario_tem_24_agentes_e_estados_obrigatorios` |
| 24 agentes com testes específicos | **Sim** (24 testes parametrizados; 89 verificações OK, 0 falhas, **7 NAO_EXERCITADO**: FLOW, EXECUTOR, AUDITOR, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS — só ciclo de vida/contrato com relatório sintético) | `SAUDE_24_AGENTES.md` |
| Zero falhas críticas silenciosas nos testes | **Sim** nos cenários cobertos (SENTINEL blindado rejeita os 10 cenários de dado ruim) | testes do SENTINEL |
| Zero decisões com dado inválido | **Sim** (0 em 24 h, 7 d e 30 d simulados) | `RESULTADO_SIMULACOES.json` |
| Zero processamento duplicado | **Sim** (0 duplicados, inclusive com agendador disparando duas vezes e replay após queda) | idem |
| Zero perda de estado nos cenários cobertos | **Sim** (0; queda no meio do ciclo e arquivo truncado) | idem |
| Recuperação de falhas transitórias | **Sim, em simulação** (99 recuperações em 30 d simulados, 0 não recuperadas) | idem |
| Nenhuma retentativa infinita | **Sim** (máximo 3 tentativas) | testes |
| Nenhuma alteração financeira oficial | **Sim**: nenhum arquivo oficial modificado | `git diff` |
| Disponibilidade 99,9 % | **NÃO PROVADA.** Simulação não prova disponibilidade; exige monitoramento real por semanas | — |

## Erros encontrados
- **Em agentes (herdados da 24-M, ainda em produção):** 7 defeitos distintos (SENTINEL declara íntegro com dado ruim; ATLAS/VISION; ORACLE/PULSE com lista vazia; LEVIATHAN/MACRO sem fonte; GUARDIAN/CAPITAL/SHIELD com patrimônio zero). Corrigidos **só na versão experimental**; a produção permanece como está.
- **No código novo desta fase (4, todos corrigidos com teste):** (1) estado de idempotência crescia sem limite e era reescrito inteiro a cada chave (tornava a simulação de 30 dias quadrática e seria crescimento de disco/CPU na VPS) → janela de 500 chaves; (2) histórico do monitor ilimitado → 1.000 eventos; (3) métrica de "perda de estado" do laboratório contava poda legítima como perda; (4) métrica de "duplicados" contava retentativas.
- **Erros restantes (1 de projeto):** agente sob demanda que falha só volta a HEALTHY na próxima chamada (a cada ~20 ciclos nas simulações): falta uma **sonda ativa** sem custo. Isso explica o tempo médio de recuperação de ≈ 6.200 s nas simulações longas (contra 900 s em 24 h).

## Tempo de recuperação e detecção (SIMULADO)
24 h: detecção média 675 s, recuperação 900 s · 7 d: 777 s / 6.055 s · 30 d: 773 s / 6.245 s. Detecção ≤ 1 ciclo (1.800 s) por construção. A "disponibilidade simulada" (79–83 %) reflete a densidade absurda de falhas injetadas (155 em 30 dias, de propósito) e **não** é estimativa de disponibilidade real.

## Limitações de infraestrutura
Python não mata threads: `com_timeout` abandona a espera, não a thread (por isso só serve para funções sem efeito externo). Memória do supervisor local: leitura de `/proc/meminfo` só existe em Linux; no Windows aparece como NÃO VERIFICADO. Sem monitor externo, uma VPS inteira fora do ar não avisa ninguém (ver PLANO_DE_IMPLANTACAO).

## Custos adicionais previstos
Zero de licença/serviço. Processamento medido na simulação: ≈ 0,11 s de CPU por ciclo simulado de 24 agentes (ciclo real = 1.800 s) ≈ 0,006 % de um núcleo; memória das estruturas: poucos MB (checkpoint ≈ 13 KB). O monitoramento externo é a única decisão com custo possível (opções gratuitas existem, **limites NÃO VERIFICADOS**); não foi contratado nada.
