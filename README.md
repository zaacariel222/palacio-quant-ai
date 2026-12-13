# PALÁCIO QUANT AI

Sistema multiagente de inteligência financeira quantitativa desenvolvido pela **Palácio Digital**.
Uma empresa virtual de inteligência financeira composta por **24 agentes especializados** que trabalham em conjunto, compartilham informações, contestam hipóteses e encaminham conclusões por uma hierarquia organizacional — sempre sob um **motor de risco independente** com prioridade operacional máxima.

> **Estado atual:** fundação completa e testada em ambiente de **simulação**. Nenhum agente acessa credenciais reais de corretora. Decisões executáveis (BUY/SELL/CLOSE) só existem com aprovação do motor de risco, imposta por validação de schema.

## Arquitetura

```
Frontend (Lovable / React)  ←→  API Gateway (FastAPI + WebSockets)
                Orquestrador Multiagente (ciclo hierárquico; LangGraph opcional)
┌──────────────────┬──────────────────┬──────────────────┬──────────────────┐
│ 01 Inteligência  │ 02 Análise       │ 03 Quantitativa  │ 04 Proteção      │
│ de Mercado       │ Técnica          │                  │ Patrimonial      │
│ ATLAS ORACLE     │ VISION TREND     │ EINSTEIN CHRONOS │ GUARDIAN CAPITAL │
│ PULSE LEVIATHAN  │ VOLUME FLOW      │ MULTIVERSE       │ SHIELD SENTINEL  │
│ MACRO            │ LEVELS           │ NEURAL           │                  │
├──────────────────┴──────────────────┴──────────────────┴──────────────────┤
│ 05 Conselho Executivo: SUPERVISOR → CHALLENGER → STRATEGIST → MAGNUS  │
├───────────────────────────────────────────────────────────────────────┤
│ 06 Execução e Auditoria: EXECUTOR (simulação/testnet) | AUDITOR       │
├───────────────────────────────────────────────────────────────────────┤
│ Motor de Risco Independente (determinístico) · Simulador · Backtesting│
│ Monte Carlo · Memória persistente · Auditoria append-only             │
└───────────────────────────────────────────────────────────────────────┘
```

Princípios:

- **Hierarquia real**: relatórios sobem dos departamentos ao conselho; o CHALLENGER contesta antes da decisão.
- **Risco acima de tudo**: o departamento de risco e o motor independente podem bloquear qualquer decisão do executivo.
- **Cálculo determinístico**: indicadores, estatística, Monte Carlo e backtesting rodam em NumPy/Pandas — LLM nunca substitui matemática.
- **Evidência rastreável**: toda afirmação carrega fonte, horário e tipo (fato/hipótese/previsão).
- **Simulação primeiro**: paper trading com taxas e slippage; Binance Spot Testnet preparada, sem chaves reais.

## Início rápido

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Testes (21 testes)
pytest -q

# Um ciclo completo de análise com os 24 agentes
python scripts/run_simulation_cycle.py BTCUSDT

# API para o frontend
uvicorn api.main:get_app --factory --port 8000
# GET /health · GET /agents · POST /cycles/run · GET /meetings · WS /ws/events

# Docker (API + PostgreSQL + Redis)
docker compose up --build
```

## Estrutura

```
config/agents/     24 configurações YAML (system prompt, ferramentas, permissões)
config/risk_limits.yaml   limites do motor de risco (somente leitura pelos agentes)
config/models.yaml        modelo de LLM por agente
src/core/          schemas Pydantic, AgentBase, memória, eventos, clientes LLM
src/agents/        implementações dos 24 agentes + registro
src/quantitative/  indicadores, estatística, Monte Carlo, backtester
src/risk/          motor de risco independente + circuit breaker
src/simulation/    paper exchange + adaptador Binance Spot Testnet
src/orchestrator/  ciclo hierárquico, reuniões auditáveis, grafo LangGraph opcional
src/api/           FastAPI + WebSockets
src/audit/         registro append-only de reuniões e decisões
tests/             testes unitários e de integração
docs/              arquitetura, agentes, risco, segurança, instalação, custos, implantação
```

## Fase 02 — Inteligência de mercado em tempo real (branch `muse/market-intelligence`)

- **Dados reais da Binance** (REST + WebSocket, sem chaves): 10 ativos × 7 períodos, orderbook, liquidez, spread, volatilidade e variação 24h, com rate limit, cache, validação e reconexão automática.
- **Carteira virtual de 10.000 USDT** com ledger completo e persistência (taxas, slippage, drawdown, desempenho por ativo/estratégia, custos de IA).
- **Serviço contínuo orientado a eventos**: ciclos por fechamento de candle de 15m, movimento relevante ou heartbeat horário; trava de integridade bloqueia operações com dados velhos.
- **Central de eventos** para o escritório 3D: 14 tipos de evento com agente, departamento, origem dos dados e ambiente.
- **Avaliação automática** de 1h/24h/7d/30d contra referências simples, líquido de custos.

```bash
PYTHONPATH=src python -m service.runner --symbol BTCUSDT   # serviço contínuo
PYTHONPATH=src python -m service.runner --once             # um ciclo
```

## Documentação

- [Dados de mercado](docs/MARKET_DATA.md)
- [Eventos em tempo real](docs/REALTIME_EVENTS.md)
- [Motor de simulação](docs/SIMULATION_ENGINE.md)
- [Implantação](docs/DEPLOYMENT.md)
- [Arquitetura](docs/architecture.md)
- [Os 24 agentes](docs/agents.md)
- [Motor de risco](docs/risk_engine.md)
- [Segurança](docs/security.md)
- [Instalação](docs/installation.md)
- [Custos operacionais](docs/costs.md)

## Avisos

- Este software é uma plataforma de pesquisa e simulação. **Não é recomendação de investimento.**
- Resultados de backtest e simulação não garantem resultados futuros.
- Operação com dinheiro real exige revisão de segurança, controles adicionais e decisão explícita do proprietário — fora do escopo desta fase.
