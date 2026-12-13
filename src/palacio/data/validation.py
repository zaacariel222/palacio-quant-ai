"""Validação com a Binance REAL: `python -m palacio validate-binance`. Só dados públicos, sem chaves."""
import asyncio
import time
from datetime import datetime, timezone

from palacio.data.binance import INTERVAL_MS, SYMBOLS, BinanceClient, CandleCache, sync
from palacio.data.stream import MarketStream


def validate(symbols=SYMBOLS, interval: str = "1h", candles: int = 300, seconds: float = 25) -> dict:
    client, cache, checks = BinanceClient(retries=2), CandleCache(":memory:"), []

    def check(name, work):
        started = time.perf_counter()
        try:
            ok, detail = work()
        except Exception as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        checks.append({"check": name, "ok": ok, "detail": detail, "seconds": round(time.perf_counter() - started, 2)})

    def clock():
        skew = client.clock_skew()
        return abs(skew) <= 10, f"diferença de {skew:.3f}s"

    def history(symbol):
        now, step = int(time.time() * 1000), INTERVAL_MS[interval]
        result = sync(client, cache, symbol, interval, now - candles * step, now)
        last = cache.load(symbol, interval, 1)[-1]
        closed = last.open_time + step <= now
        ok = result.received >= candles - 1 and not (result.rejected or result.duplicates or result.gaps) and closed
        when = datetime.fromtimestamp(last.open_time / 1000, timezone.utc).isoformat()
        return ok, f"{result.received} candles, {len(result.gaps)} lacunas, último fechado {when} a {last.close}"

    def price(symbol):
        spot, last = client.price(symbol), cache.load(symbol, interval, 1)[-1].close
        return abs(spot / last - 1) < 0.1, f"{spot} ({(spot / last - 1) * 100:+.2f}% do último fechamento)"

    def book():
        depth = client.depth("BTCUSDT")
        bid, ask = float(depth["bids"][0][0]), float(depth["asks"][0][0])
        return bid < ask, f"compra {bid}, venda {ask}"

    def stream():
        live = MarketStream(symbols, interval, lambda s: None)

        async def listen():
            task = asyncio.create_task(live.run())
            end = time.monotonic() + seconds
            while time.monotonic() < end and not all(live.tick(s) for s in symbols):
                await asyncio.sleep(0.2)
            found = {s: live.tick(s) for s in symbols}
            live.stop()
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            return found
        ticks = asyncio.run(listen())
        missing = [s for s, t in ticks.items() if not t]
        return not missing, (f"sem cotação de {missing}; {live.last_error}" if missing else
                             "; ".join(f"{s} {t[0]}" for s, t in ticks.items()))

    check("relogio", clock)
    for symbol in symbols:
        check(f"historico:{symbol}", lambda symbol=symbol: history(symbol))
        check(f"preco:{symbol}", lambda symbol=symbol: price(symbol))
    check("livro:BTCUSDT", book)
    check("websocket", stream)
    return {"ok": all(c["ok"] for c in checks), "at": datetime.now(timezone.utc).isoformat(),
            "rest": client.base_url, "checks": checks}
