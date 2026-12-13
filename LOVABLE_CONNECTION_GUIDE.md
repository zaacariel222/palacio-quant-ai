# Guia de conexão do Lovable

Backend oficial: branch `integration/palacio-quant-official`. Somente simulação.

| Item | Valor |
|---|---|
| URL da API | **Ainda não publicada.** Prevista: `https://api.quant.palaciododigital.com.br` |
| WebSocket | **Ainda não publicado.** Previsto: `wss://api.quant.palaciododigital.com.br/ws/events` |
| Local | `http://127.0.0.1:8000` e `ws://127.0.0.1:8000/ws/events` |
| Autenticação | JWT do Supabase Auth em `Authorization: Bearer …` |
| Contratos | [tipos TypeScript](docs/contracts/office.ts) · [JSON Schema](docs/contracts/office.schema.json) · `GET /openapi.json` |

Testado com o frontend do Lovable (commit `b61448e`) em 13/12/2026: resultados, incompatibilidades e o prompt para
o Lovable em [LOVABLE_FINAL_INTEGRATION.md](LOVABLE_FINAL_INTEGRATION.md).

## 1. Variáveis de ambiente

No Lovable (podem ser públicas):

```
VITE_PALACIO_API_URL=https://api.quant.palaciododigital.com.br
VITE_SUPABASE_URL=https://SEU-PROJETO.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=...
```

**Nunca** coloque no frontend: `PALACIO_API_TOKEN`, `service_role`/chave secreta do Supabase, chaves de IA ou senha do banco.

No servidor (`.env`, modelo em `.env.example`): `SUPABASE_URL` (o mesmo projeto do frontend), `SUPABASE_JWT_ISSUERS`
(com Lovable Cloud: `https://<project_id>.supabase.co`), `PALACIO_CORS_ORIGINS` (domínio exato do
Lovable, sem `*`), `PALACIO_DOMAIN` e `POSTGRES_PASSWORD`.

## 2. Login

Cadastro, senha, recuperação e 2FA usam o Supabase diretamente. A API só confere o token.

```ts
await supabase.auth.signInWithPassword({ email, password });
await supabase.auth.resetPasswordForEmail(email, { redirectTo: `${location.origin}/nova-senha` });
await supabase.auth.updateUser({ password });               // na página /nova-senha

// 2FA (aplicativo autenticador)
const { data: f } = await supabase.auth.mfa.enroll({ factorType: "totp" });   // mostre f.totp.qr_code
await supabase.auth.mfa.challengeAndVerify({ factorId: f.id, code });         // sessão passa a aal2
```

### Papéis
Uma conta nova não acessa nada (`403 no_role`) até o proprietário definir o papel, no SQL Editor do Supabase:

```sql
update auth.users
set raw_app_meta_data = coalesce(raw_app_meta_data, '{}'::jsonb) || '{"palacio_role":"visualizador"}'
where email = 'pessoa@exemplo.com';
```

O papel vale a partir do próximo token (`supabase.auth.refreshSession()` ou novo login). Um papel retirado
continua no token já emitido até ele vencer; para cortar na hora, encerre também a sessão.

| Ação | visualizador | operador | administrador | proprietario |
|---|:-:|:-:|:-:|:-:|
| Ver escritório, carteira e relatórios; conversar (respostas com dados) | ✓ | ✓ | ✓ | ✓ |
| Conversar usando IA | | ✓ | ✓ | ✓ |
| Parada de emergência | | ✓ | ✓ | ✓ |
| Liquidar posições, rodar ciclo ou backtest | | 2FA | 2FA | 2FA |
| Configurar IA dos agentes, ver auditoria, encerrar sessões de outros | | | 2FA | 2FA |
| Autorizar gasto com IA e definir preços | | | | 2FA |
| Retomar depois da parada | só no servidor: `python -m palacio resume` | | | |

`GET /api/auth/me` devolve papel, permissões e `mfa_needed_for_commands`. Use para mostrar ou esconder botões;
a API confere tudo de novo.

## 3. Cliente REST

```ts
const API = import.meta.env.VITE_PALACIO_API_URL;

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const { data } = await supabase.auth.getSession();
  const r = await fetch(API + path, {
    ...init,
    headers: { "content-type": "application/json", authorization: `Bearer ${data.session?.access_token ?? ""}` },
  });
  if (r.ok) return r.json();
  const e = await r.json().catch(() => ({}));
  throw Object.assign(new Error(typeof e.detail === "string" ? e.detail : "Dados inválidos"), { status: r.status, code: e.code });
}
```

| Rota | Uso |
|---|---|
| `GET /api/office` | os 24 funcionários + `seq` |
| `GET /api/office/events?after={seq}&limit=200` | eventos depois de um ponto |
| `GET /api/agents/{id}/status` · `/reports` · `/history` | estado, relatórios, conversa do usuário |
| `POST /api/agents/{id}/chat` | `{"message":"…"}`, até 1.000 caracteres e 20 por minuto |
| `GET /api/meetings` · `/api/decisions` | atas e decisões |
| `GET /api/wallet` · `/api/orders` · `/api/history` · `/api/performance` | carteira, ordens, execuções, patrimônio |
| `GET /api/evaluation/{1h,24h,7d,30d,90d}` | desempenho por período |
| `GET /api/market/{símbolo}?interval=1h` · `/api/indicators/{símbolo}` | candles e indicadores |
| `GET /api/risk` · `POST /api/risk/emergency-stop` | limites; parada (`{"liquidate":true}` também fecha posições) |
| `GET /api/ai/config` · `PUT /api/ai/agents/{id}` · `PUT /api/ai/budget` | IA por agente e orçamento |
| `GET /api/ai/performance` · `/api/costs` | acerto por agente e consumo |
| `GET /api/auth/me` · `/api/auth/sessions` · `DELETE /api/auth/sessions/{id}` · `POST /api/auth/logout` | sessão |
| `GET /api/system/health` · `/api/system/services` | saúde dos serviços |
| `GET /health` | pública |

`{id}` aceita `22_magnus`, `MAGNUS` ou `22`. As rotas antigas sem `/api` (`/agents`, `/meetings`, `/portfolio`,
`/wallet`, `/events`, `/evaluation/{janela}`, `/cycles/run`) continuam no formato do Muse, agora com login.

### Exemplos (valores reais de uma instalação nova, sem IA)

`GET /api/wallet`
```json
{"initial_balance":10000.0,"cash":10000.0,"equity":10000.0,"committed_capital":0,"realized_pnl":0,
 "unrealized_pnl":0,"total_pnl":0.0,"total_pnl_pct":0.0,"daily_pnl":0.0,"fees_paid":0,"slippage_paid":0,
 "ai_cost_usd":0.0,"drawdown_pct":0.0,"trades":0,"open_positions":[],"halted":false,"mode":"simulacao"}
```

`GET /api/agents/22_magnus/status`
```json
{"agent_id":"22_magnus","number":22,"name":"MAGNUS","role":"CEO e autoridade de decisão estratégica",
 "department":"05_conselho_executivo","department_name":"Conselho Executivo","status":"disconnected",
 "activity":"Aguardando o primeiro ciclo","last_analysis":null,"last_activity_at":null,"report":null,
 "in_meeting":false,"meetings_total":0,"intelligence_type":"llm_interpretation","uses_ai":true,
 "ai_connected":false,"model":null,"ai_usage_today":{"calls":0,"tokens":0,"cost_usd":0},
 "errors_total":0,"last_error":null,"ai_status":"claude: chave ausente no servidor"}
```

`POST /api/agents/22_magnus/chat`
```json
{"agent_id":"22_magnus","agent_name":"MAGNUS",
 "reply":{"id":2,"role":"agent","content":"Ainda não há decisão registrada.","mode":"dados","created_at":"2026-12-13T02:21:09Z"},
 "mode":"dados","model":null,"ai_connected":false,
 "notice":"nenhum modelo de IA conectado (claude: chave ausente no servidor); resposta montada com os dados do sistema",
 "can_authorize_trades":false,"suggested_questions":["Por que você não realizou operações hoje?"]}
```

Mostre `notice` junto da resposta e diferencie `mode: "ia"` de `mode: "dados"`. Pedidos como "compre" são
recusados: a conversa nunca cria nem autoriza operações.

## 4. WebSocket do escritório 3D

Envie o token na **primeira mensagem**, nunca na URL. `after` retoma de onde parou.

```ts
let seq: number | undefined;

export function connectOffice(onAgents: (a: AgentState[]) => void, onEvent: (e: OfficeEvent) => void) {
  let ws: WebSocket, retry = 1000, stopped = false, alive = 0;
  const open = async () => {
    const { data } = await supabase.auth.getSession();
    if (stopped) return;
    ws = new WebSocket(API.replace(/^http/, "ws") + "/ws/events");
    ws.onopen = () => ws.send(JSON.stringify({ token: data.session?.access_token, after: seq }));
    ws.onmessage = ({ data }) => {
      const m = JSON.parse(data); alive = Date.now();
      if (m.type === "connected") { retry = 1000; seq ??= m.seq; onAgents(m.agents); }
      else if (m.type === "error") { if (!["token_expired"].includes(m.code)) stopped = true; }
      else if (m.type !== "heartbeat") { seq = m.seq; onEvent(m); }
    };
    ws.onclose = () => { if (!stopped) setTimeout(open, retry = Math.min(retry * 2, 30000)); };
  };
  const watchdog = setInterval(() => { if (alive && Date.now() - alive > 45000) ws.close(); }, 10000);
  open();
  return () => { stopped = true; clearInterval(watchdog); ws?.close(); };
}
```

Mensagens de controle: `connected` (com `agents` e `seq`), `heartbeat` (a cada 15 s parado) e `error`
(`code`, `message`; a conexão fecha em seguida). São retomados no máximo 1.000 eventos; a lista `agents`
de `connected` é sempre o estado atual.

### Os 14 eventos

```json
{"seq":131,"event_id":"9f…","type":"agent_completed","agent_id":"07_trend","agent_name":"TREND",
 "department":"02_analise_tecnica","at":"2026-12-13T02:18:36Z","activity":"TREND concluiu a análise","status":"ok",
 "result":"…","data_origin":"binance_rest","environment":"simulation","cycle_id":"…","payload":{"mode":"calculo","signal":"WAIT"}}
```

| Evento | Quando | Sugestão no escritório |
|---|---|---|
| `meeting_started` / `meeting_completed` | início e fim do ciclo (`status:"error"` = interrompido) | reunir / dispersar |
| `agent_started` | começou a trabalhar | ir para a mesa |
| `agent_analyzing` | analisando | animação de trabalho |
| `agent_completed` | terminou; `status:"blocked"` = não contribuiu (sem dados ou sem IA) | balão com `result`; mesa apagada se `blocked` |
| `agent_error` | falhou | alerta |
| `decision_created` | decisão do MAGNUS | painel de decisão |
| `risk_approved` / `risk_rejected` | veredito do motor de risco | selo verde / vermelho |
| `simulation_order_created` | posição simulada aberta | EXECUTOR |
| `simulation_order_closed` | posição fechada; `payload.origin`: `conselho`, `stop_loss`, `take_profit` ou `liquidacao` | EXECUTOR |
| `portfolio_updated` | patrimônio reavaliado | atualizar a carteira |
| `market_updated` | novos dados de mercado | telas de mercado |
| `system_halted` | operação interrompida | aviso geral |

Estados do agente: `idle`, `working`, `error`, `no_data`, `disconnected`.
Entre ciclos não há atividade (com candles de 1 h, uma reunião por hora por ativo). Não simule trabalho:
deixe o escritório em repouso.

## 5. Erros

| HTTP | `code` | O que fazer |
|---|---|---|
| 401 | `missing_token`, `invalid_token` | ir para o login |
| 401 | `token_expired` | `refreshSession()` e repetir uma vez |
| 401 | `session_revoked`, `session_expired` | `signOut({ scope: "local" })` e novo login (limite padrão: 12 h) |
| 403 | `no_role` | avisar que a conta aguarda liberação |
| 403 | `forbidden` | esconder a ação |
| 403 | `mfa_required` | pedir o código 2FA e repetir |
| 404 / 422 | — | mostrar `detail` (no 422 pode ser uma lista) |
| 429 | — | esperar `Retry-After` |
| 503 | `auth_not_configured`, `auth_unavailable` | servidor sem login configurado ou Supabase fora do ar |
| — | erro de CORS | incluir o domínio exato em `PALACIO_CORS_ORIGINS` |

Pelo WebSocket chegam os mesmos códigos, mais `origin_not_allowed`.

## 6. Publicar o backend

Passo a passo detalhado: [docs/IMPLANTACAO.md](docs/IMPLANTACAO.md).

1. Servidor Linux com Docker e portas 80/443 abertas (custo a ser aprovado pelo proprietário).
2. DNS: registro `A` de `api.quant.palaciododigital.com.br` para o IP do servidor.
3. No Supabase, ative chaves JWT assimétricas (ES256). Projeto antigo com HS256: preencha `SUPABASE_JWT_SECRET`.
4. `cp .env.example .env`, preencha e rode `docker compose --profile publico up -d --build`.

O certificado HTTPS é emitido pelo Caddy; `wss://` usa a mesma porta.
Copie a pasta `backups/` para outro lugar: ela fica no mesmo servidor.

## 7. Teste de conexão

```bash
API=https://api.quant.palaciododigital.com.br
curl -s $API/health                                  # {"status":"ok","mode":"simulacao","real_money":false} ("starting" até o 1º ciclo)
curl -s -o /dev/null -w '%{http_code}\n' $API/api/wallet                     # 401
curl -s -H "authorization: Bearer $TOKEN_DO_USUARIO" $API/api/auth/me        # papel e permissões
curl -si -X OPTIONS $API/api/wallet -H "origin: https://SEU-APP.lovable.app" \
  -H "access-control-request-method: GET" | grep -i access-control-allow-origin
```

No navegador: entrar, ver os 24 agentes em `connected`, perguntar algo ao MAGNUS e recarregar a página (a
conversa deve continuar). Sem internet por 1 minuto, a conexão deve voltar sem perder eventos.
Para testar tudo localmente com a Binance real: `python scripts/e2e.py`.
