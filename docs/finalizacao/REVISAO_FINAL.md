# Revisão final independente: reenvio, reconciliação, stop-loss, paradas e liberação com 2FA

Alvo: commit `18aee7f` (backend) e `d96d872` (frontend). Somente simulação, corretora falsa, sem rede e sem VPS.
Nenhum código foi alterado. `X` = `src/palacio/exchange/contas_testnet.py`.

"Reproduzido" significa sonda própria, fora do worktree. A suíte de testes não foi executada nesta revisão.
Durante a revisão apareceram no worktree mudanças não commitadas em `src/palacio/central.py` e
`tests/test_final_parada.py`, feitas por terceiros: não foram revisadas.

## Veredito

Na operação contínua, não encontrei reenvio automático de ordem com resultado desconhecido. A regra do dono falha
depois de restaurar um backup (G1). **Não recomendo fechar sem tratar G1**, ao menos por procedimento escrito.

## Grave

### G1. Backup anterior a uma venda, restaurado, faz a venda ser enviada de novo sem aviso
- **Onde:** `X:726-789` (`reconciliar`) só procura ordens nossas sem registro entre as abertas; o saldo só acusa se for
  menor que a posição.
- **Cenário:** backup com a posição aberta; o stop-loss vende; o backup é restaurado; o preço continua além do stop.
- **Reproduzido:** `reconciliar` responde `ok`, saem **2 vendas** com o mesmo identificador. A corretora não recusa
  identificador repetido de ordem já executada. A conta da Testnet tem saldo de sobra, então o saldo não acusa.
- **Correção:** na reconciliação (e obrigatoriamente antes de o trabalhador voltar de uma restauração), ler `myTrades`,
  consultar os `orderId` desconhecidos e, achando um identificador `pq...` sem registro local, bloquear as **vendas** do
  ativo. Parar a conta não basta: a parada não bloqueia saídas. Até lá, escrever no procedimento de restauração:
  subir sem o trabalhador e conferir as ordens na corretora.

## Médio

### M1. Trocar a chave ou desconectar com ordem desconhecida anula a conferência
- **Onde:** `X:198-218` (`conectar` não olha posições nem pendências), `X:220-227` (`desconectar` olha só posições).
- **Reproduzido:** venda executada e não mostrada; chave de **outra** conta aceita; `liberar_reenvio` passa (a conta
  nova responde -2013) e sai a segunda venda. Também dá para desconectar com compra de resultado desconhecido.
- **Correção:** recusar `conectar` e `desconectar` enquanto houver `_pendentes()` ou `a_conciliar()`; para troca de
  chave legítima, exigir que a chave nova mostre uma ordem antiga conhecida.

### M2. Alerta velho fica na tela e o episódio seguinte não é registrado
- **Onde:** `X:281-282` e `X:694-701`.
- **Reproduzido:** o stop é recusado ("corretora indisponível"), o preço se recupera e o alerta continua. No segundo
  episódio, com o mesmo texto, **nenhum registro novo** entra no histórico nem no log.
- **Correção:** apagar o alerta (exceto os de ordem desconhecida ou pendente) quando a posição deixa de acionar stop,
  alvo ou liquidação, e quando a saída é enviada.

### M3. Uma ordem pendente de um ativo suspende o stop-loss de todos
- **Onde:** `X:309-311`.
- **Reproduzido:** compra de ETH sem resposta, com `myTrades` falhando: fica `incerta` sem prazo; o BTC cruza o stop e
  **nenhuma venda sai**. Há alerta, mas a conta não é parada por isso antes da reconciliação.
- **Correção:** saída de proteção só é bloqueada por pendência do **mesmo** ativo (vender outro ativo não duplica nada);
  compras continuam bloqueadas por qualquer pendência.

### M4. Linhas `nao_enviada` da versão anterior passam a bloquear tudo na implantação
- **Onde:** `X:423-428`. A versão anterior reenviava essas linhas e as deixava no banco.
- **Reproduzido** com uma linha de 30 dias atrás: a conta é parada e o stop-loss da posição **atual** não é enviado.
- **Correção:** antes de implantar, consultar `SELECT ... WHERE status='nao_enviada'` nas contas; marcar as já
  superadas com outro estado (migração) ou conciliá-las uma a uma.

### M5. Proteção falhando não gera aviso ativo
- **Onde:** `X:530-536` (só histórico da conta e `log.error`); o sinal `testnet` em `service.py:399-408` só vira erro
  com divergência ou conta ilegível.
- **Leitura do código:** stop recusado repetidamente ou sem cotação não chega ao Telegram, ao escritório nem ao sinal de
  saúde. O dono só vê se abrir a tela.
- **Correção:** incluir `protecao_falhando` e `a_conciliar` no sinal de saúde e no aviso do Telegram.

## Menor

1. **Liberar sobrescreve ordem já registrada** (reproduzido). Se o trabalhador acha a ordem entre o `-2013` e a escrita
   (`X:487-500`), a linha `executada` e aplicada vira `liberada` e a resposta diz que liberou. Não vi venda dupla (a
   posição já saiu), mas o histórico fica falso. Usar `UPDATE ... WHERE status='nao_enviada'` e devolver só o que mudou;
   o mesmo em `_resolver` (`X:651-655`).
2. **Venda escondida por mais de 20 ordens estranhas** (reproduzido). `X:463` olha só 20. Com a consulta por
   identificador atrasada e confirmação humana errada: liberação aceita, 2 vendas. Examinar todas as posteriores a
   `criada_em`.
3. **`FILLED` sem `fills` na resposta do envio** (reproduzido com resposta alterada; a Binance real com `FULL` envia os
   `fills`). Ordem vira `executada`, a carteira mantém a posição, o stop nunca mais sai, sem alerta, `reconciliar` diz
   `ok`. `X:390-392` não usa `_completos`; usar e, se incompleto, deixar pendente.
4. **`cobrado_em` único** (`X:515-526`, leitura): com mais de uma pendente, só a mais nova é consultada.
5. **Trava só de processo** (leitura): o par "conferir pendências e inserir" (`X:298-375`) não é atômico entre CLI e
   trabalhador; na compra, `_salvar(p)` (`X:377`) grava a carteira lida antes das chamadas de rede e pode apagar mudança
   feita pela API (ex.: capital); `reconciliar` (`X:767`) compara duas leituras sem transação e pode parar a conta à toa.
6. **Parada global** (leitura): não para nem liquida contas da Testnet (a resposta avisa `testnet_liquidada: False`);
   bloqueia as compras do conselho, mas não as da CLI `testnet-ordem-teste` e `testnet-validar`.
7. **Liberação** (leitura): a confirmação "não foi executada" existe só no `window.confirm` do frontend; a API não a
   exige. Não há comando de CLI para liberar: sem frontend ou login, a proteção fica presa. 2FA é desligável por
   `PALACIO_REQUIRE_MFA=0` (padrão ligado).

## Verificado sem defeito

- **Releitura de `aplicada` (última correção):** `BEGIN IMMEDIATE` (`db.py`) toma a trava de escrita do SQLite antes da
  leitura. Reproduzido com duas conexões e duas linhas de execução: aplicada uma vez, caixa igual ao refeito.
- **Liberar:** exige 2FA, age só na conta do próprio usuário, recusa token de serviço; recusa se a corretora não
  responde, se mostra a ordem ou se ela tem menos de 60 s (leitura; há testes para as duas primeiras, não executados).
- **Persistência do identificador:** gravado em transação antes do envio; determinístico (vale enquanto o banco não
  volta no tempo, ver G1).
- **Redirecionamento e "não saiu":** classificação correta por leitura.
- **`myTrades` falhando em `_resolver`:** não sobe mais; a ordem fica pendente (efeito colateral em M3).

## Correções feitas depois da revisão (executor, não reauditadas)

| Achado | Situação |
|---|---|
| G1 cópia restaurada | Antes de qualquer venda e na reconciliação, a ordem do Palácio posterior ao último negócio registrado é importada do histórico da corretora e a conta é parada. Sem histórico, não vende. Limite: não cobre banco sem nenhum negócio daquele ativo (não há posição para vender em dobro). |
| M1 troca de chave/desconexão | Recusadas com posição ou ordem em aberto, salvo se a chave mostrar as ordens anteriores. |
| M2 alerta velho | Some quando não há mais o que proteger ou quando a saída é enviada. |
| M3 pendência de outro ativo | Não suspende mais a venda; compras continuam bloqueadas. |
| M4 linhas antigas | Conferido em produção em 20/12, só leitura: 4 ordens, todas executadas; nenhuma desconhecida. Reconferir antes de implantar. |
| M5 aviso ativo | Sinal de saúde do serviço fica em erro e o Telegram avisa a conta vinculada. |
| Menores 1 a 4 | Corrigidos. |
| Menores 5 a 7 | Abertos (trava só de processo; parada global não atinge a Testnet; confirmação da liberação só na tela). |
