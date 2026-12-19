# 24-X — Auditoria do frontend e do backend (19/12/2026)

Escopo: código da API, carteiras de conta, serviço, infraestrutura e frontend da VPS. Não refaz
`docs/rc1/SECURITY_AUDIT.md`. Não houve teste de intrusão. A revisão independente é a missão 7.

## Verificado e sem problema
| Item | Evidência |
|---|---|
| Rotas privadas exigem login | produção: `/api/wallet`, `/wallet`, `/api/office` sem token dão 401 |
| `/metrics` fechado no proxy | 404 |
| Sem dinheiro real | `/health` informa `real_money:false` |
| CORS sem curinga, com o domínio do frontend | `app.py` recusa `*`; `.env` da VPS lista `quantraderai.` |
| 2FA exigido no servidor | `PALACIO_REQUIRE_MFA=1`; papéis conferidos em cada rota |
| Token não vai na URL do WebSocket | `live.py`, `websocket.ts` |
| Firewall | `ufw`: só 22, 80 e 443 |
| `.env` com permissão 600; pasta de backups só do root | leitura na VPS |
| Frontend usa só o token da sessão, nunca token de serviço | `services/api.ts` |

## Achados
Lista completa em `DEFEITOS_EM_PRODUCAO.md`. O padrão comum dos graves (D1 a D5): **a parada de emergência e as
proteções foram feitas para a carteira do sistema e não acompanharam as carteiras de conta nem a tela nova**.

## Correções feitas nesta branch (não publicadas)
| Arquivo | Mudança |
|---|---|
| `src/palacio/service.py` | `protect` roda as carteiras de conta antes do retorno antecipado; `_replicar` não replica BUY com o sistema parado; `emergency_stop` com liquidação pede liquidação às contas; `resume` libera as contas |
| `src/palacio/contas.py` | novos `pedir_liquidacao` e `retomar`; `proteger` limpa o pedido em carteira sem posição |
| `infra/puxar_backups.ps1` | remove o retorno de carro do script enviado ao servidor |
| `tests/test_fase24x_produto.py` | 7 testes: os 4 defeitos (falhavam antes), o contrato tela x API (rotas e campos) e o script |

Motor de risco (`palacio/risk`), limites, estratégia e arquivos congelados **não foram tocados**.

## Limites residuais
- A retomada do sistema libera todas as carteiras de conta (não há outra origem de parada nelas hoje).
- Parada do sistema não liquida a Testnet; isso continua sendo ação da própria conta.
- Venda e fechamento decididos pelo conselho continuam replicados com o sistema parado (reduzem exposição).
- Frontend: telas com login, `vitest` e a versão do Lovable **não verificados**.
