# 24-X — Defeitos ainda presentes na produção (19/12/2026)

**Instalado:** backend no commit 82f58e3; frontend montado na VPS a partir de `frontend-build/fonte`.
**Branch 24-X:** correções abaixo com teste, **não publicadas**. Nada foi implantado.

## Exposição atual (leitura de 19/12)
2 carteiras de conta, sem posições, ordens ou execuções. 1 conta da Testnet conectada, **automática ligada**, sem ordens.
Ou seja, D2 a D5 ainda não causaram efeito, mas aparecem na primeira compra ou parada.

## Instalado na VPS
| # | Gravidade | Defeito | Evidência | Na branch 24-X |
|---|---|---|---|---|
| D1 | **Alta** | O botão "PARAR SISTEMA" do topo só para o simulador do navegador; o backend continua operando e a tela diz que as ordens estão bloqueadas | `AppShell.tsx` `StopDialog` chama `setHalted` local | Não corrigido (frontend fora do repositório) |
| D2 | **Alta** | A parada de emergência do sistema não impede compra nas carteiras de conta nem na Testnet: a decisão BUY é replicada mesmo com o sistema parado | Teste reproduziu a compra | **Corrigido** (`service._replicar`) |
| D3 | **Alta** | "Parar e liquidar" não liquida as carteiras de conta | Teste | **Corrigido** (`service.emergency_stop`, `contas.pedir_liquidacao`). A Testnet continua com liquidação própria, por conta |
| D4 | **Alta** | Stop-loss e take profit das contas não rodam entre ciclos quando a carteira do sistema está sem posição | Teste | **Corrigido** (`service.protect`) |
| D5 | Média | Uma decisão HALT replicada deixa a carteira de conta parada para sempre: `resume` não a libera | Teste | **Corrigido** (`service.resume`, `contas.retomar`) |
| D6 | Média | Tela Ordens: "Executadas" vem vazia e "Rejeitadas" mostra ordens executadas | `BackendLedger.tsx` compara com `filled` | Não corrigido (frontend) |
| D7 | Média | Painel e Configurações mostram "Motor ativo" com o backend parado | usam `s.halted` local | Não corrigido (frontend) |
| D8 | Baixa | Textos fixos: "Binance: pendente", "Ordens pendentes 0"; custo de IA do sistema aparece como se fosse da conta | `overview.tsx` | Não corrigido (frontend) |
| D9 | Baixa | `/openapi.json` público (descreve as rotas; os dados continuam protegidos) | GET sem login: 200 | Não corrigido |
| D10 | Média | Correções das fases 24-J em diante (portão, objeções, custos, reparo) não publicadas | `docs/fase-24u/PLANO_CONCLUSAO_PRODUTO.md` | Aguardam o fim do teste |

## Operação (não é código do produto)
| # | Gravidade | Problema | Evidência |
|---|---|---|---|
| O1 | **Crítica** | VPS `non_renewing`, expira em **14/01/2027 13:24 UTC**, cerca de 10h30 antes do fim do último dia do teste | API da Hostinger, leitura de 19/12 |
| O2 | **Crítica** | Nenhum backup do provedor (lista vazia) e nenhuma cópia externa diária comprovada. O critério **T5** do pré-registro exige cópia diária fora da VPS | API da Hostinger; no PC não há tarefa agendada nem pasta nos destinos usuais |
| O3 | Média | `infra/puxar_backups.ps1` falha em checkout Windows (CRLF): o `cd` no servidor não acontece | Reproduzido com comandos inofensivos. **Corrigido na branch** |
| O4 | Média | A pasta de produção tem alterações não commitadas (`infra/Caddyfile` e `docker-compose.frontend.yml` com o bloco do SaveFlow, `research/fase063/deploy/configs.json`). `git checkout`/`pull` pode falhar ou derrubar o SaveFlow | `git status` na VPS |
| O5 | Média | `docs/rc1/ROLLBACK_PLAN.md` usa `docker compose` sem os `-f`; a produção usa 4 arquivos e o serviço `telegram` só existe em um deles | rótulos dos contêineres |
| O6 | Média | Cron diário `docker image prune -af` apaga imagens de retorno não usadas | `/etc/cron.d/docker-image-prune` |
| O7 | Pendente do dono | Revogação da chave antiga: **NÃO VERIFICÁVEL** daqui. Em 19/12, `/root/.bash_history` não tinha nenhuma ocorrência de `sk-ant-` | leitura na VPS |

## Como agir com a versão instalada, sem publicar nada
Numa parada de emergência: (1) `python -m palacio halt` no servidor; (2) parada da Testnet na tela da conta
(`POST /api/binance-testnet/parada-emergencia`). **Não confie no botão do topo.** Não há comando instalado que pare
só as carteiras de conta; parar o `worker` impede novas compras, mas também desliga as proteções.
