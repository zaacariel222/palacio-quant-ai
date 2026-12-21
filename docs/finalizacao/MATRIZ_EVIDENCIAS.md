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
| M8 | 13 achados do revisor sobre `21c72ca` (S1 a S12 e impasse PostgreSQL) | As 13 sondas do revisor, **13 de 13 reproduzem em `21c72ca`** (controle executado em 20/12/2026) | Correções das rodadas seguintes (ver seção abaixo) | Sondas originais, adaptadas e de corrida em `sondas_revisor/` | Reexecutadas em `28a5d0a`: 9 não reproduzem, 4 ainda reproduzem (S4, S10, S11 e S12 só como medição) | S4, S10, S11 e PostgreSQL (ver seção) | Grok conferir a classificação |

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
10. **S4 (resíduo):** posição que não bate com as execuções gravadas **não é vendida** e fica `bloqueada_sem_protecao` até um humano usar `encerrar-sem-reenviar` (entrega a posição, não envia ordem). Sem stop do sistema nesse intervalo.
11. **S11:** ordem com mais negócios que a janela de `myTrades` bloqueia o stop (estado `bloqueada_sem_protecao`); a saída é a mesma de S4. Emulado com janela de 2; o limite real da Binance (500) **não foi verificado**.
12. **S10 (baixo):** 400 negócios manuais viram 402 consultas `GET /order` antes de o stop vender (latência do stop; sem venda duplicada).
13. **S5 (janela teórica):** a releitura da parada acontece dentro da transação da conta, mas o sistema e a conta são bancos SQLite distintos; uma parada que chegue entre a releitura e o commit não é impedida. Em 300 corridas reais houve 0 compras concluídas depois do retorno da parada; **não é prova** de que a janela não existe.
14. **Impasse no PostgreSQL entre `emergency_stop` e `resume`: NÃO VERIFICÁVEL no ambiente** (sem PostgreSQL local; Docker ausente). Leitura: as duas transações pegam a **mesma** trava consultiva logo no início e não há outra trava nas rotas lidas, então a inversão de ordem apontada pelo revisor não aparece. Leitura não prova ausência; nenhum teste do CI exercita as duas rotas ao mesmo tempo no PostgreSQL.
15. **S1 (evidência, não prova):** 450 corridas reais (150 sem carga, 150 com 4 e 150 com 8 processos de carga) não furaram o limite de posições; a causa observada é a recusa "parada acionada ou outro processo já agiu nesta posição", que é genérica. Em 50 das 150 corridas de cada série as **duas** ordens foram recusadas (lado seguro; a causa não foi investigada). Instâncias em threads sobre o mesmo arquivo, não processos do sistema operacional.

Os riscos 10 a 15 **não** estavam na primeira aceitação do fundador (que cobre 1 a 5); foram aceitos depois (ver abaixo).

## Reexecução das sondas do revisor contra `28a5d0a` (20/12/2026, autorizada pelo fundador)

**O que foi feito:** cópia isolada de `28a5d0a` (`git archive`), corretora falsa, plugin que recusa qualquer conexão fora
de 127.0.0.1, sem credenciais, sem alterar o código. As 13 sondas do revisor foram rodadas sem alteração; depois,
sondas adaptadas (estado final), 450 corridas do S1, 300 do S5 e 12 repetições dos testes de concorrência da suíte com 8
processos de carga em 8 núcleos. Arquivos e saída real em `sondas_revisor/` (`RESULTADOS.txt`).

**Controle de sensibilidade:** as mesmas 13 sondas contra `21c72ca` **reproduzem as 13** (PASSED = defeito
reproduzido). Logo, uma sonda que deixou de reproduzir em `28a5d0a` é capaz de ver o defeito; ainda assim, **ausência de
reprodução não é prova de correção**, e a coluna "Classe" abaixo diz o que de fato foi comprovado.

| Achado | Resultado em `28a5d0a` | Classe | Evidência e limite |
|---|---|---|---|
| S1 motor de risco em concorrência | B é recusada ("outro processo já agiu"); 0 furos em 450 corridas, com e sem carga | **Não reproduzido** | Mecanismo genérico; threads sobre o mesmo arquivo, não processos do SO; risco 15 |
| S2 mesma chave em duas contas | B não importa a posição de A: registra a ordem em `alheias` (id 1000), 0 vendas | **Corrigido e comprovado** (nesta instalação) | Mesma conta em duas instalações não se distingue de cópia restaurada: risco 3 |
| S3a Testnet zerada + cópia restaurada | 1 venda após a cópia (o defeito dava 2); o marco continua 0 | **Não reproduzido** | Não identifiquei qual mecanismo protege (o marco não é ele); não é prova |
| S3b numeração repetida | `tn_execucoes` aceita dois negócios com id 1001 de ordens diferentes; posição 0,00199 preservada | **Corrigido e comprovado** | Mesma sonda perde a posição em `21c72ca` |
| S4 posição sem execução gravada | Ainda não vende; estado `bloqueada_sem_protecao`; `encerrar-sem-reenviar` entrega a posição sem enviar ordem; depois `retomar` e `desconectar` funcionam | **Parcialmente corrigido** | Saída existe e é humana; posição sem stop do sistema até lá: risco 10 |
| S5 parada do sistema × carteira por conta | Intercalação do revisor: parada preservada, 0 posições; 300 corridas: 0 compras concluídas depois do retorno da parada (218 compras, 82 recusas) | **Corrigido e comprovado na intercalação do revisor**; corrida **não reproduzida** | Janela teórica entre releitura e commit: risco 13 |
| S6 `resume` apaga liquidação pedida durante a retomada | `resume` falha ("chegou uma nova parada"); parada e liquidação do sistema e da conta mantidas | **Corrigido e comprovado** | Mecanismo: `Store.put` conta `halt_seq`/`liquidate_seq` |
| S7 `resume` apaga parada do vigia | `resume` falha; parada mantida | **Corrigido e comprovado** (nesta intercalação) | Vale para gravações de parada via `Store.put("halt", True)` |
| S8 liberada em conta sem marco | Liberar reenvio está desativado por padrão e a nova compra é recusada (1 compra na corretora); com a liberação ligada só em teste também não houve compra em dobro | **Corrigido e comprovado** (por desativação, não por busca) | A busca de ordens liberadas só importa se a liberação for religada |
| S9 CLI com pasta errada | Pasta inexistente, banco corrompido, `DATABASE_URL` inválida: considera **parado**; não cria banco; banco válido com `halt=False` → não parado | **Corrigido e comprovado** (5 casos) | Só a CLI; PostgreSQL real não exercitado |
| S10 consultas antes do stop | 402 `GET /order` antes da venda | **Ainda reproduzível** (baixo) | Latência, não venda dupla: risco 12 |
| S11 ordem maior que a janela de `myTrades` | Stop bloqueado (0 vendas, `protecao_falhando`); estado explícito; `encerrar-sem-reenviar` funciona | **Ainda reproduzível** | Janela emulada em 2; limite real 500 não verificado: risco 11 |
| S12 custo de `_explicada` | 0,09 s (2.000 ordens) e 0,34 s (8.000), com índice; em `21c72ca`, 0,55 s e 7,85 s, varredura completa | **Corrigido e comprovado** | Medida em SQLite local, máquina de desenvolvimento |
| Impasse PostgreSQL (`emergency_stop` × `resume`) | Não executado | **Não verificável no ambiente** | Sem PostgreSQL local; só leitura: risco 14 |
| Recuperação de ordens de ativos diferentes | `_recuperar` é por ativo. Com BTC liberada (liberação ligada só em teste) e compra de ETH no meio, o BTC foi achado na reconciliação: conta parada, "a ordem liberada como não executada tinha sido executada", sem reenvio | **Não reproduzido** (a busca não é cruzada, mas a reconciliação cobre) | Dependia da liberação, hoje desativada |

**Também conferido:** `test_conselho_nao_toca_no_executor`, que o revisor viu falhar desde `d7f17e0`, passa em
`28a5d0a`. Nenhuma sonda abriu conexão externa (o plugin lançaria erro). Os testes de concorrência da suíte (5 testes,
incluindo `test_d3_*`) passaram 12 de 12 repetições sob 8 processos de carga; a falha intermitente do `test_d3` no
Windows continua **não reproduzida**, e isso não prova que não exista.

**Não executado nesta rodada:** a suíte completa de novo (o código é idêntico ao do CI verde de `28a5d0a`); Binance
real; PostgreSQL; processos do sistema operacional distintos no S1 e no S5.

## Aceitação dos riscos pelo fundador

Em 20/12/2026, o fundador respondeu no chat, à pergunta sobre os riscos 1 a 5 acima para a plataforma de simulação:
"Aceito os riscos". Vale **somente** para a plataforma de simulação (Testnet, sem dinheiro real). Não vale para produção
nem para dinheiro real, e não substitui a reauditoria externa do commit `28a5d0a`, que continua pendente.

Em 20/12/2026, depois da reexecução das sondas, o fundador respondeu no chat à pergunta sobre os riscos 10 a 15:
"Aceito 10 a 15". Mesmo alcance: **somente** a plataforma de simulação (Testnet, sem dinheiro real). O risco 14
(PostgreSQL) foi aceito **como não verificável**, não como resolvido. Nada disso vale para produção ou dinheiro real,
e a reauditoria externa de `28a5d0a` continua pendente.

## Classificação por ambiente

| Ambiente | Situação |
|---|---|
| Laboratório | **Pronto**, sem impeditivo (revisor independente e CI). |
| Homologação isolada | **Pode**, com uma instalação por chave, sem usuários reais e conferência manual na corretora após qualquer restauração. |
| Plataforma de simulação (vários usuários) | **Riscos 1 a 5 e 10 a 15 aceitos pelo dono (20/12/2026). Ainda não aprovada:** falta a reauditoria externa conferir `28a5d0a`. Os riscos 10 a 15 (reexecução das sondas) também foram aceitos em 20/12/2026. Implantar só depois (`PACOTE_IMPLANTACAO.md`). |
| Produção | **Não.** Versão em produção não tem estas correções; implantação só depois de 17/01/2027 e do teste oficial (`PACOTE_IMPLANTACAO.md`). |
| Operações com dinheiro real | **Não.** O código as bloqueia; não há stop na corretora e o risco de venda duplicada não é zero. Nenhuma promessa de proteção absoluta. |

## O que não foi verificado

Binance real (inclusive paginação por `fromId`, e se ordens recusadas são consultáveis); a VPS; dados reais; `pg_restore`
real; frontend publicado; proxy, Telegram e Ollama no rollback; reinício do servidor; o revisor não executou o Docker
(o CI executou); concorrência entre `emergency_stop` e `resume` num PostgreSQL real.
