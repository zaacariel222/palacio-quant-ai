# Os 24 agentes — inventário e estado (Fase 24-M)

Fonte: `config/agents/*.yaml` e `palacio.agents.registry`. Nenhum agente foi criado ou apagado; os 24 são reais.
Detalhe individual: `FICHAS_24_AGENTES.md`; método: `EXCELENCIA_24_AGENTES.md`.

| Tipo | Agentes | Como executam |
|---|---|---|
| IA (6) | ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS | sob demanda, só em episódio de oportunidade (TREND em alta); ORACLE/PULSE a cada ciclo de notícias |
| Cálculo estatístico (4) | EINSTEIN, CHRONOS, MULTIVERSE, NEURAL | a cada ciclo, determinísticos |
| Regras/cálculo (14) | ATLAS, LEVIATHAN, MACRO, VISION, TREND, VOLUME, FLOW, LEVELS, GUARDIAN, CAPITAL, SHIELD, SENTINEL, EXECUTOR, AUDITOR | a cada ciclo |

Não há 24 processos permanentes: é um pipeline (LangGraph) executado por ciclo.

## Classes (regras fixadas antes; ver `fichas.py`)
| Classe | Produção hoje | Com v2 experimental |
|---|---|---|
| EXCELENTE | 0 | 0 |
| SATISFATÓRIO | 0 | 9 |
| PRECISA DE MELHORIAS | 19 | 7 |
| CRÍTICO | 1 (ORACLE) | 1 (ORACLE) |
| EVIDÊNCIA INSUFICIENTE | 4 | 7 |

**Nenhum agente tem competência financeira comprovada.** Nenhum contribuição marginal significativa (p Holm ≥ 0,157). SENTINEL
justifica-se por função (trava de proteção), não por retorno. Os agentes de IA têm só validação estrutural dos prompts; competência
real de linguagem: **NÃO MEDIDA** (exigiria chamadas pagas).
O ORACLE segue CRÍTICO na classificação porque o código de produção não foi alterado: a correção existe só na versão experimental.
