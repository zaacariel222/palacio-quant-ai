# Fase 10 — Binance Spot Testnet por conta (14/12/2026)

Somente **capital de teste** (`https://testnet.binance.vision`). Dinheiro real continua sem caminho no código:
host travado, rotas em lista fechada, sem saque. Branch `claude/fase-10-binance-testnet` (sem merge na `main`).

## O que já existia
- Carteira **simulada** por conta (`contas.py`, Fase 06.4): um SQLite por conta (hash do id), o conselho decide e o
  motor de risco de cada carteira decide de novo; stop-loss/take profit em todas.
- Corretora simulada com trava de duplicidade, parada persistida e reconciliação (`simulation/broker.py`).
- Motor de risco determinístico e limites oficiais (`config/risk_limits.yaml`, **não alterados**).
- Login Supabase com papéis e 2FA (`need(role, mfa=True)` exige `aal2`); parada de emergência sem 2FA.
- Nenhum cliente de corretora com chave: só dados públicos (`data-api.binance.vision`).

## O que foi implementado
| Requisito | Como |
|---|---|
| Conexão individual por usuário | `exchange/contas_testnet.py`: um SQLite por conta em `<contas>/testnet/`; rotas resolvem a conta só pelo token |
| Credenciais cifradas | `exchange/cofre.py`: AES-256-GCM; chave mestra `PALACIO_CREDENCIAIS_CHAVE` fora do git; dado associado = conta |
| Proibição de saque | `exchange/testnet.py`: host constante e rotas em lista fechada (sem `/sapi`, saque, transferência); na Testnet `/sapi` responde 404 |
| Saldo e posições | `GET /saldo` (saldo de teste lido da Testnet) e `GET /posicoes` (carteira gerida, com stop/alvo) |
| Execução automática pelos agentes | trabalhador replica a decisão do conselho (`service._replicar`) nas contas com `automatico` ligado |
| Histórico completo | trilha encadeada por conta: toda decisão recebida (enviada/recusada/ignorada + motivos), ordens, execuções, paradas, limites |
| Reconciliação | a cada 60 s no trabalhador: ordens pendentes, ordens desconhecidas na corretora, saldo ≥ posição, carteira × execuções; divergência para a conta |
| Limites individuais | `PUT /limites`: só iguais ou mais restritos que os oficiais; capital alocado e valor máximo por ordem |
| Limite diário de perda | vigilância a cada 5 s; atingido, a conta para (compras bloqueadas; saídas de proteção continuam) |
| Parada de emergência | `POST /parada-emergencia` por conta, sem 2FA; cancela as ordens abertas do Palácio; liquidação com 2FA |
| Ordens duplicadas | `newClientOrderId` determinístico por (conta, decisão) + registro "enviando" antes do envio; resultado incerto é consultado e bloqueia a conta até reconciliar (a Binance só recusa id repetido entre ordens **abertas**) |
| Monitoramento na VPS | serviço `testnet` nos sinais de vida, métricas `palacio_testnet_*`, alerta em `infra/alertas.sh` |
| Isolamento entre usuários | arquivo, cifra (AAD) e motor de risco por conta; token de serviço recusado; teste com duas contas |
| 2FA | conectar, desconectar, limites, ativar automático, liquidar e retomar exigem `aal2` |

Contrato para o Lovable: [`CONTRATO_BINANCE_TESTNET.md`](CONTRATO_BINANCE_TESTNET.md).

## Testes
- `tests/test_fase10_testnet.py` (34 testes) contra corretora falsa que confere a assinatura HMAC e, como a real,
  aceita `clientOrderId` repetido depois que a ordem executa. Cobre recusa de host real e de rota de saque,
  cofre, 2FA, duas contas isoladas de ponta a ponta, duplicidade, tempo esgotado antes/depois do processamento,
  rejeição, limites mais frouxos recusados, limite diário, stop-loss, parada, liquidação, reconciliação
  (Testnet reiniciada, ordem desconhecida, carteira adulterada, rede fora), trabalhador, métricas e CLI.
- Suíte completa: 212 passaram, 8 pulados (PostgreSQL/Redis só no CI) — na máquina local e em contêiner
  descartável na VPS (imagem `palacio-quant-ai:binance`, commit `6f06a4f`).
- Da VPS, contra a Testnet real (sem chave): relógio (diferença −133 ms), preço e regras do BTCUSDT
  (passo 0,00001; mínimo 5 USDT); `api.binance.com`, `api.binance.us` e `/sapi/.../withdraw` recusados antes de sair.

## Evidência com a Testnet real — depende do proprietário
O Claude não digita nem recebe chaves. Ambiente descartável preparado na VPS (não é a produção):
imagem `palacio-quant-ai:binance`, SQLite em `/opt/palacio-binance-dados`, chave mestra em
`/root/palacio-binance-chave/mestra` (600), script `/root/palacio-testnet.sh`.

1. Em `testnet.binance.vision`, entrar com GitHub → **Generate HMAC-SHA-256 Key** (rótulo livre).
2. Na VPS: `/root/palacio-testnet.sh testnet-conectar --conta proprietario-evidencia`
   (a chave e o segredo são pedidos pelo teclado e não aparecem na tela).
3. Avisar o Claude, que então roda: ordem de teste **controlada e rotulada** (compra de ~20 USDT e fechamento)
   pelo caminho motor de risco → executor → Testnet → reconciliação, e um ciclo real do conselho com execução
   automática ligada. Com os 4 agentes de IA desconectados, o conselho tende a decidir WAIT: nesse caso nenhuma
   ordem é enviada e isso será registrado assim, sem forçar operação.

## O que falta / pendências
- Evidência real na Testnet (passos acima).
- Habilitar na produção: gerar a chave mestra, colocá-la no `.env` da VPS e reimplantar API e trabalhador
  (decisão e implantação do proprietário). Sem a chave, as rotas respondem 503 `testnet_indisponivel`.
- Tela no Lovable a partir do contrato.
- O backup das carteiras por conta (`backup_contas.py`) ainda não inclui a subpasta `testnet/`.
- Chaves Ed25519/RSA da Testnet não são aceitas (só HMAC).
- Taxa cobrada em outro ativo (ex.: BNB) fica no histórico de execuções, não na carteira gerida.
- A Testnet é reiniciada periodicamente pela Binance: a reconciliação detecta saldo menor que a posição e para a conta.
