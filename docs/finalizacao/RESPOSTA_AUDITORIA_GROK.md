# Resposta à auditoria externa do Grok (20/12/2026, somente simulação)

Base analisada: commit `6e8f974` (e `d7f17e0`, que só acrescentou o vigia do trabalhador, sem mudar estes pontos).
Tudo foi reproduzido com corretora falsa, chaves falsas e bancos temporários. Nada foi executado contra a Testnet ou a
produção. **A produção (`82f58e3`) continua sem estas correções.**

| Achado | Veredito | Situação na branch |
|---|---|---|
| D1 restauração de backup | **confirmado** | corrigido, com limite descrito abaixo |
| D2 venda duplicada | **confirmado** | reenvio automático não existe; liberação manual continua sendo um risco assumido |
| D3 concorrência | **confirmado** | corrigido para processos no mesmo servidor |
| D4 parada global | **confirmado** | corrigido; ordem já em voo não pode ser desfeita |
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
  * a Testnet é zerada periodicamente e a numeração recomeça: depois disso, reconectar a conta.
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
  estados esperados; ordem aplicada não muda mais; comparação e alerta também em transação.
* **Testes:** `test_d3_*` (dois processos reais; queda no meio da aplicação). Remover de propósito cada proteção
  (8 alterações) faz ao menos um teste falhar.
* **Risco residual:** vale para API e trabalhador no mesmo servidor sobre o mesmo arquivo SQLite. Dois servidores com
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

## Revisão independente do commit congelado

PENDENTE.
