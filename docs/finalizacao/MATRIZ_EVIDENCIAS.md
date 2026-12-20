# Matriz de evidências — bloqueadores de segurança (20/12/2026)

**Código congelado para revisão:** `28a5d0ae3b205287f4d931c3fde302077a121ba6`, branch `claude/finalizacao-seguranca`.
Qualquer mudança de lógica depois dele exige nova revisão da diferença; commits posteriores só tocam documentos
(conferir com `git diff 28a5d0a HEAD --stat -- src tests infra`).

**Quem revisou:** um subagente que não participou da implementação, em quatro rodadas, **executando** testes próprios em
cópia limpa do commit (`git archive`): `7be9efd` (9 defeitos), `5138651` (5 novos), `8f54bc0` (2 novos), `28a5d0a`
(nenhum novo). Não é revisão humana nem externa: o Grok precisa reauditar este commit. Uma revisão feita por outro
modelo da mesma família não substitui isso.

**CI (GitHub, Linux, serviços reais de PostgreSQL e Redis, nenhum teste pulado):** `8f54bc0` verde, 1289 testes, os 5
cenários do ensaio de rollback em Docker sem falha. `28a5d0a` (o commit congelado) também verde: 1292 testes em duas execuções independentes (Validação 24-R e Ensaio de
rollback), contêiner 16/16 sondas, Windows, e os 5 cenários do ensaio de rollback sem falha (runs 50676367013 e
50676367042 no GitHub Actions).

## Matriz

| # | Problema original | Reprodução anterior | Correção | Teste posterior | Resultado independente | Risco residual | Condição de aprovação |
|---|---|---|---|---|---|---|---|
| M1 | Venda duplicada: 2FA liberava reenvio de ordem com resultado incerto | `test_d2_venda_em_dobro_descoberta_depois_e_registrada_e_para_a_conta` (mantido; roda com `liberacao_manual` ligada pela fixture `comportamento_anterior`, só em teste) | Reenvio, conciliação com saldo e liberação recusados sempre; só `encerrar-sem-reenviar` (não envia ordem); ordem entregue continua sendo procurada | `test_bloqueadores.py` (M1), versões antigas preservadas | Venda incerta não se repetiu sem restauração; nenhuma rota liga `liberacao_manual` | Corretora que não mostra a ordem em nenhuma consulta; duas instalações com a mesma chave; mais de 30 recusas seguidas + histórico atrasado | Grok reauditar; decisão do dono de aceitar os limites por escrito |
| M1b | Cópia restaurada vendia de novo | `test_d1_*` / `test_s*` | Marcador `RESTAURADO` gravado por `backup_contas.restaurar` e por `infra/restore.sh`; conta restaurada não negocia | `test_bloqueadores.py` (M6), `test_a1_*`, `test_n1_*` | Achou 9 + 5 + 2 defeitos em rodadas sucessivas; todos corrigidos e re-testados (lista abaixo) | Cópia de arquivos à mão não grava o marcador; consulta por id falhando + histórico atrasado nessa cópia | Procedimento de restauração sempre pelos dois caminhos |
| M2 | Stop-loss só no software da VPS | — | **Não resolvido em produção.** Protótipo isolado `protecao_nativa` contra corretora falsa; análise da documentação oficial | `test_protecao_nativa.py` (27) | Protótipo não é importado por nada em `src`: não protege nada em operação | Sem stop na corretora; VPS fora do ar = posição sem stop; Testnet zera todo mês | Teste na Testnet real com autorização, decisão do dono (pendência 20) |
| M3 | Rollback nunca ensaiado | Versão antiga sobre banco novo envia a ordem e **falha ao registrar** (reproduzido em Docker) | `infra/rollback.sh`, `infra/reverter_execucoes.py` com barreira; recusa ordem sem resultado e recuperação pendente | `ensaio-rollback.yml`: 5 cenários; `test_reverter_barreira.py` | Executado no CI, não pelo revisor (sem Docker local) | Falha de reversão deixa **tudo parado**, inclusive stop, até `--voltar-atual`; ensaio com dados mínimos, sem VPS, sem dados reais | Repetir o ensaio na imagem final e ensaiar na VPS nova |
| M4 | Testes independentes | — | `test_auditoria_externa`, `test_revisao_independente`, restauração, concorrência com processos, >500 negócios, parcial com consulta atrasada, interrupção de transação, chave compartilhada, Testnet zerada | Ver `REVISAO_FINAL.md` | 185 testes afetados passam, 2 pulados; sondas do revisor em cópia própria | 2 pulados localmente (no CI nenhum teste é pulado); 1 falha intermitente de `test_d3_dois_processos...` no Windows em carga, **não reproduzida** em mais de 80 repetições | Reauditoria do Grok |
| M5 | Parada global única | — | Três comandos: pausar, parar-e-proteger, parar-e-liquidar (2FA, `LIQUIDAR`); painel mostra estado por conta e posição | `test_bloqueadores.py` (M5), frontend 132 testes | Rotas de risco dão 403 sem 2FA | `parar-e-proteger` (sem 2FA) retira uma liquidação pedida antes; liquidação incerta listada à parte | Dono decide a pendência 16 (liquidar a Testnet na parada do sistema) |
| M6 | Recuperação após backup | — | Modo obrigatório: sem negociar até verificar identidade, ordens, histórico, posições; humano (2FA) conclui | `test_bloqueadores.py` (M6), `test_n2_*`, `test_a3_*` | Nenhuma rota enviou ordem em recuperação | Entre restaurar e concluir não há stop-loss; marcador permanente (conta nova também nasce em recuperação) | Confirmar no painel após restaurar |
| M7 | Revisão final | — | Esta matriz | — | — | — | — |

## Defeitos que o revisor independente achou e que foram corrigidos

| Rodada | Defeito | Correção (teste) |
|---|---|---|
| 1 | A1 venda duplicada após restaurar com >500 negócios | histórico paginado + consulta por identificador antes de enviar (`test_a1_*`) |
| 1 | A2 conta sem saída (ordem antiga sem dono) | `encerrar-sem-reenviar` cobre ordem sem dono (`test_a2_*`) |
| 1 | A3 recuperação dispensada ao reinformar a chave | nada dispensa sozinho (`test_a3_*`) |
| 1 | M1 estado "protegida" quando o stop não sairia | estado `bloqueada_sem_protecao` (`test_m1_*`) |
| 1 | M2 recuperação presa após troca legítima de conta | identidade acompanha a troca (`test_m2_*`) |
| 1 | M3 corrida em `encerrar` | releitura dentro da transação (`test_m3_*`) |
| 1 | M4 `parar-e-proteger` não cancelava liquidação | cancela (`test_m4_*`) |
| 1 | M5 Testnet zerada com chave morta sem saída | `test_m5_*` |
| 1 | B1 ordem entregue nunca avisada fora dos 500 | consulta direta (`test_b1_*`) |
| 2 | N1 busca de saídas parava no 1º id ausente (venda duplicada) | até 30 ausentes seguidos (`test_n1_*`) |
| 2 | N2 recuperação presa com chave anterior morta | confirmação `OUTRA CONTA` com 2FA (`test_n2_*`) |
| 2 | N3 entrega escondia compra própria | importa antes (`test_n3_*`) |
| 2 | N4 estado "protegida" com chave morta | `test_n4_*` |
| 3 | N4b falha de um ativo marcava o outro; N2c venda incerta + chave morta sem saída | `test_n4b_*`, `test_n2c_*` |
| 4 | corpo `{}` da rota dava 422 | aceito |

## Riscos que continuam abertos (aceitar por escrito ou resolver)

1. **N1 limite:** mais de 30 recusas seguidas antes da venda + histórico da corretora atrasado + cópia restaurada → pode vender de novo.
2. **N5:** cópia sem marcador + consulta por identificador falhando + histórico atrasado → o stop envia (escolha: bloquear toda saída deixaria a posição sem stop).
3. **Mesma chave em duas instalações:** venda dupla se uma vende entre a conferência e o envio da outra. Uma instalação por chave.
4. **Ordem invisível em toda consulta** após restaurar: a verificação aprova. A corretora é a única fonte da verdade.
5. **`-2015` (IP/permissões) é tratado como chave morta:** restrição momentânea de IP entrega a ordem em andamento ao operador (que deve conferir na corretora).
6. Baixo: falha de rede na gravação do `uid` ao concluir com `OUTRA CONTA` devolve erro 500 na rota (recuperação continua pendente: lado seguro). Não corrigido para não mudar a lógica congelada.
7. **Rollback:** após falha, tudo fica parado (inclusive stop) até `--voltar-atual`. Decisão do dono.
8. **PostgreSQL:** o caminho de ordens da Testnet é SQLite por conta (`<pasta>/<hash>.db`); não suporta PostgreSQL. Só a parada global usa o banco principal, coberta no CI com PostgreSQL real. Nada a testar no caminho de ordens.
9. **Produção atual (`82f58e3`) não tem nenhuma destas correções.** Nada foi implantado.

## Aceitação dos riscos pelo fundador

Em 20/12/2026, o fundador respondeu no chat, à pergunta sobre os riscos 1 a 5 acima para a plataforma de simulação:
"Aceito os riscos". Vale **somente** para a plataforma de simulação (Testnet, sem dinheiro real). Não vale para produção
nem para dinheiro real, e não substitui a reauditoria externa do commit `28a5d0a`, que continua pendente.

## Classificação por ambiente

| Ambiente | Situação |
|---|---|
| Laboratório | **Pronto**, sem impeditivo (revisor independente e CI). |
| Homologação isolada | **Pode**, com uma instalação por chave, sem usuários reais e conferência manual na corretora após qualquer restauração. |
| Plataforma de simulação (vários usuários) | **Riscos 1 a 5 aceitos pelo dono (20/12/2026). Ainda não aprovada:** falta a reauditoria externa conferir `28a5d0a`. Implantar só depois (`PACOTE_IMPLANTACAO.md`). |
| Produção | **Não.** Versão em produção não tem estas correções; implantação só depois de 17/01/2027 e do teste oficial (`PACOTE_IMPLANTACAO.md`). |
| Operações com dinheiro real | **Não.** O código as bloqueia; não há stop na corretora e o risco de venda duplicada não é zero. Nenhuma promessa de proteção absoluta. |

## O que não foi verificado

Binance real (inclusive paginação por `fromId`, e se ordens recusadas são consultáveis); a VPS; dados reais; `pg_restore`
real; frontend publicado; proxy, Telegram e Ollama no rollback; reinício do servidor; o revisor não executou o Docker
(o CI executou).
