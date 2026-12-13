# PALÁCIO QUANT AI

Sistema multiagente de inteligência financeira quantitativa da **Palácio Digital**.

> **Somente simulação.** Não há conexão com corretoras, nenhum modelo de IA é chamado
> e nada aqui é recomendação de investimento.

## Como rodar

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
python scripts/run_simulation.py   # dados sintéticos
```

## Estado atual

| Item | Situação |
|---|---|
| Schemas, motor de risco, corretora simulada | Implementado e testado |
| Indicadores SMA, EMA, RSI, ATR | Implementado e testado |
| 24 agentes (prompt, permissões) em `config/` | Somente configuração |
| Memória por agente e auditoria (SQLite) | Implementado e testado |
| Ciclo ATLAS → TREND → CHALLENGER → MAGNUS | Regras determinísticas, sem IA |
| Integração com LLM, LangGraph | Pendente |
| Dados reais, Binance Spot Testnet | Pendente |
| Backtesting, Monte Carlo, machine learning | Pendente |
| FastAPI, WebSockets (frontend Lovable) | Pendente |
| PostgreSQL/Supabase, Redis, Docker, monitoramento | Pendente |
| Multiusuário (SaaS) | Pendente |

## Fluxo

```
agentes → Decision (proposta) → motor de risco → corretora simulada
                 └──────────── auditoria ────────────┘
```

Detalhes do risco e limitações conhecidas em [docs/risco.md](docs/risco.md).
