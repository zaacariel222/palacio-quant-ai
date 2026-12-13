# Estado do projeto — atualizado em 12/12/2026

Branch ativa: `integration/palacio-quant-core`. `main` contém a versão v0.1.0 do Muse, intocada.
**Dinheiro real: não existe caminho no código.**

## Implementado e testado (automatizado, com dublês no lugar de Binance e IA)
- Coletor de candles públicos: paginação, cache, validação, lacunas, duplicatas, limites de API
- Backtesting (custos, latência, liquidez, métricas, fora da amostra, walk-forward)
- Monte Carlo até 10.000; NEURAL de referência
- 24 agentes no fluxo; hierarquia; memória individual e coletiva
- LangGraph; motor de risco; corretora simulada persistente; parada de emergência
- API FastAPI, WebSockets, token; custos e orçamento de IA; recuperação de falhas
- Docker: o CI constrói e verifica `/health` com o coletor desligado

## Depende de serviço externo — NÃO verificado contra o serviço real
| Item | O que falta |
|---|---|
| Binance (dados reais) | rodar fora deste ambiente (acesso bloqueado aqui); **nenhum dado real foi usado** |
| Claude, Grok, OpenAI, Gemini, modelo local | chaves no `.env`; **nenhuma chamada real feita** |
| Frontend Lovable | código/contrato do escritório 3D |

## Agentes sem contribuição hoje
ORACLE e PULSE (sem fonte de notícias/redes), LEVIATHAN e MACRO (sem fonte). Sem chave de IA também
ficam desconectados SUPERVISOR, CHALLENGER, STRATEGIST e MAGNUS, e o sistema decide WAIT
(ou usa regras fixas, se `PALACIO_RULES_FALLBACK=1`).

## Trabalho paralelo
`muse/market-intelligence` (`c692b14`) ainda não foi auditado nem integrado: ver
`INTEGRATION_REPORT.md`.

## Pendente, em ordem sugerida
1. Rodar `sync` + `backtest` com dados reais e revisar resultados.
2. **Stop-loss determinístico** (hoje só o MAGNUS fecha posições).
3. Conectar uma IA e conferir custo e qualidade reais.
4. Fontes para ORACLE, PULSE, LEVIATHAN, MACRO.
5. PostgreSQL + Alembic e Redis (hoje: SQLite e fila em processo).
6. Binance Spot Testnet com host fixo.
7. Alertas externos, métricas, multiusuário (SaaS), TLS.

## Limitações conhecidas
Ver `docs/risco.md`.

## Executar
```bash
cp .env.example .env            # defina PALACIO_API_TOKEN
docker compose up -d --build
docker compose exec palacio python -m palacio sync --symbol BTCUSDT --interval 1h --days 365
docker compose exec palacio python -m palacio backtest --symbol BTCUSDT --strategy sma_cross
docker compose exec palacio python -m palacio halt     # parada de emergência (resume desfaz)
```

## Custo de IA (estimativa)
Entrada medida: ~3,7 mil tokens por ciclo em 4 chamadas (caracteres ÷ 4; dados de teste).
Saída suposta: 300–700 tokens por chamada. 2 ativos, candles de 1h (48 ciclos/dia), 30 dias:

| Modelo Claude | US$/mês |
|---|---|
| Haiku 5.5 | 1,40 – 2,55 |
| Sonnet 5.5 | 28 – 51 |
| Opus 5.5 | 56 – 102 |

Preços em <https://platform.claude.com/docs/en/about-claude/pricing>, consultados em 12/12/2026.
Outros provedores não foram estimados. Os tetos em `config/models.yaml` (US$ 2/dia, 500 mil tokens)
bloqueiam o plano Opus antes do fim do dia. Servidor não incluído.
