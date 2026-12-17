COPY (SELECT id, symbol, side, quantity, price, fee, slippage, origin, created_at FROM fills
      WHERE created_at >= '2026-12-18' ORDER BY id) TO STDOUT WITH (FORMAT csv, HEADER);
