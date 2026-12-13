# Verificação de Autenticidade dos Dados — Fase 03

## Auditoria executada (12/12/2026, 22:40 America/Bahia)

| Item | Resultado |
|---|---|
| Endpoint de relógio | `GET https://data-api.binance.vision/api/v3/time` |
| `serverTime` retornado | `1797126026061` = 2026-12-13T01:40:26.061Z |
| Horário local UTC | 2026-12-13T01:40:24.4Z → 01:40:25.3Z (antes/depois da chamada) |
| Desvio local × servidor | ≈ −1,2 s (dentro da latência da chamada; tolerância do sistema: 10 s) |
| Header de peso | `x-mbx-used-weight-1m: 5` |
| Último preço BTCUSDT | 47.807,38 (`/api/v3/ticker/price`) |
| Último candle 1h (em formação) | `[1797123600000, "47740.48", "47865.16", "47701.00", "47807.38", "368.17", 1797127199999, ...]` |
| Último candle fechado | abertura 1797120000000, fechamento 47.740,48 |
| Cache | Cache TTL em memória do cliente (klines 20 s, depth 2 s, ticker 15 s); a auditoria usou chamadas diretas sem cache |
| Dado demonstrativo | Nenhum: fonte `binance_rest` confirmada nas evidências do ciclo |

## Investigação da cotação de 47.840

O valor 47.840,04 apresentado no primeiro ciclo foi o fechamento do candle de 1h vigente às 01:33Z, obtido de `/api/v3/klines`. A consistência foi confirmada por três vias independentes:

1. **Binance**: `ticker/price` = 47.807,38 minutos depois, dentro do intervalo do candle (mín. 47.701,00 / máx. 47.865,16).
2. **blockchain.info**: `market_price_usd` = 47.653,46 no mesmo período (divergência de 0,33% entre fontes independentes).
3. **Relógio**: `serverTime` da Binance alinhado ao relógio local e aos timestamps dos candles.

O nível de preço (~47,8 mil) é o que o feed público retorna neste ambiente, cuja linha do tempo está em dezembro de 2026. Os dados são respostas reais da API, internamente consistentes; nenhum valor foi fabricado ou ajustado.

## Validação contínua implementada (`src/data/verification.py`)

A cada ciclo, antes de qualquer decisão executável:

- **Desvio de relógio** local × servidor ≤ 10 s.
- **Continuidade**: sequência de candles sem buracos; saltos > 25% entre candles reprovam.
- **Consistência cruzada**: ticker × fechamento do candle × meio do livro (WebSocket) com tolerância de 0,5%.
- **Frescor**: último candle com no máximo 2,5× o período de idade.

Qualquer falha reprova a integridade, força WAIT e emite `system_halted`.
