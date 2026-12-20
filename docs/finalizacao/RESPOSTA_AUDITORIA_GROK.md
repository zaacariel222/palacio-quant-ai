# Resposta à auditoria externa do Grok (20/12/2026, somente simulação)

Base analisada: commit `6e8f974` (e `d7f17e0`, que só acrescentou o vigia do trabalhador, sem mudar estes pontos).
Tudo foi reproduzido com corretora falsa, chaves falsas e bancos temporários. Nada foi executado contra a Testnet ou a
produção. **A produção (`82f58e3`) continua sem estas correções.**

| Achado | Veredito | Situação na branch |
|---|---|---|
| D1 restauração de backup | **confirmado** | corrigido nos casos testados; há limites descritos abaixo |
| D2 venda duplicada | **confirmado** | não há reenvio automático; liberar e conciliar à mão continuam sendo riscos assumidos |
| D3 concorrência | **confirmado** | corrigido para processos no mesmo servidor |
| D4 parada global | **confirmado** | corrigido nos caminhos testados; ordem já em voo não pode ser desfeita |
| D5 stop-loss | **confirmado como risco** (não há proteção na corretora) | janela reduzida; risco permanece |

Como repetir: `pytest tests/test_auditoria_externa.py`. Sobre o código anterior (`d7f17e0`), 22 dos 27 testes então
existentes falhavam; com as correções todos passam (o 28º, do `resume`, foi escrito depois). Os 5 que já passavam
antes guardam comportamentos que já estavam certos.

## D1: restauração de backup

* **Reprodução:** cópia com a posição e sem linhas em `tn_execucoes`; o stop vendia de novo (2 vendas). Histórico
  parcial: vendia quantidade errada. Compra feita depois da cópia: não era percebida.
* **Causa:** `_recuperar` devolvia "tudo certo" quando o maior negócio local era 0 e só era chamado antes de vendas.
* **Correção:** venda exige que a posição seja exatamente o que as execuções gravadas produzem; ao conectar grava-se o
  último número de negócio de cada ativo (`marco_{ativo}`) e toda ordem, de compra ou venda, confere o histórico depois
  dele; ordem desconhecida é importada e a conta para. Sem resposta da corretora, não se envia.
* **Outro defeito achado junto:** o número do negócio é único por ativo, mas era a chave única da tabela; dois ativos
  podiam colidir e uma execução se perdia. A tabela é migrada ao abrir o banco (testado com o formato antigo).
* **Testes:** `test_d1_*`, `test_banco_antigo_*`, `test_d3_mesmo_numero_de_negocio_*`.
* **Risco residual:**
  * cópia restaurada **e** corretora ainda sem mostrar a ordem: nada local permite descobrir;
  * conta conectada antes desta versão, sem nenhuma execução gravada: o ponto de partida é o primeiro histórico visto,
    então uma cópia anterior à primeira compra não é detectada;
  * a consulta traz no máximo os negócios mais recentes que a corretora devolve por padrão (500 na Binance);
  * a Testnet é zerada periodicamente e a numeração recomeça: reconectar uma conta **sem posição aberta** reconhece o
    recuo; sem reconectar, a detecção de cópia fica desligada (com posição aberta, ver N6 abaixo).
  * ordem de outra instalação que use a mesma chave e o mesmo identificador de conta é tratada como desta conta: não
    usar a mesma chave da Testnet em dois servidores.
* **Saída quando a conta bloqueia:** posição que o histórico não explica, ou ordem antiga sem dono, suspende a venda
  daquele ativo (inclusive o stop-loss). `conciliar-posicao` (2FA, risco declarado, saldo conferido) primeiro importa o
  que a corretora mostra, desconta vendas antigas sem dono e faz o restante da posição gravada passar a valer, com o
  caixa. Se ela já tiver sido vendida sem a corretora mostrar, será vendida de novo.
* **Depois de restaurar um backup:** manter o trabalhador parado, conferir as ordens na corretora e só então iniciar.

## D2: venda duplicada

* **Reprodução:** venda executada, resposta perdida, `GET order` com -2013 e `myTrades` vazio ao mesmo tempo;
  `liberar_reenvio` aceitava e o stop vendia em dobro.
* **Causa:** tempo decorrido (60 s) + -2013 + 2FA eram tratados como prova de que a ordem não existia.
* **Correção:** nada é reenviado sozinho. Liberar exige declarar que aceita a execução dupla (`aceito_risco`, com texto
  na tela); é recusado se o saldo da corretora andou no sentido da ordem; antes de qualquer nova ordem as liberadas são
  procuradas de novo e, se apareceram, são registradas e a conta para.
* **Mudança em teste anterior:** os três `liberar_reenvio` de `test_final_parada.py` passaram a declarar o risco. A
  exigência ficou mais forte, não mais fraca.
* **Testes:** `test_d2_*`.
* **Risco residual:** se as consultas **e** o saldo estiverem atrasados e a pessoa liberar, a venda pode sair duas
  vezes. Não há como provar ausência; a alternativa é nunca liberar e esperar a corretora.

## D3: concorrência

* **Reprodução:** dois processos, cada um com sua conexão, encontrando-se entre "não há ordem pendente" e a gravação:
  2 ordens enviadas. Resposta atrasada rebaixava uma ordem já aplicada.
* **Causa:** `threading.RLock` só vale dentro de um processo; a decisão era tomada fora da transação que gravava.
* **Correção:** tudo é relido dentro da transação de escrita (`BEGIN IMMEDIATE`); mudanças de estado só partem dos
  estados esperados; ordem aplicada não muda mais; comparação e alerta também em transação; na compra, se a carteira
  mudou desde a avaliação do risco, a ordem é recusada.
* **Testes:** `test_d3_*` (dois processos reais; queda no meio da aplicação). Remover de propósito cada proteção
  (8 alterações) faz ao menos um teste falhar.
* **Risco residual:** vale para API e trabalhador no mesmo servidor sobre o mesmo arquivo SQLite; a ordem de travas no PostgreSQL entre
  parada e retomada foi alinhada, sem teste que reproduza o impasse. Dois servidores com
  cópias separadas não são suportados.

## D4: parada global

* **Reprodução:** com a parada do sistema ativa, os comandos de teste da CLI compravam; parada da conta respondia sem
  aviso com compra em voo; liquidação pedida nesse instante se perdia; `retomar` apagava parada recém-chegada; tirar o
  ativo dos limites desligava o stop-loss; a compra simulada passava numa janela entre verificar e gravar.
* **Causa:** a parada do sistema era um parâmetro opcional de cada chamador; faltavam reconferências na gravação.
* **Correção:** a própria conta consulta a parada do sistema (serviço e CLI; se a CLI não conseguir ler, considera
  parado); respostas listam ordens em voo; o pedido de liquidação permanece enquanto houver compra sem resultado;
  `retomar` (conta e sistema) recusa se chegou outra parada; saída de posição não depende da lista de ativos; a compra
  simulada relê a parada na transação.
* **Testes:** `test_d4_*`.

| Ação | Bloqueia compras | Stop-loss e alvos | Cancela ordens abertas | Liquida |
|---|---|---|---|---|
| Parada do sistema | tudo | continuam | não | só carteiras simuladas, se pedido |
| Parada de uma conta Testnet | só a conta | continuam | sim | só se pedido (2FA) |

A política de liquidação da Testnet **não foi alterada**: a parada do sistema não a liquida (decisão do fundador).

* **Risco residual:** ordem já enviada à corretora pode executar depois da parada; o sistema avisa, não desfaz.

## D5: stop-loss

* **Situação:** a proteção é o trabalhador consultando o preço; não há ordem de stop guardada na corretora.
* **Correção:** ordem sem resultado passa a ser procurada a cada ciclo de pelo menos 5 s no primeiro minuto (antes,
  só após 60 s); inconsistência de um ativo não tira a proteção dos outros; o vigia agora também observa a thread do
  stop-loss; alertas seguem escalando (120, 30 e 5 min).
* **Testes:** `test_d5_*`, `test_vigia.py`.
* **Proteção nativa (STOP_LOSS_LIMIT/OCO):** avaliada, **não implementada**. Funcionaria com o sistema fora do ar, mas
  cria um segundo vendedor: exige cancelar antes de qualquer venda nossa e tratar o resultado desconhecido desse
  cancelamento, e a ordem-limite pode não executar numa queda forte. Fazer isso sem ensaio na Testnet abriria o
  próprio D2. Pendência 20.
* **Risco residual:** com servidor ou rede fora, a posição fica sem proteção. Venda desconhecida que nunca aparece deixa
  o ativo sem stop-loss até uma pessoa decidir.

## Revisão independente de `21c72ca` e correções

Um revisor que não participou da implementação reprovou o commit: D1 a D5 "corrigidos em parte", com 13 defeitos
reproduzidos, dois deles criados pela própria correção. Todos viraram teste em `tests/test_revisao_independente.py`;
os 13 falham em `21c72ca`. (S10 continua sem correção.)

| # | Defeito | Tratamento |
|---|---|---|
| S1 | dois processos furavam os limites de risco | compra recusada se a carteira mudou |
| S2 | uma conta adotava e vendia a posição de outra com a mesma chave | o identificador da ordem leva a marca da conta |
| S3a/b | Testnet zerada: proteção desligada e compra perdida | recuo de numeração reconhecido ao reconectar **sem posição aberta**; chave da tabela ampliada |
| S4 | stop-loss bloqueado sem saída | conciliação humana |
| S5 | carteira por conta comprava com o sistema parado | relê a parada do sistema na gravação |
| S6/S7 | `resume` apagava liquidação e paradas do vigia | toda parada é numerada; liquidação reaplicada |
| S8 | ordem liberada não procurada em conta sem marco | procurada |
| S9 | CLI com pasta errada se julgava liberada | considera parado |
| S10 | muitos negócios manuais atrasam o primeiro stop | **não corrigido** (uma consulta por ordem, só na primeira vez) |
| S11 | histórico cortado em 500 bloqueava o stop | pede os negócios da ordem |
| S12 | conferência lenta com banco travado | índice por ordem |

Mudanças em testes escritos na rodada anterior: dois acompanham a nova chave da tabela, um espera mais tempo pelos
processos filhos (60 → 180 s) e um passou a substituir também o transporte da cotação pública, que ia à internet.

### Segunda rodada, sobre `f17a719` (não aprovado)

| # | Defeito | Tratamento |
|---|---|---|
| N1 | **impeditivo:** em banco já usado, saída recusada antes da atualização nunca mais era enviada | as tentativas antigas voltam a contar |
| N2 | voltar à versão anterior quebrava o registro depois do envio | `infra/reverter_execucoes.py` (obrigatório antes de voltar) |
| N3 | conciliar sem inconsistência vendia de novo | importa antes o que a corretora mostra; recusa se não há o que conciliar |
| N4 | conciliar não fechava o caixa | o caixa gravado passa a valer junto com a posição |
| N5 | zeramento sem execução local não reiniciava o marco | compara também com o marco |
| N7/N8 | retomada recusada apagava parada ou liquidação das carteiras | restauradas |
| N6 | Testnet zerada **com posição aberta**: não dá para reconectar nem desconectar | **não corrigido**; liquidar antes, se a chave ainda responder |

Também só documentado: CLI sem `DATABASE_URL` num servidor PostgreSQL com um `palacio.db` antigo se julga liberada.

**Voltar de versão:** seguir o rollback de `PACOTE_IMPLANTACAO.md` (reverter os bancos antes de subir a versão antiga;
**não ensaiado**).

### Terceira rodada, sobre `414acf9`

Sem impeditivo para entrega como experimental. Não achou caminho em que atualizar um banco usado deixe a posição sem
stop-loss. Achados tratados: o roteiro de rollback não funcionava como escrito (R1); o script dizia sucesso em pasta
errada (R2) e não avisava sobre conciliação de caixa (P5); conciliar parava na primeira ordem antiga e podia vender de
novo (P1).

### Quarta rodada, sobre `4c556cd` (não aprovado)

A correção de P1 piorou o caso comum: ao importar uma ordem nova, a ordem antiga sem dono anterior a ela era
esquecida, e o stop vendia de novo o que já tinha sido vendido (Q1/Q2). Agora o ponto de partida da conferência não
passa de uma ordem antiga enquanto ela não for revisada. O roteiro de rollback também foi completado (diretório,
variáveis, arquivo ausente na versão antiga e o que fazer em caso de aviso).

**Não corrigido (P2):** venda antiga de outra instalação com a mesma chave é descontada da posição na conciliação, e as
moedas ficam na corretora sem stop-loss. Não compartilhar a chave entre instalações. **Não verificado:** histórico de
negócios atrasado no momento de reconectar poderia ser tomado por zeramento.

## Auditoria dos próprios testes

Subagente independente, sobre `d7f17e0`: nenhuma asserção afrouxada ou `skip` acrescentado no histórico. Defeitos:

| Achado | Tratamento |
|---|---|
| 6 de 7 proteções de concorrência podiam ser removidas sem teste falhar | testes novos; 8 de 8 alterações detectadas |
| `test_final_parada.py:312` injeta a parada antes da releitura, não durante o envio | mantido; novo teste injeta no envio |
| `:370` restaura a consulta antes de verificar; `:630` não atrasa as duas juntas | mantidos; `test_d2_tudo_atrasado_*` |
| `:700` diz "sem histórico" mas só derruba `myTrades` | mantido; o caso real é `test_d1_copia_com_posicao_*` |
| `:185` diz "processos separados" e usa threads | mantido; `test_d3_dois_processos_*` usa processos |
| `:430` tem código morto (`conta.historico` não existe) | mantido, sem efeito |
| Corretora falsa sem execução parcial, atraso de saldo nem limite de 500 | atraso simulado nos testes novos; limite de 500 **não** simulado |

Mudança de desenho anterior, registrada: uma venda desconhecida passou a bloquear a proteção daquele ativo até uma
pessoa liberar (antes havia reenvio automático).

### Quinta rodada, sobre `47cb3d3` (último código revisado)

**Sem impeditivo para entregar como experimental. Não é aprovação para instalar em produção.** Os cenários das rodadas
anteriores (Q1, Q2, N1 em bancos das duas versões anteriores) deixaram de se reproduzir; não achou venda em dobro nem
atualização comum de banco usado que deixe posição sem stop-loss. Depois de `47cb3d3` mudaram **só documentos**
(este e o roteiro de rollback, corrigido conforme as três observações do revisor e não revisado de novo).

CI de `47cb3d3`: suíte Linux com 1.224 testes aprovados e nenhum pulado; contêiner e Windows aprovados.

### O que continua em aberto

| Item | Condição para acontecer | Efeito |
|---|---|---|
| Compra antiga sem dono depois da cópia | cópia restaurada e conciliação manual | só as vendas antigas são descontadas; a quantidade comprada fica sem stop-loss |
| Venda antiga descontada não credita caixa | idem | patrimônio menor; a conta pode parar por perda diária até o dia seguinte |
| P2: chave compartilhada entre instalações | conciliação manual | moedas podem ficar na corretora sem stop-loss |
| N6: Testnet zerada com posição aberta | zeramento | não reconecta nem desconecta |
| S10: muitos negócios manuais | primeira conferência | primeiro stop atrasado |
| CLI sem `DATABASE_URL` com `palacio.db` antigo | uso incorreto da CLI | julga o sistema liberado |

**Não verificado por ninguém:** Docker, compose e o rollback executados; PostgreSQL neste caminho de ordens; Binance
real (limite de 500 negócios e histórico atrasado). O "22 dos 27" e as 8 alterações de concorrência são medições do
autor, não repetidas pelo revisor. Na primeira versão (`21c72ca`), um teste da CLI consultava preço público na Testnet
(sem credenciais), inclusive nas execuções locais; corrigido em `f17a719`.
