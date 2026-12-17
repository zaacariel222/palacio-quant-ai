# Saúde individual dos 24 agentes (Fase 24-N)

Gerado por `research/fase24/resiliencia_24n/gerar_saude_md.py` (executa `palacio.resiliencia.verificacao`). Ambiente de teste, relógio simulado;
**não é medição da produção**. `NAO_EXERCITADO` = a função real não roda isolada ou não tem versão endurecida; não foi inventado resultado.

## Inventário de execução (como cada agente roda)

| Agente | Tipo | Frequência esperada | Dependências | Crítico | Usa IA |
|---|---|---|---|---|---|
| ATLAS | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | dados_mercado | não | não |
| VISION | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | dados_mercado | não | não |
| TREND | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | dados_mercado | não | não |
| VOLUME | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | dados_mercado | não | não |
| FLOW | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | dados_mercado | não | não |
| LEVELS | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | dados_mercado | não | não |
| EINSTEIN | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | dados_mercado | não | não |
| CHRONOS | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | dados_mercado | não | não |
| MULTIVERSE | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | dados_mercado | não | não |
| NEURAL | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | dados_mercado | não | não |
| LEVIATHAN | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | fonte_onchain | não | não |
| MACRO | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | fonte_macro | não | não |
| ORACLE | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | noticias, api_ia | não | sim |
| PULSE | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | noticias, api_ia | não | sim |
| SENTINEL | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | dados_mercado | sim | não |
| GUARDIAN | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | banco, dados_mercado | sim | não |
| CAPITAL | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | banco, dados_mercado | sim | não |
| SHIELD | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | banco, dados_mercado | sim | não |
| EXECUTOR | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | banco | sim | não |
| AUDITOR | agendado a cada ciclo | 1 ciclo ≈ 30 min (parâmetro) | banco | sim | não |
| SUPERVISOR | sob demanda (oportunidade) | quando há oportunidade | api_ia | não | sim |
| CHALLENGER | sob demanda (oportunidade) | quando há oportunidade | api_ia | não | sim |
| STRATEGIST | sob demanda (oportunidade) | quando há oportunidade | api_ia | não | sim |
| MAGNUS | sob demanda (oportunidade) | quando há oportunidade | api_ia | não | sim |

Não há 24 processos permanentes: os agentes são etapas de um pipeline executado por ciclo; 4 só rodam sob demanda. A frequência de ciclo (≈ 2 reuniões/hora) vem de 162 reuniões em ≈ 80 h observadas em 14–17/12/2026; é um parâmetro configurável.

## Resultado por agente

| Agente | Ciclo de vida | Contrato de saída | Cenários adversos (endurecido) | Contrato de entrada |
|---|---|---|---|---|
| ATLAS | OK | OK | OK | OK |
| VISION | OK | OK | OK | OK |
| TREND | OK | OK | OK | OK |
| VOLUME | OK | OK | OK | OK |
| FLOW | OK | OK | NAO_EXERCITADO | OK |
| LEVELS | OK | OK | OK | OK |
| EINSTEIN | OK | OK | OK | OK |
| CHRONOS | OK | OK | OK | OK |
| MULTIVERSE | OK | OK | OK | OK |
| NEURAL | OK | OK | OK | OK |
| LEVIATHAN | OK | OK | OK | OK |
| MACRO | OK | OK | OK | OK |
| ORACLE | OK | OK | OK | OK |
| PULSE | OK | OK | OK | OK |
| SENTINEL | OK | OK | OK | OK |
| GUARDIAN | OK | OK | OK | OK |
| CAPITAL | OK | OK | OK | OK |
| SHIELD | OK | OK | OK | OK |
| EXECUTOR | OK | OK | NAO_EXERCITADO | OK |
| AUDITOR | OK | OK | NAO_EXERCITADO | OK |
| SUPERVISOR | OK | OK | NAO_EXERCITADO | OK |
| CHALLENGER | OK | OK | NAO_EXERCITADO | OK |
| STRATEGIST | OK | OK | NAO_EXERCITADO | OK |
| MAGNUS | OK | OK | NAO_EXERCITADO | OK |

Total de verificações: 96 — OK 89, FALHOU 0, NAO_EXERCITADO 7.

## Detalhes

- **ATLAS**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 11 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **VISION**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 7 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **TREND**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 7 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **VOLUME**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 8 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **FLOW**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: sem função isolada ou sem versão endurecida (v1 só em produção); contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **LEVELS**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 7 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **EINSTEIN**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 7 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **CHRONOS**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 7 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **MULTIVERSE**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 7 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **NEURAL**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 7 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **LEVIATHAN**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 2 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (1 pendência(s) no contexto limpo: sem dados on-chain)
- **MACRO**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 1 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (1 pendência(s) no contexto limpo: sem dados macro)
- **ORACLE**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 1 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (1 pendência(s) no contexto limpo: sem manchetes)
- **PULSE**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 1 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (1 pendência(s) no contexto limpo: sem manchetes)
- **SENTINEL**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 13 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **GUARDIAN**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 2 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **CAPITAL**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 2 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **SHIELD**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: saída real em dado limpo cumpre o contrato; cenarios_adversos: 1 cenários adversos, 0 exceção/falha silenciosa na versão endurecida; contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **EXECUTOR**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: contrato validado com relatório SINTÉTICO (a função real não roda isolada); cenarios_adversos: sem função isolada ou sem versão endurecida (v1 só em produção); contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **AUDITOR**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: contrato validado com relatório SINTÉTICO (a função real não roda isolada); cenarios_adversos: sem função isolada ou sem versão endurecida (v1 só em produção); contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **SUPERVISOR**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: contrato validado com relatório SINTÉTICO (a função real não roda isolada); cenarios_adversos: sem função isolada ou sem versão endurecida (v1 só em produção); contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **CHALLENGER**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: contrato validado com relatório SINTÉTICO (a função real não roda isolada); cenarios_adversos: sem função isolada ou sem versão endurecida (v1 só em produção); contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **STRATEGIST**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: contrato validado com relatório SINTÉTICO (a função real não roda isolada); cenarios_adversos: sem função isolada ou sem versão endurecida (v1 só em produção); contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)
- **MAGNUS**: ciclo_de_vida: ciclo de vida: inicial, execução, sucesso, erro, bloqueio por dependência, recuperação; contrato_de_saida: contrato validado com relatório SINTÉTICO (a função real não roda isolada); cenarios_adversos: sem função isolada ou sem versão endurecida (v1 só em produção); contrato_de_entrada: contrato de entrada avaliável (0 pendência(s) no contexto limpo: nenhuma)