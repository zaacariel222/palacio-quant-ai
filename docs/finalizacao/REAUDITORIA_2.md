> **Depois desta revisão (não revisado):** G1 e o caso do relógio (G2a) corrigidos reconhecendo a venda pelo identificador da ordem; M1 e o teste instável corrigidos. **Continuam abertos:** G2b (as duas consultas atrasadas ainda permitem venda dupla, só na Testnet), M2, M3 e os menores de alerta.

# Reauditoria 2: correções R1–R6 (19/12/2026, somente simulação)

Diff não commitado de `finseg` e `fe-integ`. Sondas com a corretora falsa; nenhum código alterado.
`X` = `src/palacio/exchange/contas_testnet.py`.

**Veredito: não publicar o reenvio ainda.** G1 e G2 precisam de correção. R5 e R6 parecem corretos (só leitura do diff).

## Grave

### G1. Uma venda manual deixa a posição sem stop-loss nem liquidação para sempre
- **Onde:** `X:418-436` (`_venda_sem_registro`).
- **Cenário:** o envio falha antes de chegar (`nao_enviada`) e há uma venda manual do mesmo ativo na conta.
- **Reproduzido:** 0 vendas; `retomar()` seguido de "parar e liquidar" também não vende. O negócio estranho continua lá, a
  conta para de novo e não há como reconhecer a venda. Cada volta ainda consulta a corretora e grava `testnet_ordem`
  `nao_enviada`.
- **Correção:** `retomar` (ou uma confirmação explícita do dono) grava os `trade_id` já conferidos e eles são ignorados.
  Melhor ainda: consultar a ordem do negócio por `orderId` e ignorar a que não tiver `clientOrderId` com `PREFIXO`.

### G2. Venda dupla continua possível (R2 só em parte)
- **Relógio (`X:429`):** `desde` usa o relógio local (`criada_em` menos 5 s) e `time` é da corretora. O cliente compensa a
  diferença para assinar (`sincronizar_relogio`), então um PC adiantado mais de 5 s envia normalmente e o filtro descarta
  a própria venda. **Reproduzido** com 8 s: 2 vendas.
  Correção: converter `criada_em` para o horário da corretora (deslocamento do cliente) ou usar margem de vários minutos.
- **Consulta e `myTrades` atrasados juntos:** **reproduzido**, 2 vendas. O saldo não é conferido.
  Correção: guardar o saldo do ativo antes do envio; se caiu cerca da quantidade, não reenviar, parar e alertar.

## Médio

### M1. `myTrades` atrasado com a ordem já visível trava a posição em silêncio
- **Onde:** `X:536-543` (`_resolver`) e `_registrar`. O defeito é anterior; o retorno `aguardando` (`X:291-293`) agora o
  esconde.
- **Reproduzido:** ordem `executada`, posição continua na carteira, nenhum reenvio, nenhum alerta, reconciliação `ok`
  (havia saldo de sobra).
- Com execução parcial, o mesmo registro incompleto mais o reenvio imediato venderia de novo a parte já executada (leitura
  do código, não reproduzido).
- **Correção:** só aplicar a ordem quando a soma dos negócios for igual a `executedQty`; até lá, fica pendente.

### M2. Recusa antes do envio nunca gera alerta
- **Onde:** `X:308-366`. Corretora indisponível nas regras, mínimo não atingido ou risco: não há linha em `tn_ordens`,
  `n` não avança, `protecao_falhando` fica vazio e cada volta grava um `testnet_decisao`. Leitura do código.
- **Correção:** `_alertar` também nas recusas de saída de proteção e registrar só quando o motivo mudar.

### M3. Venda do conselho não passa pela conferência
- **Onde:** `X:289`. Depois de um stop `nao_enviada` (que pode ter executado), um `CLOSE` de origem `conselho` usa outra
  chave e vende sem chamar `_venda_sem_registro`. Leitura do código.
- **Correção:** conferir antes de qualquer venda de ativo com saída `nao_enviada` na entrada atual.

## Menor

1. **Teste instável:** `test_parar_e_liquidar_nao_herda_a_espera_do_stop_loss` falhou na suíte do arquivo
   (24 passaram, 1 falhou, 2 pulados) e 1 vez em 3 isolado. Causa provável: `ultima < liquidar_desde` (`X:407`) com os dois
   carimbos iguais pela resolução do relógio do Windows. Usar `<=`.
2. O alerta só some quando a posição sai (`X:592-594`); fica na tela mesmo que o preço volte acima do stop. Posição nova no
   mesmo ativo antes da volta seguinte herda o alerta antigo.
3. Se o símbolo já está em `protecao_falhando`, o motivo novo ("venda sem registro") substitui o texto sem ir ao histórico
   (`X:438-444`).

## Verificado sem defeito

- `order_id` nulo: excluído de `conhecidas` pela consulta. `orderId=None`: o cliente remove o parâmetro.
- `aguardando` sem a chave `acao`: `replicar` usa origem `conselho` e não recebe esse retorno; o monitor ignora a lista.
- Frontend: sem defeito visto no diff. Testes e `tsc` do frontend não foram rodados nesta revisão.
- Restart e vários símbolos não tiveram sonda própria nesta rodada.
