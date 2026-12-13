# Integração com o frontend (Lovable / escritório 3D)

Contrato interativo: `GET /openapi.json` e `/docs`. **Ainda não testado contra o frontend real.**

## Acesso
- Base local: `http://127.0.0.1:8000`. Uma página publicada em HTTPS precisa de proxy com TLS.
- `PALACIO_CORS_ORIGINS=https://seu-app.lovable.app`
- Cabeçalho `Authorization: Bearer <PALACIO_API_TOKEN>`. Não embuta o token no código do navegador:
  quem abrir a página poderá lê-lo. Use uma função de servidor como intermediária.

## REST
| Rota | Uso |
|---|---|
| `GET /health` | pública; `status`, `mode`, `real_money:false` |
| `GET /api/agents`, `/api/agents/{nome}` | os 24, com `department`, `role`, `last_status`, `last_mode`, `ai_connected` |
| `GET /api/meetings`, `/api/decisions` | atas e decisões |
| `GET /api/portfolio`, `/api/history`, `/api/performance` | carteira virtual, ordens, patrimônio |
| `GET /api/market/{s}`, `/api/indicators/{s}` | candles e indicadores (`?interval=1h`) |
| `GET /api/risk`, `/api/audit`, `/api/costs`, `/api/system/health` | risco, auditoria, custos |
| `GET /api/memory/{nome}` e `/api/memory/coletiva` | memória |
| `GET /api/strategies`, `/api/simulations`; `POST /api/simulations/backtest` | pesquisa (422 sem histórico: rode `sync`) |
| `POST /api/risk/emergency-stop` | bloqueia compras; retomar só no servidor |

Rotas no formato v0.1 do Muse: `/agents`, `/meetings`, `/meetings/{id}`, `/portfolio`,
`/audit/summary`, `POST /cycles/run`.

## WebSocket
Se houver token, envie-o como **primeira mensagem** (texto puro). Nunca na URL.

- `/ws`: `{"type":"meeting","data":{…}}` para cada reunião nova; `{"type":"heartbeat","data":"ok"}` a cada 5 s.
- `/ws/events`: `{"type":"agent.report","at":…,"payload":{"agent","cycle","status"}}` e
  `{"type":"cycle.finished","payload":{"cycle","decision"}}`.

## Reunião (`/api/meetings`, `/ws`)
```json
{"id":"…","symbol":"BTCUSDT","interval":"1h","at":"ISO-8601","duration_ms":0,"ai_cost_usd":0,
 "reports":[{"agent":"ATLAS","summary":"…","status":"ok","mode":"calculo","signal":"WAIT",
             "evidence":[],"objections":[],"uncertainties":[],"created_at":"…"}],
 "messages":[{"from":"ATLAS","to":"SUPERVISOR"}],
 "decision":{"action":"WAIT","rationale":"…"},
 "risk_approved":null,"risk_reasons":[],"fill":null}
```

## Animando o escritório sem fingir atividade
- Os relatórios chegam **depois** de o ciclo terminar; a animação é uma reprodução, não ao vivo.
- Use `messages` para quem "vai até quem".
- `status`: `ok` trabalhou; `desconectado`, `sem_dados`, `nao_implementado`, `erro` não contribuíram
  (mostre a mesa apagada ou um aviso).
- `mode`: `ia`, `calculo` ou `regras`. Não apresente `calculo`/`regras` como fala de IA.
- Sem reunião nova, o escritório fica em repouso. Com candles de 1h, isso é uma reunião por hora por ativo.
