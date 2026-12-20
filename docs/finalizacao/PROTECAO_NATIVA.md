# Stop-loss guardado na corretora (experimental)

Situação em 20/12/2026: **investigação e protótipo isolado**. Nada no sistema usa o código novo. Nenhuma
chave foi usada, nenhuma ordem foi enviada, nenhuma API da Binance foi chamada. Só documentação pública
foi lida. Esta proteção **não é absoluta** e não está em uso: hoje o stop continua dependendo do
trabalhador local.

Arquivos: `src/palacio/protecao_nativa/__init__.py` e `tests/test_protecao_nativa.py`.

## 1. O que a documentação oficial diz

Siglas das fontes (repositório oficial `github.com/binance/binance-spot-api-docs`, lido em 20/12/2026):

- **REST**: https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md
- **FILTROS**: https://github.com/binance/binance-spot-api-docs/blob/master/filters.md
- **ENUMS**: https://github.com/binance/binance-spot-api-docs/blob/master/enums.md
- **ERROS**: https://github.com/binance/binance-spot-api-docs/blob/master/errors.md
- **TRAILING**: https://github.com/binance/binance-spot-api-docs/blob/master/faqs/trailing-stop-faq.md
- **FAIXA**: https://github.com/binance/binance-spot-api-docs/blob/master/faqs/price_range_execution_rules.md
- **CONTAGEM**: https://developers.binance.com/docs/binance-spot-api-docs/faqs/order_count_decrement
- **TESTNET**: https://developers.binance.com/docs/binance-spot-api-docs/testnet/general-info
- **TESTNET-REST**: https://github.com/binance/binance-spot-api-docs/blob/master/testnet/rest-api.md

### Tipos de ordem

- `STOP_LOSS` exige `quantity` e `stopPrice` ou `trailingDelta`, e vira ordem **a mercado** quando a
  condição é atingida (REST, "New order").
- `STOP_LOSS_LIMIT` exige `timeInForce`, `quantity`, `price` e `stopPrice` ou `trailingDelta` (REST).
- Stop de venda: o gatilho fica abaixo do último preço negociado (REST). Gatilho inválido é recusado com
  "Order would trigger immediately." (ERROS).
- OCO (`POST /api/v3/orderList/oco`): duas ordens, uma `STOP_LOSS`/`STOP_LOSS_LIMIT` e outra
  `LIMIT_MAKER`/`TAKE_PROFIT`/`TAKE_PROFIT_LIMIT`; a ativação de uma cancela a outra. Na venda: preço de
  cima > último preço > gatilho de baixo. Soma 2 ordens em `MAX_NUM_ORDERS` (REST, "New Order list - OCO").
- Cancelar uma perna da lista cancela a lista inteira (REST, "Cancel Order list").
- Trailing: `trailingDelta` em pontos-base; o stop de venda dispara após queda a partir da máxima desde o
  envio; `stopPrice` é opcional e adia o início do acompanhamento; também vale na perna contingente do OCO
  (TRAILING).

### Identificadores e consultas

- `newClientOrderId` é "único entre ordens abertas"; o mesmo ID **é aceito de novo** depois que a anterior
  foi executada (REST, "New order"). `listClientOrderId` segue regra parecida (REST, OCO).
  Consequência: o ID sozinho **não garante** que uma ordem não seja enviada duas vezes.
- "Duplicate order sent." significa ID já em uso (ERROS). O protótipo exige que isso seja tratado como
  resultado desconhecido, não como recusa.
- `-2013 NO_SUCH_ORDER` é "ordem não existe" (ERROS). A consulta de ordem lê "Memory => Database" e a API é
  declarada assíncrona, com atraso possível; envio e cancelamento vêm do motor de casamento (REST, "Data
  Sources", "Query order", "Cancel order"). Logo, "não achei" não prova que não chegou.
- HTTP 5xx, `-1006` e `-1007`: estado de execução **desconhecido** (REST, "HTTP Return Codes"; ERROS).
- `-2026`: ordem cancelada ou expirada sem execução há mais de 90 dias é arquivada (ERROS).
- `recvWindow`: padrão 5000 ms, máximo 60000; o servidor confere a janela antes de encaminhar ao motor
  (REST, "Timing security"). Isso limita a chegada tardia de um pedido, mas não limita o atraso das
  consultas (a documentação não dá um número).

### cancelReplace

- `POST /api/v3/order/cancelReplace`, modos `STOP_ON_FAILURE` (não tenta a nova se o cancelamento falhar) e
  `ALLOW_FAILURE` (tenta mesmo assim) (REST).
- Pode ter sucesso parcial: HTTP 409 (REST); `-2021` falha parcial, `-2022` falha total (ERROS). Pode
  cancelar e **não** criar a nova, mesmo em `STOP_ON_FAILURE`, deixando a posição sem stop.
- `cancelRestrictions` permite cancelar só se `NEW` ou só se `PARTIALLY_FILLED`; caso contrário `-2011` (REST).
- O protótipo **não usa** cancelReplace: cancela, confirma e cria, em passos separados. Nunca usar
  `ALLOW_FAILURE` para stop: poderia criar a nova sem ter cancelado a antiga.

### Estados, parciais e liquidez

- Estados incluem `NEW`, `PARTIALLY_FILLED`, `FILLED`, `CANCELED`, `EXPIRED`, `EXPIRED_IN_MATCH`;
  `PENDING_CANCEL` não é usado (ENUMS).
- Motivos de expiração incluem `INSUFFICIENT_LIQUIDITY` e `EXECUTION_RULE_PRICE_RANGE_EXCEEDED` (ENUMS).
- Regra de faixa de preço: ordem tomadora fora da faixa é expirada (FAIXA). Uma venda a mercado num colapso
  pode, portanto, **não executar inteira**.
- `STOP_LOSS_LIMIT` disparado que não casa permanece no livro se `GTC`; se o preço saltar abaixo do limite,
  não vende. Isso decorre do funcionamento de ordem limitada; **NÃO VERIFICADO** como frase explícita na
  documentação.

### Saldo travado

- A conta informa `free` e `locked` por ativo (REST, "Account information"); `MAX_POSITION` soma os dois
  (FILTROS).
- **NÃO VERIFICADO**: frase oficial afirmando que um stop ainda não disparado trava o ativo base, e como o
  OCO trava (uma vez ou duas). A corretora falsa assume que trava uma vez. O protótipo **não depende** disso
  para impedir venda dupla.

### Filtros e limites

- `MAX_NUM_ALGO_ORDERS`: máximo de ordens "algo" (`STOP_LOSS`, `STOP_LOSS_LIMIT`, `TAKE_PROFIT`,
  `TAKE_PROFIT_LIMIT`) abertas por símbolo (FILTROS). O número 5 na documentação é exemplo; o valor real
  vem do `exchangeInfo`.
- `MAX_NUM_ORDERS`, `MAX_NUM_ORDER_LISTS` e os equivalentes `EXCHANGE_*` também limitam (FILTROS).
- `PERCENT_PRICE_BY_SIDE`: o `price` de venda deve ficar entre média x `askMultiplierDown` e média x
  `askMultiplierUp` (FILTROS). Limita quão abaixo o preço limite de um stop pode ficar. **NÃO VERIFICADO**:
  se o filtro é avaliado na criação, no disparo ou em ambos para ordens stop.
- `LOT_SIZE`, `MIN_NOTIONAL`/`NOTIONAL` (com `applyMinToMarket`), `PRICE_FILTER`, `MARKET_LOT_SIZE`,
  `TRAILING_DELTA` (FILTROS). O resto de uma execução parcial pode ficar abaixo do mínimo e não ser vendável.
- Cancelar não devolve a contagem de ordens não executadas (CONTAGEM). Substituir stops com frequência
  pode esbarrar em `-1015`.

### Spot Testnet

- "periodically reset to a blank state", cerca de uma vez por mês, **sem aviso**; ordens pendentes e
  executadas são apagadas; as chaves são preservadas (TESTNET).
- Filtros e limites são "generally the same" que os da Spot (TESTNET); o valor vigente deve vir do
  `exchangeInfo` da própria Testnet.
- A documentação REST da Testnet lista ordem nova, OCO e cancelReplace (TESTNET-REST). **NÃO VERIFICADO**:
  quais `orderTypes`, `ocoAllowed`, `allowTrailingStop` e `cancelReplaceAllowed` cada par tem hoje na
  Testnet (exigiria chamar o `exchangeInfo`).

## 2. Comparação das três opções

| | `STOP_LOSS` | `STOP_LOSS_LIMIT` | OCO (alvo + stop) |
|---|---|---|---|
| Ao disparar | venda a mercado | venda limitada | a perna ativada cancela a outra |
| Preço garantido | não (slippage) | não pior que o limite | depende da perna de stop escolhida |
| Execução garantida | não (livro raso ou faixa de preço: expira) | **não** (salto abaixo do limite: fica parada) | igual à perna de stop |
| Alvo na corretora | não | não | sim |
| Complexidade | baixa | média (escolher limite, vigiar ordem parada) | alta (2 pernas, estado da lista, cancelamento conjunto) |
| No protótipo | sim (`limite=None`) | sim | **não implementado** |

Sugestão para o primeiro ensaio: `STOP_LOSS`, se o par permitir. Prioriza sair da posição e não deixa uma
ordem parada que o vendedor local precise detectar. O custo é o slippage, sem piso de preço. `STOP_LOSS_LIMIT`
troca esse risco pelo de não sair. OCO só depois, porque o alvo hoje é calculado localmente e a máquina de
estados precisaria acompanhar duas pernas. Trailing não foi implementado.

Situação atual (só vendedor local): sem a VPS não há saída alguma. Com stop nativo, a venda pode acontecer
com a VPS desligada.

## 3. Como o protótipo evita venda dupla

Regra: **no máximo uma ordem de venda nossa viva**. Outra só sai depois que a anterior apareceu em estado
final, ou foi recusada com certeza.

| Estado | Significado | Sai dele por |
|---|---|---|
| `livre` | nenhuma ordem viva; **sem proteção nativa** | `proteger` ou `vender_local` |
| `enviando_stop` | intenção gravada, sem confirmação | a consulta achar a ordem |
| `protegida` | stop aberto | execução, cancelamento, substituição |
| `cancelando` | cancelamento pedido, não confirmado | estado final visto |
| `vendendo` | venda local sem estado final | a consulta mostrar estado final |
| `encerrada` | tudo vendido | nada |
| `bloqueada` | ID já existente ou executado maior que a posição | ação humana (não implementada) |

- A intenção é gravada **antes** do envio; queda nesse intervalo deixa pendente e não reenvia.
- `vender_local` cancela, exige estado final e vende só `quantidade - executado`.
- Repetir um cancelamento é permitido (não vende nada). Ordem de venda nunca é repetida.
- O diário usa comparação de versão: de dois processos, só um grava a intenção e envia.
- Antes de enviar, consulta o ID que vai usar, para detectar diário restaurado de cópia antiga.
- `reconciliar` (ciclo e reinício) só consulta.

## 4. Riscos que continuam

1. **Bloqueio em vez de duplicação.** Envio que nunca chegou fica pendente para sempre: a posição fica sem
   stop nativo e sem venda local. É a escolha deliberada, e é o risco mais sério. Falta definir a liberação
   humana (como o `liberar_reenvio` existente) e o alerta ao dono.
2. Cancelamento não confirmado durante uma queda: o stop antigo pode ter sido cancelado sem que se saiba.
3. Substituição tem uma janela sem proteção; se o novo stop for recusado, fica `livre` e alguém precisa agir.
4. `livre` após recusa ou expiração não vende nem recria sozinho: o integrador precisa decidir, a cada ciclo.
5. Diário antigo + consulta atrasada ou ordem arquivada: a verificação prévia do ID pode não enxergar.
6. Venda manual, outra instalação com a mesma chave ou outro sistema: o protótipo não vê.
7. `STOP_LOSS_LIMIT` não executa em salto de preço; `STOP_LOSS` executa a qualquer preço e pode expirar
   parcialmente. Nenhum dos dois ajuda se a corretora suspender o par ou estiver fora do ar.
8. Testnet zerada apaga o stop; o protótipo fica `protegida`/`cancelando` com alerta e não recria.
9. Resíduo abaixo do mínimo negociável e comissão paga no ativo base (a quantidade deve ser a líquida)
   não são tratados pelo protótipo.

## 5. O que foi testado, e somente com corretora falsa

27 testes em `tests/test_protecao_nativa.py` (`27 passed`), sem rede:

VPS caída com venda feita pela corretora e reinício; cancelar antes de vender; cancelamento perdido (pedido e
resposta); stop que executa antes do cancelamento; resposta perdida no stop e na venda local; pedido que chega
atrasado; consultas atrasadas ou vazias; queda entre gravar e enviar; execução parcial; substituição (normal,
cancelamento perdido, novo recusado); stop limitado sem liquidez; slippage; stop a mercado com livro raso;
diário restaurado; dois processos; Testnet zerada; inconsistência de quantidade; nenhum módulo de fora importa
o pacote; o pacote não importa rede.

A corretora falsa é uma simplificação escrita por quem escreveu o protótipo. Ela **não prova** o
comportamento da Binance. Não houve revisão independente. A suíte completa não foi executada nesta tarefa.

## 6. O que falta para ensaiar na Testnet (nada disto foi feito)

1. Autorização do dono.
2. Ler o `exchangeInfo` da Testnet e confirmar tipos permitidos, filtros e limites por par.
3. Adaptador: criar `STOP_LOSS`/`STOP_LOSS_LIMIT` no cliente Testnet; mapear `-2013` para `None`; separar
   recusa certa de desconhecido. Atenção: `REJEICOES` em `exchange/testnet.py` inclui `-2010` (que também
   cobre "Duplicate order sent"), `-2011` e `-2013`; para este uso, ID duplicado não pode virar recusa.
4. Diário persistente no mesmo banco e com a mesma trava (`BEGIN IMMEDIATE`) das contas; IDs com a marca da
   conta e no formato aceito (o padrão de caracteres e o tamanho do ID **não foram verificados** aqui).
5. Integrar ao vendedor local de forma que ele **não tenha outro caminho** de venda (stop, alvo, liquidação,
   fechamento manual, parada global). Sem isso a garantia não existe.
6. Decidir a política de parada global: o stop nativo executa mesmo com o sistema parado.
7. Liberação humana de pendências, alertas e texto do painel.
8. Ensaio: criar, consultar, cancelar, substituir; conferir `locked`; desligar o trabalhador com stop aberto
   e reconciliar; medir o atraso das consultas. Execução parcial e falta de liquidez são difíceis de forçar
   na Testnet.
9. Revisão independente do código final.
