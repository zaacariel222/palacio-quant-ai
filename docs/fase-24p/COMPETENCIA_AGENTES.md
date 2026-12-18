# Competência dos 24 agentes — Fase 24-P (gerado a partir de medições)

Três competências **diferentes**, nunca somadas numa nota única:

- **Funcional** — a função real se comporta bem com entradas normais, incompletas, contraditórias, ausentes, desatualizadas, com dependência falhando e eventos inesperados; é consistente; reconhece incerteza. *Medida aqui*, com 17 cenários (agentes de função isolada) ou testes diretos (conselho, EXECUTOR, AUDITOR).
- **Financeira** — o sinal gera resultado líquido positivo depois de custos. *Nenhuma evidência a comprova para nenhum agente* (campeonato 24-M: TODAS REPROVADAS).
- **Operacional** — executou sem erro em produção (92 reuniões de 16–17/12/2026). Vem das fichas da 24-M, não destes testes.

**Classe EXCELENTE: 0 agentes — e não pode ser atribuída**, porque exige competência financeira comprovada e disponibilidade observada por semanas.
Regra funcional (fixada antes de olhar os resultados): *SATISFATÓRIA* = nenhum falso-OK (declarar normalidade com dado ruim), cenário normal ok e saída consistente; senão *PRECISA DE MELHORIAS*. Exceção levantada pela função nua e contida pelo pipeline (vira relatório `erro` registrado) é anotada, não reprova sozinha.

**Produção hoje:** {'PRECISA DE MELHORIAS': 13, 'SATISFATÓRIA': 11} · **candidato v3 (experimental, não integrado):** ver coluna.

| # | Agente | Funcional hoje | Falso-OK (hoje) | Exceções nuas | Reconhece incerteza | Candidato v3 | Financeira | Operacional (produção) |
|---|---|---|---|---|---|---|---|---|
| 1 | ATLAS | PRECISA DE MELHORIAS | 4 | 0 | 33% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 2 | ORACLE | SATISFATÓRIA | 0 | 2 | 0% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 60/92 ok, 32 erro |
| 3 | PULSE | SATISFATÓRIA | 0 | 1 | 0% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 4 | LEVIATHAN | SATISFATÓRIA | 0 | 0 | 100% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 5 | MACRO | SATISFATÓRIA | 0 | 0 | 100% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 6 | VISION | PRECISA DE MELHORIAS | 5 | 0 | 17% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 7 | TREND | PRECISA DE MELHORIAS | 4 | 0 | 33% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 8 | VOLUME | PRECISA DE MELHORIAS | 3 | 0 | 50% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 9 | FLOW | SATISFATÓRIA | 0 | 1 | 67% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 10 | LEVELS | PRECISA DE MELHORIAS | 4 | 0 | 33% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 11 | EINSTEIN | PRECISA DE MELHORIAS | 4 | 0 | 33% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 12 | CHRONOS | PRECISA DE MELHORIAS | 4 | 0 | 33% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 13 | MULTIVERSE | PRECISA DE MELHORIAS | 4 | 0 | 33% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 14 | NEURAL | PRECISA DE MELHORIAS | 3 | 0 | 50% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 15 | GUARDIAN | PRECISA DE MELHORIAS | 1 | 1 | 0% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 16 | CAPITAL | SATISFATÓRIA | 0 | 2 | 0% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 17 | SHIELD | PRECISA DE MELHORIAS | 2 | 0 | 0% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 18 | SENTINEL | PRECISA DE MELHORIAS | 7 | 0 | 22% | SATISFATÓRIA (não integrado) | NÃO COMPROVADA | 92/92 ok |
| 19 | SUPERVISOR | SATISFATÓRIA (17/17 testes diretos) | — | — | testado | — | NÃO COMPROVADA | 3/92 ok, 89 sem evento |
| 20 | CHALLENGER | SATISFATÓRIA (17/17 testes diretos) | — | — | testado | — | NÃO COMPROVADA | 3/92 ok, 89 sem evento |
| 21 | STRATEGIST | SATISFATÓRIA (17/17 testes diretos) | — | — | testado | — | NÃO COMPROVADA | 3/92 ok, 89 sem evento |
| 22 | MAGNUS | SATISFATÓRIA (17/17 testes diretos) | — | — | testado | — | NÃO COMPROVADA | 3/92 ok, 89 sem evento |
| 23 | EXECUTOR | PRECISA DE MELHORIAS (6/6 testes diretos) (defeito de produção: `refresh` sem proteção) | — | — | testado | — | NÃO COMPROVADA | 92/92 ok |
| 24 | AUDITOR | SATISFATÓRIA (3/3 testes diretos) | — | — | testado | — | NÃO COMPROVADA | 92/92 ok |

## Leitura honesta
- **Falso-OK** é o defeito grave: o agente diz que está tudo normal com dado ruim. O SENTINEL de produção declara 'dados íntegros' em vários cenários inválidos; é o agente cuja função é justamente impedir isso.
- Os agentes de IA do conselho foram testados com **provedor simulado** (respostas inválidas, falha de rede, contradição com o SENTINEL, pausa após 3 falhas). Em produção só fizeram 3 chamadas reais: a competência funcional está demonstrada em teste, a operacional **não**.
- O candidato v3 (24-M + 24-N + correções desta fase) elimina falso-OK e exceções nuas nos 18 agentes de função isolada, e devolve **exatamente** o mesmo resultado da produção com dado limpo (teste de regressão). Continua **experimental e não integrado**.
- Os "testes diretos" dos quatro agentes do conselho são **o mesmo conjunto compartilhado** (o conselho é exercitado em cadeia pelo pipeline); a contagem 17/17 não é 17 testes por agente.
- FLOW e CAPITAL aparecem SATISFATÓRIOS na regra funcional (sem falso-OK) apesar de exceção nua em cenário extremo: a exceção é contida pelo pipeline e fica registrada; o candidato v3 a elimina.
- `consistência`: mesma entrada → mesma saída (resumo, sinal, status, objeções) em 3 execuções, para todos.
- Cenários sintéticos: servem para provar **comportamento da função**, nunca para provar rentabilidade.
