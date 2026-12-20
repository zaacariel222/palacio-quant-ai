# Recuperação após restaurar backup, venda incerta e parada

Implementado na branch experimental e testado com corretora falsa (`tests/test_bloqueadores.py`). **Não instalado.**

## Depois de restaurar
`infra/restore.sh` e `python -m palacio.backup_contas restaurar` gravam `testnet/RESTAURADO`. Enquanto a conta não for
concluída, ela **não compra nem vende** (nem stop-loss, nem liquidação) e cada posição aparece como sem proteção.

1. `POST /api/binance-testnet/recuperacao/verificar`: identidade da conta, ordens, histórico, posições e saldo.
2. Resolver o que aparecer. Ordem importada na verificação conta como divergência: conferir e verificar de novo.
3. `POST .../recuperacao/concluir` (2FA): devolve as proteções. Comprar ainda exige `retomar`.

Nada dispensa a recuperação sozinho, nem conta nova nem reinformar a chave. A verificação pergunta à corretora, pelo
identificador, por cada saída que o sistema teria enviado para cada posição, e lê o histórico inteiro (paginado).

Se a conta conectada for outra (a anterior deixou de existir) e não houver posição nem ordem a conferir, conclua pela API
com `{"confirmacao": "OUTRA CONTA"}` (2FA); o painel ainda não tem esse campo.

O marcador de restauração é permanente: conta criada depois também nasce em recuperação e precisa ser concluída. A busca de
saídas para após 30 identificadores seguidos sem resposta, e o histórico paginado tem teto de 50 mil negócios.
"Parar e proteger" (sem 2FA) retira uma liquidação pedida antes: deixar de vender é o lado conservador.

**Cópia sem marcador** (arquivos copiados à mão): se além disso a consulta da ordem falhar e o histórico atrasar, o
stop-loss envia. É escolha: bloquear toda saída quando só uma consulta falha deixaria a posição sem stop.

**Ainda pode vender de novo:** se a corretora atrasar e não mostrar a ordem em nenhuma consulta, ou se duas instalações
usarem a mesma chave. Nenhuma das duas situações é eliminável só com dados locais.

**Custo assumido:** entre a restauração e a conclusão não há stop-loss. Confira e proteja na corretora se demorar.

**Limites:** copiar arquivos à mão, sem os dois procedimentos, não grava o marcador (crie o arquivo você mesmo). O banco
PostgreSQL do sistema não tem modo de recuperação; o marcador vale para as contas da Testnet. A identidade é conferida
pelo `uid` da conta ou, em bancos antigos, por uma ordem já conhecida.

## Ordem sem resultado
Nunca é reenviada: nem por tempo, nem por -2013, nem por saldo, nem com 2FA. Se a corretora mostrar a ordem, ela é
registrada sozinha. Se não mostrar, o ativo fica sem venda automática. Saída, sem enviar nada:
`POST .../encerrar-sem-reenviar` (2FA, frase `ENCERRAR <ATIVO>`). A posição sai da carteira gerida ao custo médio, a
conta para e **a proteção dessa posição passa a ser sua**, na corretora. Se a ordem aparecer depois, é registrada como
`executada_fora`, sem mexer de novo na carteira, e o aviso manda conferir se você não vendeu duas vezes.

`liberar-reenvio` passou a recusar sempre. `conciliar-posicao` só aceita resultado que **não** deixe quantidade sob
venda automática. O comportamento anterior continua reproduzido em testes, por um atributo que nenhuma configuração liga.

## Três comandos de parada (conta Testnet)
| Comando | Rota | 2FA | Compras | Stop e alvo | Cancela | Vende |
|---|---|---|---|---|---|---|
| Pausar | `/pausar` | não | bloqueia | continuam | nada | não |
| Parar e proteger | `/parar-e-proteger` | não | bloqueia e desliga o automático | continuam | só compras | não |
| Parar e liquidar | `/parar-e-liquidar` + `LIQUIDAR` | sim | bloqueia | continuam | ordens do Palácio | o que não for incerto |

A resposta e o resumo da conta trazem o estado de cada posição: `protegida_pelo_trabalhador`, `ordem_em_andamento`,
`protecao_falhando`, `aguardando_reconciliacao_sem_protecao`, `recuperacao_sem_protecao` ou
`entregue_ao_operador_sem_protecao`. "Protegida pelo trabalhador" não é proteção na corretora: com a VPS fora, não há
stop (`PROTECAO_NATIVA.md`).
