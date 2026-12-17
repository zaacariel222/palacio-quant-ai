COPY (SELECT symbol, interval, open_time, open, high, low, close, volume, source, fetched_at FROM candles
      WHERE interval = '1h' AND symbol IN ('BTCUSDT', 'ETHUSDT')
        AND open_time >= (extract(epoch from now()) * 1000)::bigint - 260 * 3600000
      ORDER BY symbol, open_time) TO STDOUT WITH (FORMAT csv, HEADER);
