# Fase 24-S — Integridade operacional, inteligência cognitiva e preparação da operação sombra

Branch `claude/fase-24s-integridade` (a partir de 24-R). **Sem merge, sem deploy, sem alteração de produção, sem ordens reais, sem custo adicional, sem chamada paga.** O teste oficial de 30 dias não foi tocado.
Documentos: `DUPLICATAS_OPORTUNIDADES.md` (M1), `VPS_INTEGRIDADE_CAPACIDADE.md` (M2), `DETECTORES_VALIDACAO.md` (M3), `LABORATORIO_INTELIGENCIA.md` (M4), `MOTOR_OTIMIZACAO.md` (M5), `MODO_SOMBRA.md` (M6), `VIABILIDADE_ECONOMICA.md` (M7).

## Resultado por missão
| # | Missão | Conclusão (medido) | Limite / não verificado |
|---|---|---|---|
| M1 | 5.424 duplicatas | Causa: o cron horário reinsere todas as linhas e deixa o UNIQUE rejeitar (+4/h = 2 reuniões × 2 horizontes). **Nenhuma oportunidade perdida** (284 = 142×2, 0 duplicadas); estatísticas não distorcidas; risco real: `except Exception` mascara falhas verdadeiras; sequência queimada (id 10.140 p/ 284 linhas). Reproduzido e corrigido em laboratório (8 testes, SQLite+PostgreSQL) | log do cron não lido; correção NÃO aplicada à produção |
| M2 | VPS | Saudável: CPU/RAM/disco folgados, 0 deadlocks, cache 100%, Redis 1 MB, sem OOM. Gargalo é a Ollama (18% de ocupação, 130 s/resposta) | rede/IOPS/carga simultânea não medidos; capacidade de IA simultânea é estimativa |
| M3 | Detectores | Os "10,3% não detectados" eram do **corruptor do teste** (6,2% das janelas sem lacuna real); recall 100% (563/563) nas lacunas reais; 0 FP em 3.846 janelas reais limpas; 0 bloqueios em 280 janelas de eventos extremos reais. **Fraqueza real achada**: candles desalinhados da grade passavam; corrigida | só 1 h; dado plausível-mas-falso não coberto |
| M4 | Laboratório de inteligência | Instrumento validado (oráculo 100%, acaso 24%, bajulador/alucinador/contrariador ≈ 24–27%, corretor cego, métricas Brier/ECE/McNemar/Holm). Orçamento separado: Haiku US$ 0,84 (1 rep.) … Opus US$ 34 | **Nenhum agente de IA foi avaliado → inteligência NÃO VERIFICADA.** Baseline sem IA acerta 99,5% dos itens |
| M5 | Motor | `leitura` −18% de tempo e 115→0 SELECTs (estável); `atomico` 187→97 COMMITs, tempo variável (±75 ms: inconclusivo); `coalescido` não recomendado; `ciclo_unico` **DEADLOCK** (reprovado). 20/20 quedas reais recuperadas íntegras. `synchronous=NORMAL` apenas medido (−46%), **não recomendado** | medido em SQLite/Windows; PostgreSQL não verificado; queda do SO não simulável |
| M6 | Modo sombra | Implementado e testado (18 testes + réplica real de 2.000 ciclos, 0 abortados após corrigir 1 defeito real). Bloqueio financeiro, custos 0,15%/lado, latência de 1 candle, hash-chain, checkpoint, parada automática (disparo real observado), relatórios, auditoria por agente, 3 referências | **não iniciado na VPS**; sem IA (agentes de IA desconectados); resultado financeiro descritivo, sem significância |
| M7 | Viabilidade | Custo fixo R$ 109/mês exige ≥ 22%/mês de retorno bruto com R$ 500; cai abaixo de 1% do patrimônio só acima de ≈ R$ 10,9 mil | câmbio/preço futuro não verificados; nenhuma projeção |

## Matriz de aprovação (o que depende de você)
| Item | Pode seguir sem você? | Depende de |
|---|---|---|
| M1 correção em produção (trocar a função do cron) | **Não** | sua autorização (mudança em produção) |
| M2 diagnóstico adicional (rede/IOPS) | Não | autorização de carga na VPS |
| M3 detector com checagem de grade em produção | **Não** | autorização + janela de mudança (está só na branch) |
| M4 avaliação real dos agentes de IA | **Não** | **custo**: escolher (a) não gastar, (b) Haiku ≈ US$ 0,84–5,6, (c) exceção ao teto; ou autorizar instalar Ollama+modelo (≈ 1,9 GB) nesta máquina para avaliação local sem custo de API |
| M5 `leitura`/`atomico` em produção | **Não** | autorização + medição em PostgreSQL; `synchronous=NORMAL` segue **proibido** |
| M6 iniciar sombra de 14 dias na VPS | **Não** | autorização expressa + critérios abaixo |
| M7 | Sim (informativo) | — |
| Renovar/contratar VPS (expira 14/01/2027) | Não | decisão sua |

## Bloqueios remanescentes
1. Nenhuma evidência sobre os agentes de IA (precisa de decisão de custo ou de instalação local).
2. Correções M1/M3/M5 só existem na branch; produção segue com o comportamento original.
3. Sombra só em laboratório (Windows); não houve execução em Linux/VPS (o CI Linux roda a suíte).
4. VPS expira em 14/01/2027 — antes da avaliação de 15/01/2027.
5. Teste oficial de 30 dias em curso: nenhuma conclusão financeira antes de 15/01/2027.

## Critérios objetivos para iniciar a sombra de 14 dias
1. Suíte completa verde (local e CI Linux), 0 falhas e 0 ignorados, na branch candidata.
2. Sua autorização expressa e escrita para instalar o pacote em serviço separado, com limites de recursos e leitura apenas da fonte de mercado.
3. Ambiente sem credenciais de corretora/IA/Telegram (`Bloqueio.verificar()` ok, anexado).
4. Host na partida: carga média < 1,0, RAM disponível > 2 GB, Ollama < 1 CPU médio por 1 h.
5. Hash de parâmetros registrado; V3 congelado; teste de 30 dias intacto.
6. Parada obrigatória por: parada automática, hash de diário inválido, credencial detectada, qualquer tentativa externa bloqueada, ou efeito na produção.

## Evidência de testes
* Local (Windows, PostgreSQL 16 e Redis 5 descartáveis): **804 passed, 0 skipped, 0 falhas**.
* **Linux CI** (run 50235325386, commit `1e3a03e`; PostgreSQL 17 + Redis 7): **804 passed, 0 ignorados, 0 falhas**; contêiner 16/16 sondas. (754 de 24-R + 50 novos de 24-S.)
