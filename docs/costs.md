# Estimativa de custos operacionais

## Configuração atual (simulação)

| Item | Custo |
|---|---|
| LLM | US$ 0 — cliente simulado determinístico por padrão |
| Dados de mercado | US$ 0 — gerador sintético; candles públicos da Binance são gratuitos |
| Infraestrutura local | US$ 0 — roda em qualquer máquina com Python |
| Banco de dados | US$ 0 — SQLite local |

## Cenário com LLM real (opcional)

Com `grok` configurado em `config/models.yaml` para agentes de interpretação:

- Um ciclo usa no máximo 24 chamadas (uma por agente); na prática, agentes de cálculo não precisam de LLM — recomenda-se habilitar LLM apenas em ORACLE, PULSE, SUPERVISOR, CHALLENGER, STRATEGIST e MAGNUS (6 chamadas/ciclo).
- Com ciclos a cada hora: ~144 chamadas/dia. A US$ 0,01–0,05 por chamada (estimativa conservadora), US$ 1,50–7,20/dia.
- O teto é controlado por `LLM_MAX_CALLS_PER_CYCLE` e `LLM_MONTHLY_BUDGET_USD` no `.env`.

## Cenário SaaS (evolução)

- Servidor: VPS de 2–4 vCPU (US$ 10–40/mês) comporta API + workers de ciclo.
- PostgreSQL/Redis gerenciados: US$ 0–25/mês em planos iniciais (Supabase/Upstash).
- Custos variáveis dominantes: chamadas de LLM e provedores de dados pagos (notícias/on-chain profissionais), apenas se contratados.
