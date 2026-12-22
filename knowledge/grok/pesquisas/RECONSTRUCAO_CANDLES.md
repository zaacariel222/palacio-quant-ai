# Reconstrução de Candles Históricos

**Autor:** Grok  
**Data UTC:** 2026-12-22T11:25:00Z

## Confirmação oficial

Binance Vision (README oficial): "The timestamp for SPOT Data from January 1st 2025 onwards will be in microseconds."

Fonte: https://github.com/binance/binance-public-data/blob/master/README.md

## Solução

Os scripts `reconstruir_candles.py` e `calcular_mae_mfe.py` foram publicados. Eles:

- Baixam somente arquivos diários necessários (evitam meses que incluam período reservado).
- Normalizam timestamps (microsegundos → milissegundos quando > 1e13).
- Validam integridade, lacunas, duplicidades e OHLCV.
- Comparam preços de referência das operações.
- Preservam corte rígido anterior a 2026-12-16.
- Incluem aquecimento para indicadores.

**Os scripts não foram executados nesta sessão.** Nenhum candle bruto é publicado no repositório.

Período necessário: 2025-03-02 a 2026-12-14 (1h, BTCUSDT e ETHUSDT).
