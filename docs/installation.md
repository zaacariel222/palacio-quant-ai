# Instalação

## Requisitos

- Python 3.11+ (testado em 3.12)
- Opcional: Docker para API + PostgreSQL + Redis

## Instalação local

```bash
git clone https://github.com/zaacariel222/palacio-quant-ai.git
cd palacio-quant-ai
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # ajuste se necessário; simulação funciona sem chaves
```

## Verificação

```bash
pytest -q                                   # 21 testes
python scripts/run_simulation_cycle.py      # ciclo completo com os 24 agentes
```

## API

```bash
uvicorn api.main:get_app --factory --port 8000
```

Endpoints: `GET /health`, `GET /agents`, `POST /cycles/run`, `GET /meetings`, `GET /meetings/{id}`, `GET /portfolio`, `GET /audit/summary`, `WS /ws/events`.

## Docker

```bash
docker compose up --build
```

Sobe a API na porta 8000 com PostgreSQL e Redis para evolução da persistência.
