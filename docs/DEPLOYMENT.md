# Implantação — Fase 02

## Estado atual de hospedagem (transparência)

O serviço contínuo está **rodando nesta máquina de trabalho** (processo em segundo plano + agendamento horário de verificação e reporte). Ele ainda **não** está hospedado em uma VPS pública: a implantação abaixo está pronta para isso, mas exige a contratação/configuração do servidor pelo proprietário.

## Docker (recomendado)

```bash
git clone https://github.com/zaacariel222/palacio-quant-ai.git
cd palacio-quant-ai
git checkout muse/market-intelligence
cp .env.example .env
docker compose up -d --build
curl http://localhost:8000/health
```

O Compose sobe três serviços: `api` (FastAPI/WebSockets), `worker` (serviço contínuo de ciclos) e `db`/`redis` para evolução da persistência. O volume `./data` preserva carteira, mercado, memória e auditoria entre reinícios.

## VPS sem Docker

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
PYTHONPATH=src python -m service.runner --symbol BTCUSDT   # serviço contínuo
uvicorn api.main:get_app --factory --port 8000             # API
```

Use systemd com `Restart=always` para os dois processos e um proxy reverso com TLS na frente da API.

## Recuperação de falhas

- Estado completo em SQLite + JSONL no volume `data/`: reinício retoma sem perder histórico.
- WebSocket reconecta sozinho com backoff; REST tem cache e rate limit próprios.
- Trava de integridade: sem dados frescos, nenhuma operação simulada nova.
- Ordens com IDs únicos: reinício no meio de um ciclo não duplica execuções.

## Monitoramento

- `GET /health` — integridade, fonte de dados e agentes.
- `GET /wallet` — carteira virtual completa.
- `GET /evaluation/{1h|24h|7d|30d}` — desempenho líquido vs. referências.
- `WS /ws/events` — eventos do escritório 3D em tempo real.
- Logs do worker em `data/service.log` (execução local) ou `docker compose logs worker`.
