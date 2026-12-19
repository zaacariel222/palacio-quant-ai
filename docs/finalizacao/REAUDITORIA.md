# Reauditoria independente das correções G1, M1, M2 e M3 (19/12/2026, somente simulação)

Reauditor que não implementou nada. Escopo: backend `claude/finalizacao-seguranca` `717c8fa` e frontend
`claude/integracao-parada` `fb8e456`. Sem VPS, sem rede externa, sem parada real, sem IA paga, nenhum código corrigido
ou commitado.

## Vereditos

| Item | Veredito |
|---|---|
| G1 (carteira parada x sistema parado) | **Aprovado.** Verificado por HTTP real, com o backend da branch e com o `82f58e3` |
| M1 (venda dupla na Testnet) | **Reprovado.** Corrigido só se a consulta se normalizar antes do reenvio |
| M2 (repetição sem fim) | **Reprovado.** As ordens espaçam, mas a espera criou um defeito grave (R1) e não há alerta visível |
| M3 (tela confirma sem dizer o que faltou) | **Aprovado com ressalvas** (avisos só em toast) |
| Backend | **Não publicar o reenvio** (`_nova_tentativa`) sem corrigir R1 |
| Frontend | **Aprovado com ressalvas.** Nenhum grave; corrigir R5 |

## Grave

### R1. A espera crescente segura a venda de "parar e liquidar" e o stop-loss por até 15 minutos

- **Onde:** `src/palacio/exchange/contas_testnet.py:396-401`.
- **Cenário:** o stop-loss de uma posição foi recusado 6 vezes (saldo, filtro, instabilidade). A corretora normaliza e o
  dono pede "parar e liquidar". A contagem é por posição (`saida:<ativo>:<entrada>`), comum a stop, alvo e liquidação:
  o pedido novo herda a espera.
- **Medido:** a resposta foi `parada: true, liquidar: true, erros: []` e a venda saiu **840 s depois**. Nada na resposta
  avisa que há espera.
- **Também:** regressão sobre `c470275`, em que a espera era de no máximo 60 s.
- **Limite:** só Testnet (capital de teste).
- **Correção:** um pedido de parada com liquidação zera a espera (contar só tentativas posteriores ao pedido); teto de
  stop-loss curto (60 a 120 s); devolver `proxima_tentativa_em` no resumo da conta.

## Médio

### R2. M1 continua reproduzível: venda dupla com consulta atrasada

- **Onde:** `contas_testnet.py:402-409`.
- **Cenário:** venda aceita, resposta perdida, `-2013` ainda 75 s depois. A reconciliação marca `nao_enviada` e, na mesma
  janela, a reconsulta recebe o mesmo `-2013` e reenvia.
- **Observado:** 2 vendas; saldo BTC 1,00000 -> 0,99801 (a segunda vendeu saldo que não é da carteira gerida).
- O teste novo (`test_venda_aceita_que_a_consulta_nao_achou_nao_e_vendida_de_novo`) restaura a consulta **antes** do
  reenvio, por isso passa. A reconsulta acontece segundos depois da anterior e quase nada acrescenta.
- **Correção:** antes de reenviar, conferir `myTrades` do ativo desde a ordem anterior e se o saldo caiu; na dúvida,
  parar a conta e alertar. A reconciliação deve reconsultar as `nao_enviada` recentes.

### R3. Execução parcial e queda de rede também entram na espera crescente

- **Onde:** `contas_testnet.py:390-401` (`parcial` e `nao_enviada` contam como falha).
- **Parcial (livro raso):** cada ordem vendeu metade, nos segundos 0, 60, 180, 420 e 900. Havia progresso e, mesmo
  assim, o resto ficou exposto até 900 s.
- **Envio fora por 40 min:** tentativas em 0, 65, 185, 425, 905, 1805 e 2700 s. A corretora voltou em 2400 s e a venda só
  saiu em 2700 s; o pior caso são 900 s sem proteção depois da volta.
- **Correção:** espera crescente só para recusa definitiva (`rejeitada`); `parcial` reenvia já; rede usa intervalo fixo
  de 60 s.

### R4. O alerta de proteção que falha não chega a ninguém, e o histórico continua enchendo

- **Onde:** `contas_testnet.py:410-412`; `api/testnet_rotas.py:148-150`; `:291-292` (recusa "ordem duplicada").
- `testnet_protecao_repetida` não está nos tipos aceitos por `/historico`, não aparece em `resumo()`, não gera evento de
  escritório nem `beat` de erro. Só há auditoria interna e log.
- Durante a espera, cada volta do monitor grava um `testnet_decisao`: 120 registros em 120 voltas (10 min). A tela da
  Testnet mostra os 50 últimos, que ficam só com essas recusas.
- O alerta dispara uma única vez (`n == 5`); se o envio for recusado antes de gravar a ordem, `n` não avança e o alerta
  repete a cada volta (leitura do código, não reproduzido).
- **Correção:** expor "proteção falhando" no resumo e no `beat`; durante a espera, não registrar decisão.

### R5. Resposta 200 inválida em `/api/risk` mostra "ativo" confirmado com o sistema parado

- **Onde:** `fe-integ/src/services/simulation.ts:13-17` (`halted: d.halted === true`) e `src/services/api.ts:23-24`
  (corpo não JSON vira `null` com `ok: true`).
- **Cenário:** parada confirmada; a releitura periódica recebe HTTP 200 com HTML (proxy, página de manutenção, portal
  cativo). A tela passa de `parado` para `ativo`, com leitura "fresca", enquanto o servidor segue parado.
- **Reproduzido** por HTTP real. Anterior a estas correções, mas contraria a diretriz de nunca confirmar estado sem dado.
- **Correção:** `fetchRisk` devolve `null` se `typeof d.halted !== "boolean"`. Acrescentar o teste.

### R6. A parada individual da Testnet anuncia sucesso mesmo com falha parcial

- **Onde:** `fe-integ/src/components/pq/BackendCentral.tsx:299` (e `agir`, que só olha `r.ok`).
- **Cenário:** corretora fora do ar; o backend responde `parada: true` com `erros` preenchido (ordens abertas não
  canceladas). A tela mostra só "Parada de emergência acionada.". Também não há opção de liquidar nesta tela.
- Verificado por leitura do código dos dois lados, não por teste.
- **Correção:** mostrar `erros` e `canceladas`.

## Menor

1. M3: os avisos de `carteiras_com_falha` e `trabalhador_ativo` são toasts (`EmergencyStop.tsx:31-33`); somem e não voltam
   ao recarregar. `risk.trabalhador_ativo` e `carteiras_liquidando` não são lidos. Sem `liquidate`, trabalhador parado
   (stop-loss sem executar) não é avisado.
2. G1: o aviso "carteira da sua conta está parada" só existe dentro do painel de parada.
3. Menor 1 da revisão segue aberto: carteira ilegível gera `SYSTEM_HALTED` e a tela alerta "operações bloqueadas"
   (observado; `store.ts:373-376`).
4. Menor 2 segue aberto: releituras fora de ordem (`store.ts:357`), por leitura do código.
5. Os demais menores da revisão (3 a 7) não foram alvo das correções e não foram retestados.
6. Produção `82f58e3`: uma carteira de conta ilegível faz `protect()` levantar erro (500 no servidor de teste); o
   stop-loss do sistema roda antes, mas as demais contas ficam sem proteção. A branch corrige.

## Cenários integrados (store do frontend x API local, HTTP real)

| Cenário | Resultado |
|---|---|
| Carteira da conta parada | Passou: tela `ativo`, `portfolio.halted` verdadeiro |
| Visualizador; liquidar sem 2FA | Passou: 403, estado inalterado |
| Duas paradas com liquidação simultâneas + carteira ilegível | Passou: ambas confirmam, `carteiras_com_falha: 1`, liquidou |
| Processo morto com a parada gravada e sem resposta | Passou: "NÃO foi confirmada", tela `desconhecido` |
| Backend fora do ar | Passou: `desconhecido` |
| Reinício durante a liquidação | Passou: `halt` e `liquidate` persistem; liquida ao voltar |
| Stop e alvo após reinício | Passou: valores iguais, stop executa |
| Resposta 200 inválida | **Falhou** (R5) |
| Produção `82f58e3` | G1, permissões e parada passaram; resposta sem os campos novos é aceita; `protect` falha (menor 6) |

Na Testnet (corretora falsa, chamada direta do código): concorrência entre 6 vigias, 3 reconciliações e 2 paradas gerou
uma só venda.

## Limites

- Trabalhador não rodou como processo contínuo: `protect()` foi chamado pelo servidor de teste.
- O tempo da Testnet foi simulado envelhecendo `criada_em`.
- Bloqueio de novas compras: coberto pela suíte existente, sem cenário integrado próprio.
- Sem navegador real (jsdom); `vite build` não rodado; VPS e versões publicadas não verificadas.

## Testes

- Frontend: 130/130, `tsc` limpo.
- Backend: 1114 testes coletados, nenhuma falha, em duas partes (a primeira foi cortada pelo limite de tempo após 735; a
  segunda rodou do 732º ao fim: 373 passaram, 9 pulados). A coleta incluiu `tests/test_copia_externa.py`, ainda sem commit
  e fora deste escopo.
- Sondas reutilizáveis em `research/fase24/reauditoria_final/`: `sondas_testnet.py` (copiar para `tests/test_zz_reaud.py`
  e rodar com `-s`), `servidor_teste.py` e `integrado.test.ts`.
