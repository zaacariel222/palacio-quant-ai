# Implantação em servidor

## Opção A — Docker Compose (recomendada para começar)

```bash
git clone https://github.com/zaacariel222/palacio-quant-ai.git
cd palacio-quant-ai
cp .env.example .env
docker compose up -d --build
curl http://localhost:8000/health
```

## Opção B — VPS com systemd

1. Instale Python 3.12 e crie o usuário de serviço.
2. Clone o repositório, crie o venv e instale com `pip install -e .`.
3. Configure `.env` (ambiente `simulation`).
4. Crie o serviço systemd executando `uvicorn api.main:get_app --factory --host 127.0.0.1 --port 8000`.
5. Coloque um proxy reverso (Caddy/Nginx) com TLS na frente.

## Recuperação de falhas

- A API é stateless; reiniciar o processo não perde memória (SQLite/PostgreSQL) nem auditoria (JSONL/volume).
- O SENTINEL monitora integridade de dados e erros de agentes a cada ciclo.
- Ciclos são idempotentes por `cycle_id`; ordens usam IDs de cliente únicos contra duplicidade.
- Em caso de incidente, o estado seguro é HALT/WAIT: sem decisão aprovada pelo risco, nada executa.

## Monitoramento

- `GET /health` para liveness.
- `WS /ws/events` para acompanhar ciclos em tempo real no frontend.
- `GET /audit/summary` para decisões agregadas.
- Logs de auditoria em `data/audit.jsonl` (volume persistente no Docker).
