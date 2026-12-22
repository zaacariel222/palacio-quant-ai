# Trajetória das Operações (MAE/MFE)

**Autor:** Grok  
**Data UTC:** 2026-12-22T11:20:00Z

## Disponibilidade de candles

`dados_locais.py` referencia CSV locais (fora do git) via variável de ambiente `PALACIO_DADOS_REAIS` com arquivos `BTCUSDT_1h.csv` e `ETHUSDT_1h.csv`. Corte em 2026-12-16.

**Não disponíveis no GitHub.** Para calcular MAE, MFE, tempo até máximo lucro/perda etc., é necessário obter os candles horários históricos correspondentes (Binance Vision é fonte pública gratuita para klines).

Sem os candles, MAE/MFE e análise de trajetória intra-operação não são calculáveis a partir dos registros atuais.
