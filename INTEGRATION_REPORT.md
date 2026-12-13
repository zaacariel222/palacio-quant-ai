# Relatório de integração — `integration/palacio-quant-core`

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

## Sobre o Lovable e o Muse
Não há código do Lovable neste repositório, então a compatibilidade com o escritório 3D **não foi
testada**. A branch `muse/market-intelligence` estava igual à `main` na última conferência. Se o Muse
for publicar um coletor da Binance, deve partir desta branch e usar `src/palacio/data/binance.py`.
