# Ensaio do rollback (Linux, Docker, GitHub Actions)

**Run que vale:** nº 3 de `Ensaio de rollback (somente testes)`, id `50669573752`, commit `fc86b8e`, 20/12/2026, **verde**.
<https://github.com/zaacariel222/palacio-quant-ai/actions/runs/50669573752>

- Job `ensaio`: 5 cenários, 0 falhas.
- Job `suite`: **1230 testes passaram, nenhum pulado** (466 s; Linux, Python 3.12.16). `test_copia_externa.py` (só Windows)
  não roda neste workflow.

## Ambiente
- Versão antiga: imagem construída do commit `82f58e3` (o de produção), sem alteração. Nova: o commit testado.
- Os cinco arquivos de Compose da produção, mais `infra/ensaio_rollback/compose.ensaio.yml`: rede `internal` (sem saída),
  corretora falsa (`tests/fake_testnet.py` servida por HTTP) e um `sitecustomize.py` que desvia a Testnet para ela e recusa
  outros destinos. Dados, contas e chaves fictícios, gerados na hora.
- Frontend: contêiner substituto (não é o frontend). `telegram` sem token. `proxy` e `ollama` não sobem.
- Roteiro: `infra/ensaio_rollback/ensaio.py`. O rollback é sempre o próprio `infra/rollback.sh`.

## Resultados
| Cenário | O que aconteceu |
|---|---|
| Principal (passos 1 a 9) | Antiga no ar e compras com o código dela → nova migra → stop-loss na nova → `kill` no meio do envio de uma compra (`enviando`, executada na corretora, sem registro) → `rollback.sh` → a antiga resolve a ordem. Após reverter: 6 ordens / 6 negócios, iguais aos da corretora; carteiras e trilha de auditoria preservadas; `reconciliar` sem problema. Operando na antiga: 9 / 9 (2 stops e 1 compra registrados). |
| Colisão de `trade_id` e reversão parcial | `rollback.sh` saiu 1: 1 banco não revertido, 2 revertidos. Antiga subida à mão, ignorando o erro: não iniciou (`FileExistsError`), 0 ordens enviadas e bancos iguais em 45 s com o preço abaixo do stop. `--voltar-atual` religou a atual, que migrou de novo e vendeu no stop. |
| `kill` durante a migração | Morto antes do `COMMIT` do 2º banco: 1 migrado, 1 intacto, nada perdido. `rollback.sh` concluiu. |
| `kill -9` durante a reversão | `rollback.sh` saiu 137; 1 banco revertido e 1 não, ambos íntegros. Antiga subida à mão: não iniciou. Repetir `rollback.sh` concluiu e o stop da antiga registrou a venda. |
| Versão incompatível sem `rollback.sh` | **Reproduzido o envio sem registro:** a antiga sobe sobre o banco novo, envia a ordem e falha com `OperationalError: ON CONFLICT clause does not match any PRIMARY KEY or UNIQUE constraint`. Após 20 s: ordem `enviando`, 0 execuções, sem posição. |

## Tempos medidos (dados mínimos, runner do GitHub)
| Operação | Tempo |
|---|---|
| Migrar para a nova (parar, subir e bancos migrados) | 7,7 s |
| `rollback.sh` inteiro | 8,9 s |
| `--voltar-atual` | 8,6 s |

Marcas do `rollback.sh`: parar 0,7 s; reverter 0,9 s; conferido 1,3 s; `api` respondendo 4,4 s; `worker` 8,1 s;
concluído 8,8 s. O `healthcheck` do trabalhador lê o último batimento gravado, que pode ser o do processo anterior: a marca
de `worker` não prova sozinha que o novo processo já vigia. A prova no ensaio é a ordem resolvida e o stop registrado
depois. Os tempos não valem para a VPS (volume, imagens e carga diferentes).

## Como uma falha impede a subida insegura, e por quê assim
O reversor transforma a pasta `contas/testnet` em `testnet.em-reversao` e põe um **arquivo** no lugar, antes de tocar em
qualquer banco. A versão antiga faz `mkdir` nesse caminho ao iniciar, então `api` e trabalhador não sobem. A barreira só
sai quando todos os bancos foram revertidos.
- Trancar só o banco com problema (permissão ou renomear) não serve: o `todas()` antigo não isola um banco ilegível (a
  vigilância de todas as contas pararia a cada ciclo) e um banco renomeado seria recriado vazio.
- Vale também para interrupção: a barreira já está lá antes do primeiro banco mudar.
- Reversível (`--liberar`), nada é apagado, funciona mesmo como root e não depende de o operador ler o erro.
- Não exige alterar o código antigo.
- **Custo:** depois de uma falha nada sobe, **nem o stop-loss**, até `rollback.sh --voltar-atual`. É uma escolha: religar a
  atual sozinho retiraria a barreira com o erro possivelmente ignorado.

## Riscos que continuam
- **Subir a antiga à mão sem ter rodado o `rollback.sh` não é impedido** (é o cenário "incompatível"). Não há como impedir
  sem alterar o código antigo ou fazer a versão nova sabotar o próprio banco.
- Ordem `enviando`/`incerta` não bloqueia a reversão: a antiga a consulta na corretora (ensaiado com a ordem que chegou).
  Se a ordem **não tiver chegado**, o código antigo a marca `nao_enviada` e não a repete (lido no código, não ensaiado):
  num stop-loss, a posição ficaria sem proteção. Conferir na corretora depois do rollback.
- Voltar reabre os defeitos de parada e stop-loss da versão antiga.

## Não verificado
- VPS, dados reais, conteúdo real do Postgres, frontend real, `proxy`, Telegram com token, `ollama`, reinício da máquina.
- Só com teste de unidade (`tests/test_reverter_barreira.py`), não no Docker: ordem `nao_enviada`, banco com defeito e
  conciliação de caixa (`ACEITAR_CONTA_PARADA=1` nunca passou pelo `rollback.sh`).
- `--voltar-atual` **depois** de o `git checkout` já ter trocado o código: não rodou no CI; só numa simulação local com um
  `docker` de mentira (os dois checkouts funcionaram).
- Caminhos de erro do `rollback.sh`: checkout impedido por arquivo modificado, `/health` que não volta em 5 min, `kill` do
  próprio script.
- Os testes não foram executados no Windows nesta rodada.

## Histórico das execuções
| Run | Commit | Resultado |
|---|---|---|
| 1 (`50666150856`) | `0c28aad` | Vermelho: erro do ensaio (`SUPABASE_URL` fictícia sem https). Suíte: 1230 passaram. |
| 2 (`50667990753`) | `84e8020` | Vermelho: o desvio não cobria o `opener` da versão nova (a rede fechada barrou a chamada) e o `rollback.sh` não descobria a versão atual após implantação interrompida (**defeito real, corrigido**). |
| 3 (`50669573752`) | `fc86b8e` | Verde. |
