# Dados de Mercado — Fase 02

## Fonte

Binance pública (sem chaves): REST em `data-api.binance.vision` e WebSocket em `data-stream.binance.vision`.

## Cobertura

- **Ativos**: BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT, ADAUSDT, DOGEUSDT, LINKUSDT, AVAXUSDT, LTCUSDT.
- **Períodos**: 1m, 5m, 15m, 30m, 1h, 4h, 1d (200 candles por período).
- **Coletas**: preço, volume, livro de ofertas (spread, desequilíbrio, liquidez em USD), volatilidade, histórico de candles e variação percentual 24h.

## REST (`src/data/binance_rest.py`)

- Rate limiter por peso com orçamento conservador de 1.000/min (limite da Binance: 6.000/min), com leitura do header `x-mbx-used-weight-1m`.
- Cache TTL por endpoint (klines 20s, depth 2s, ticker 15s).
- Validação estrutural de candles (high/low consistentes, volume ≥ 0, timestamps ordenados) e de orderbook (bid < ask).
- HTTP 429 levanta erro explícito e pausa coletas — nunca tenta contornar o limite.

## WebSocket (`src/data/binance_ws.py`)

- Streams combinados: `bookTicker` + `kline_15m` dos 10 símbolos.
- Reconexão automática com backoff exponencial (1s → 60s) e ping/pong.
- Estado de saúde: conectado e com mensagem nos últimos 30s.

## Persistência e frescor (`src/data/market_store.py`)

- Candles persistidos em SQLite (`data/market.db`), chave (símbolo, período, timestamp).
- `is_fresh`: dado é fresco se o último candle tem no máximo 2,5× o período.
- **Trava de integridade**: fonte real indisponível, candles velhos ou WebSocket caído bloqueiam novas operações simuladas (decisão WAIT + evento `system_halted`).

## Dados ainda simulados (honestidade de origem)

Notícias (ORACLE), sentimento social (PULSE), on-chain (LEVIATHAN) e macro (MACRO) usam provedores simulados rotulados, aguardando integração real. Toda evidência desses agentes declara a origem simulada; eles nunca fundamentam sozinhos uma operação.
