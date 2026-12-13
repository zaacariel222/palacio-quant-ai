# Relatório de integração

Primeira parte: `integration/palacio-quant-core`. A versão oficial está na última seção.

## Histórico
O merge `4e81ae2` registra `b1fbfcf` (Muse) como ancestral, com a árvore baseada no código auditado.
Os arquivos do Muse continuam recuperáveis: `git show b1fbfcf:<caminho>`.
**Atenção:** um PR desta branch para a `main` remove a árvore `src/core`, `src/agents` etc. do Muse.

## Portado do Muse
Indicadores (MACD, Bollinger, ADX, OBV, VWAP, Fibonacci, perfil de volume); FLOW (agora com o livro
de ofertas público); NEURAL (corrigido); cenários Monte Carlo de preço; correlação no ATLAS;
rotas `/agents`, `/meetings`, `/portfolio`, `/audit/summary`, `/cycles/run`, `/ws/events`; Makefile;
cenários de teste.

## Não portado
| Item | Motivo |
|---|---|
| Provedores simulados de notícias, sentimento, on-chain e macro | geravam "fatos" inventados |
| `BinanceTestnetAdapter` | sem uso, sem testes e com URL livre; refazer com host fixo |
| `FinalDecision` com aprovação embutida | aprovação podia ser forjada |
| PostgreSQL/Redis no Compose | não usados |
| EventBus em memória e AgentBase | substituídos por auditoria persistida e pelo pipeline |

## Mudanças que afetam quem usava a API do Muse
- Comando: `uvicorn palacio.api.app:create_app --factory`.
- `POST /cycles/run` exige `PALACIO_API_TOKEN` e usa dados reais da Binance; no mesmo candle devolve a
  reunião já existente.
- Antes da primeira análise, `/meetings` vem vazio.
- `/ws/events` publica `agent.report` e `cycle.finished` (não mais `agent.started`/`cycle.started`).
- Com token configurado, o WebSocket exige o token como primeira mensagem.

---

# Versão oficial — `integration/palacio-quant-official`

Parte de `84a5469`. Os merges registram `muse/market-intelligence` até `e882f40` como ancestral, mantendo a árvore auditada.
`feat/base-simulacao` e `main` já estavam contidas. **Um PR para a `main` remove a árvore antiga do Muse** (recuperável no histórico).

| Ideia do Muse | Como entrou |
|---|---|
| Fluxo WebSocket da Binance | `data/stream.py`: reescrito, com horário da corretora e reconexão testada |
| Fontes públicas (notícias, Fear & Greed, on-chain, macro) | `data/intelligence.py`: fonte fora do ar vira erro, nunca dado simulado |
| Catálogo de 14 eventos | `events.py`: persistido, com cursor e entrega entre processos |
| Carteira, avaliação por janela, scorecard | `service.wallet()` e `evaluation.py`, com custos e horizonte corrigidos |
| Verificação numérica das respostas de IA | `ai/gateway.py`: número sem origem vira WAIT |
| Rotas `/wallet`, `/evaluation`, `/events`, tipo de inteligência | `api/compat.py`, agora com login |

Não portados: provedores simulados, motor de risco do Muse, reuniões extraordinárias (repetiriam decisões no mesmo candle),
execução parcial, Sharpe/Sortino por ciclo e `assets/` 3D (pertence ao frontend, e o arquivo está corrompido).

## Mudanças para quem já usava a API
- Tudo, exceto `/health` e a página `/painel`, exige login. Sem login configurado a API responde 503.
- `/ws/events` usa os 14 eventos (antes `agent.report`/`cycle.finished`) e começa com `connected`.
- O Compose exige `POSTGRES_PASSWORD`. A carteira de um SQLite anterior é importada se continuar no mesmo arquivo;
  **não há migração automática de SQLite para PostgreSQL**.
