# MARKET_DATA_SOURCES.md
## Fontes de dados públicas — FASE 12

---

## Disponíveis (gratuitas)

| Fonte | Dados | Limitação |
|-------|-------|-----------|
| Binance Vision | Klines históricos (1m-1d) | Sem funding/OI histórico completo |
| Binance API pública | Klines, depth, trades | Rate limit; sem chave |
| CoinGecko | Preços, market cap | Latência; sem order flow |

---

## Não disponíveis gratuitamente

| Dado | Motivo |
|------|--------|
| Funding rate histórico completo | API limitada |
| Open interest histórico | Requer chave ou pago |
| Liquidações | Não público |
| Order flow agressivo | Requer WebSocket + processamento |
| On-chain | APIs pagas ou limitadas |

---

## Recomendação

Usar Binance Vision para histórico. Não inventar dados indisponíveis.
