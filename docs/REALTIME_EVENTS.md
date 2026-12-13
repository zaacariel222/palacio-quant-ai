# Central de Eventos em Tempo Real — Escritório 3D

O frontend (Lovable) consome os eventos via `WS /ws/events` ou `GET /events` para animar os agentes e as reuniões. Eventos nascem apenas de trabalho real — nenhuma atividade é fabricada.

## Tipos de evento

| Evento | Quando |
|---|---|
| `agent_started` | Agente inicia sua análise no ciclo |
| `agent_analyzing` | Reservado para etapas longas de análise |
| `agent_completed` | Agente conclui e entrega o relatório |
| `agent_error` | Agente falha (relatório de erro estruturado) |
| `meeting_started` | Reunião do ciclo começa |
| `meeting_completed` | Reunião termina e é auditada |
| `decision_created` | MAGNUS emite a decisão final |
| `risk_approved` | Motor de risco aprova proposta executável |
| `risk_rejected` | Motor de risco reprova a proposta |
| `simulation_order_created` | Ordem simulada executada na carteira virtual |
| `simulation_order_closed` | Posição simulada encerrada |
| `portfolio_updated` | Equity da carteira registrada após o ciclo |
| `market_updated` | Dados de mercado do ciclo atualizados |
| `system_halted` | Trava de integridade bloqueou operações |

## Formato

```json
{
  "event_id": "uuid-hex",
  "type": "agent_completed",
  "agent_id": "07_trend",
  "agent_name": "TREND",
  "department": "02_analise_tecnica",
  "at": "2026-12-12T22:33:00Z",
  "activity": "TREND concluiu a análise",
  "status": "ok",
  "result": "Tendências por período gráfico real: {...}",
  "data_origin": "binance_rest",
  "environment": "simulation",
  "cycle_id": "uuid-hex",
  "payload": {}
}
```

- `data_origin`: `binance_rest` | `binance_ws` | `simulated` | `internal`.
- `status`: `ok` | `running` | `error` | `blocked`.
- `environment`: sempre `simulation` nesta fase.

## Consumo

```js
const ws = new WebSocket("ws://localhost:8000/ws/events");
ws.onmessage = (msg) => {
  const event = JSON.parse(msg.data);
  // animar o agente event.agent_name conforme event.type
};
```
