# 24-X — Checklist definitivo de lançamento (plataforma de SIMULAÇÃO)

"Lançar" não significa operar dinheiro real nem prometer rendimento. Estados: **feito**, **pendente**,
**não verificado**. Substitui o checklist de `docs/rc1/FINAL_CHECKLIST.md` para o estado de 19/12.

## Bloqueiam o lançamento
| # | Item | Dono | Estado | Evidência / o que falta |
|---|---|---|---|---|
| 1 | Renovar a VPS antes de 14/01 13:24 UTC | dono | **pendente** | Hostinger: `non_renewing` |
| 2 | Cópia externa diária e pacote completo | dono (script pronto) | **pendente** | critério T5; `BACKUP_EXTERNO.md` |
| 3 | Botão do topo parar o backend (D1) | dono + Lovable/engenharia | **pendente** | frontend fora do repositório |
| 4 | Publicar correções de parada e proteção (D2 a D5) | engenharia, com autorização | **pendente** | feitas e testadas na branch |
| 5 | Tela Ordens e estado do motor (D6, D7) | Lovable/engenharia | **pendente** | `CONFERENCIA_TELAS_API.md` |
| 6 | Revogar a chave antiga | dono | **não verificado** | só o console do provedor mostra |
| 7 | Encerrar o teste oficial e avaliar (não antes de 15/01) | engenharia | **pendente** | `docs/fase-24/PRE_REGISTRO.md` |
| 8 | Desligar a execução automática da Testnet no fim da janela | dono | **pendente** | hoje ligada em 1 conta |

## Não bloqueiam, mas devem ser feitos
| # | Item | Dono | Estado | Evidência |
|---|---|---|---|---|
| 9 | Publicar correções 24-J e seguintes | engenharia, com autorização | pendente | após o item 7 |
| 10 | Versionar ou separar as alterações locais da VPS (SaveFlow) | engenharia + dono | pendente | `git status` |
| 11 | Ensaiar recuperação em servidor novo | engenharia + dono | pendente | exige servidor (gasto) |
| 12 | Conferir telas com login e 2FA | dono | não verificado | roteiro: `CONFERENCIA_TELAS_API.md` |
| 13 | Rodar os testes do frontend | engenharia | não verificado | `vitest.config.ts` |
| 14 | Fechar `/openapi.json` público | engenharia | pendente | D9 |

## Feito
| # | Item | Evidência |
|---|---|---|
| 15 | Backend, frontend e API no ar, com HTTPS e login | `/health` 200; contêineres saudáveis |
| 16 | Motor de risco independente, limites do dono | `config/risk_limits.yaml` |
| 17 | Backup diário do banco e das carteiras na VPS | dumps de 17 a 19/12 |
| 18 | Restauração do banco provada | 17/12, 412 registros, cadeia íntegra |
| 19 | Supervisão e alertas | `supervisao/estado.json` sem problemas em 19/12 |
| 20 | Manual, recuperação, backup, implantação e defeitos | `docs/fase-24x/` |
| 21 | Rotas do frontend existem na API | `tests/test_fase24x_produto.py` |

## Parecer
**Ainda não está pronta para ser declarada concluída.** O software funciona em simulação, mas há um botão de parada
que não para, parada e proteções incompletas nas carteiras de conta (corrigidas só na branch), nenhuma cópia externa
comprovada e um servidor que expira dentro da janela do teste. **Nenhuma estratégia está validada financeiramente e
operação real não é autorizada nem recomendada.**
