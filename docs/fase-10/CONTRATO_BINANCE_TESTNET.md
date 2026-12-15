# Contrato de integração — Binance Spot TESTNET por conta (Fase 10)

Para o Lovable construir a tela **"Conexão com a corretora de teste"**. Somente **capital de teste** da
Binance Spot Testnet (`https://testnet.binance.vision`). **Dinheiro real bloqueado por código**: o backend só
fala com esse endereço, só usa rotas do Spot de teste e não tem nenhuma rota de saque ou transferência.

## Regras de interface (obrigatórias)

1. Mostrar sempre a faixa: **"Ambiente de TESTE — Binance Spot Testnet. Nenhum dinheiro real é usado."**
2. Nunca pedir chave da Binance real. O texto de ajuda manda criar a chave em `testnet.binance.vision`
   (login com GitHub) → "Generate HMAC-SHA-256 Key". Chaves Ed25519/RSA ainda não são aceitas.
3. Os campos de chave e segredo são do tipo senha, sem autocompletar (`autocomplete="off"`), e são limpos
   logo após o envio. O frontend nunca guarda, registra em log nem reenvia esses valores.
4. A API nunca devolve a chave nem o segredo: só `chave_mascarada` (ex.: `…7Q2c`).
5. Ações com **2FA** (o token precisa estar em `aal2`; se vier `mfa_required`, abrir o desafio do Supabase MFA
   e repetir a chamada): conectar, desconectar, alterar limites, **ativar** execução automática, parada **com
   liquidação**, retomar. Sem 2FA (porque deixam a conta mais segura): consultar, **parar**, **desativar** a
   execução automática, reconciliar.
6. O token de serviço não acessa estas rotas (`conta_pessoal_obrigatoria`). Cada pessoa só vê a própria conta;
   nenhuma rota aceita id de outra conta.

Base: `https://<api>/api/binance-testnet` · Cabeçalho: `Authorization: Bearer <access_token do Supabase>`.
Erros sempre no formato `{"detail": "<mensagem em pt-BR>", "code": "<código>"}`.

## Estados da conta (para a tela)

| Estado | Como saber | Texto pt-BR sugerido |
|---|---|---|
| `indisponivel` | `GET /status` → 503 `testnet_indisponivel` | "A conexão com a corretora de teste ainda não foi habilitada no servidor." |
| `desconectada` | `conectada=false` | "Conecte a sua chave da Binance Spot Testnet." |
| `conectada_manual` | `conectada=true, automatico=false, parada=false` | "Conectada. Os agentes ainda não enviam ordens de teste por você." |
| `automatica` | `automatico=true, parada=false` | "Execução automática ligada: as decisões do conselho aprovadas pelo seu motor de risco viram ordens de teste." |
| `parada` | `parada=true` | "Conta parada: {motivo_parada}. Nenhuma compra é enviada; saídas de proteção continuam." |
| `liquidando` | `liquidando=true` | "Encerrando as posições de teste geridas pelo Palácio…" |
| `pendente` | `pendentes>0` | "Há ordem aguardando confirmação da corretora; novas ordens esperam a reconciliação." |
| `divergente` | `reconciliacao.ok=false` | "A conferência com a corretora encontrou diferença: {reconciliacao.problemas}" |

## Rotas

### `GET /status`
Resposta 200:
```json
{
  "ambiente": "testnet", "dinheiro_real": false, "saque": "bloqueado",
  "conectada": true, "chave_mascarada": "…7Q2c", "conectada_em": "2026-12-14T20:00:00+00:00",
  "saque_reportado_pela_corretora": false,
  "automatico": false, "parada": false, "motivo_parada": null, "liquidando": false,
  "reconciliacao": {"ok": true, "at": "...", "problemas": [], "resolvidas": [], "pendentes": 0},
  "pendentes": 0,
  "limites": {"allowed_symbols": ["BTCUSDT","ETHUSDT"], "max_position_pct": "10", "max_daily_loss_pct": "3",
              "...": "demais limites efetivos", "capital_usdt": "1000", "max_ordem_usdt": "100"},
  "limites_oficiais": {"max_position_pct": "10", "...": "..."}
}
```
`saque_reportado_pela_corretora` é o que a Testnet informa sobre a conta; o Palácio não tem rota de saque de
qualquer forma (a Testnet nem possui o prefixo `/sapi`).

### `PUT /credenciais` (2FA) — conectar
Corpo: `{"api_key": "<16–128 letras/números>", "api_secret": "<16–128 letras/números>"}`.
O backend valida a chave consultando a conta **na Testnet** e grava cifrada (AES-256-GCM, chave mestra fora do
banco, cifra presa à conta). Resposta 200 = `GET /status`. Limite: 5 tentativas por minuto.

### `DELETE /credenciais` (2FA) — desconectar
Recusa com `409 posicoes_abertas` se houver posição gerida aberta. Desliga a execução automática.

### `GET /saldo`
Saldo **de teste** lido da Testnet agora: `{"saldos": [{"ativo":"USDT","livre":"...","bloqueado":"..."}, ...],
"outros_ativos": 412, "pode_negociar": true, "saque_reportado_pela_corretora": false, "observacao": "..."}`.
Mostra USDT, BNB e os ativos permitidos; a Testnet dá saldo em centenas de ativos (contados em `outros_ativos`).

### `GET /posicoes`
Carteira **gerida pelo Palácio** dentro do saldo de teste (o capital alocado, padrão 1000 USDT):
`{"capital_alocado","caixa","patrimonio","resultado_do_dia_pct","perdas_consecutivas","parada",
"posicoes":[{"symbol","quantidade","custo_medio","preco_atual","resultado_aberto","stop_loss","take_profit"}]}`.

### `GET /ordens?limit=100` · `GET /execucoes?limit=200`
Ordens: `client_id, decision_id, origem (conselho|stop_loss|take_profit|liquidacao|teste_controlado), symbol, side,
quantity, status, exchange_status, order_id, executed_qty, quote_qty, motivo, criada_em, atualizada_em`.
Status local: `enviando` · `incerta` · `aberta` · `executada` · `parcial` · `cancelada` · `rejeitada` ·
`expirada` · `nao_enviada`. Execuções: `trade_id, client_id, symbol, side, price, qty, quote_qty, commission,
commission_asset, at`.

### `GET /historico?tipo=testnet_decisao&limit=100`
Histórico encadeado (com `trilha_integra`). Tipos: `testnet_decisao` (toda decisão recebida e o resultado:
`enviada|recusada|ignorada|incerta|rejeitada_pela_corretora`, com `motivos`), `testnet_ordem`,
`testnet_reconciliacao`, `testnet_parada`, `testnet_parada_emergencia`, `testnet_retomada`, `testnet_limites`,
`testnet_conectada`, `testnet_desconectada`, `testnet_automatico`. Itens com `teste_controlado: true` devem ser
exibidos com o selo **"Ordem de teste controlada — não é decisão dos agentes"**.

### `PUT /limites` (2FA)
Corpo parcial; o que faltar vale o oficial. Campos: `capital_usdt`, `max_ordem_usdt`, `allowed_symbols`,
`max_position_pct`, `max_total_exposure_pct`, `max_open_positions`, `max_daily_loss_pct`, `max_drawdown_pct`,
`max_consecutive_losses`, `max_volatility_pct`, `max_price_deviation_pct`, `stop_loss_pct`, `cooldown_minutes`,
`min_seconds_between_buys`. **Só valores iguais ou mais restritivos que os oficiais** (os `max_*` e `stop_loss_pct`
menores ou iguais; `cooldown_minutes` e `min_seconds_between_buys` maiores ou iguais; ativos dentro da lista
oficial). Senão `422 limite_mais_frouxo` com a lista do que afrouxaria. `capital_usdt` só muda sem posições.

### `PUT /automatico` — `{"ativo": true|false}`
Ativar exige 2FA e conta conectada (`409 conta_nao_conectada`). Desativar não exige 2FA.

### `POST /parada-emergencia` — `{"liquidar": false}`
**Botão vermelho, sempre visível.** Para a conta na hora (bloqueia compras) e cancela as ordens abertas do
Palácio na Testnet. Com `liquidar: true` (2FA) o trabalhador vende as posições geridas em segundos.
Resposta: `{"parada": true, "canceladas": [...], "liquidar": false, "erros": [], "status": {...}}`.

### `POST /retomar` (2FA)
Reconcilia antes; se houver divergência ou ordem pendente: `409 retomada_bloqueada` com o motivo.

### `POST /reconciliar`
Confere agora local × corretora: `{"ok", "at", "problemas", "resolvidas", "pendentes"}`.

## Códigos de erro

| HTTP | `code` | Texto ao usuário |
|---|---|---|
| 401 | `missing_token`/`token_expired`/… | "Faça login novamente." |
| 403 | `mfa_required` | "Confirme o segundo fator (2FA) para continuar." |
| 403 | `conta_pessoal_obrigatoria` | "A Testnet é individual: entre com a sua conta." |
| 403 | `dinheiro_real_bloqueado` | "Só a Binance Spot Testnet é permitida." |
| 400 | `credencial_invalida` | "A Testnet recusou a chave. Gere uma chave HMAC em testnet.binance.vision." |
| 422 | `credencial_formato` | "Formato de chave inválido." |
| 422 | `limite_mais_frouxo` | "Limites individuais só podem ser iguais ou mais restritos que os oficiais." |
| 409 | `conta_nao_conectada` | "Conecte a sua chave da Testnet primeiro." |
| 409 | `posicoes_abertas` | "Encerre as posições de teste antes de desconectar." |
| 409 | `retomada_bloqueada` | "Não é possível retomar: {detail}" |
| 429 | — | "Muitas tentativas; aguarde um minuto." |
| 502 | `corretora_indisponivel` | "A Testnet não respondeu. Tente de novo em instantes." |
| 503 | `testnet_indisponivel` | "Conexão com a corretora de teste indisponível no servidor." |

## Como as ordens nascem (para o texto explicativo da tela)
Reunião do conselho (24 agentes) → decisão `BUY/SELL/CLOSE` → **motor de risco da sua conta** (limites oficiais
ou os seus, mais restritos) → regras da corretora (mínimos) → saldo de teste conferido → registro local
"enviando" → ordem a mercado na Testnet com id único por (conta, decisão) → resultado gravado →
reconciliação a cada minuto. Stop-loss, take profit e limite diário de perda rodam em código, sem IA.
Quando o conselho decide `WAIT` ou `HOLD`, nenhuma ordem é enviada.
