import json
from urllib.parse import parse_qs, urlparse

import pytest

from palacio.backtest.engine import Costs, buy_and_hold, run_backtest, sma_cross, walk_forward
from palacio.data.binance import (BinanceClient, Candle, CandleCache, MarketDataError, find_gaps,
                                  sync)
from palacio.quant.monte_carlo import monte_carlo

H = 3_600_000


def row(i, close=100.0):
    return [i * H, "100", str(max(101, close)), str(min(99, close)), str(close), "1000"]


def fake(rows, calls):
    """Imita /klines: filtra por período e devolve no máximo `limit` linhas."""
    def transport(url, timeout):
        q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
        calls.append(q)
        page = [r for r in rows if int(q["startTime"]) <= r[0] <= int(q["endTime"])]
        return 200, {}, json.dumps(page[: int(q["limit"])]).encode()
    return transport


def candles(prices, volume=1e9):
    return [Candle(open_time=i * H, open=p, high=p * 1.01, low=p * .99, close=p, volume=volume)
            for i, p in enumerate(prices)]


def test_sync_paginates_caches_and_is_incremental():
    rows, calls = [row(i) for i in range(2500)], []
    client, cache = BinanceClient(fake(rows, calls)), CandleCache(":memory:")
    first = sync(client, cache, "BTCUSDT", "1h", 0, 2000 * H)
    assert first.received == 2000 and len(calls) == 2 and not first.gaps
    second = sync(client, cache, "BTCUSDT", "1h", 0, 2500 * H)
    assert second.received == 500 and len(cache.load("BTCUSDT", "1h")) == 2500


def test_sync_rejects_bad_rows_skips_open_candle_and_reports_gaps():
    bad = [1 * H, "100", "90", "99", "100", "1"]  # máxima menor que abertura
    rows = [row(0), bad, row(2), row(2), row(5), row(6)]
    result = sync(BinanceClient(fake(rows, [])), CandleCache(":memory:"), "BTCUSDT", "1h",
                  0, 6 * H + 1)
    assert (result.received, result.rejected, result.duplicates) == (3, 1, 1)
    assert result.gaps == ((H, H), (3 * H, 4 * H))


def test_retries_then_fails_and_does_not_insist_on_ban():
    waits = []
    def down(url, timeout):
        return 429, {"retry-after": "7"}, b""
    with pytest.raises(MarketDataError, match="indisponível"):
        BinanceClient(down, sleep=waits.append).price("BTCUSDT")
    assert waits == [7.0] * 4
    calls = []
    def banned(url, timeout):
        calls.append(1)
        return 418, {}, b""
    with pytest.raises(MarketDataError, match="418"):
        BinanceClient(banned, sleep=waits.append).price("BTCUSDT")
    assert len(calls) == 1


def test_orders_execute_on_next_open_not_current_close():
    data = candles([100, 100, 200, 200])
    seen = []
    def strategy(history, holding):
        seen.append(len(history))
        return history[-1].close > 150
    result = run_backtest(data, strategy, "1h", costs=Costs(0, 0, 0, 1, 1))
    assert seen == [1, 2, 3]            # nunca vê o futuro
    assert result.equity[-1] == 10_000  # comprou a 200, não a 100
    with pytest.raises(ValueError):
        Costs(latency_bars=0)


def test_future_prices_do_not_change_past_equity():
    base = [100 + (i % 17) for i in range(200)]
    changed = base[:150] + [500] * 50
    a = run_backtest(candles(base), sma_cross(5, 20), "1h").equity[:150]
    b = run_backtest(candles(changed), sma_cross(5, 20), "1h").equity[:150]
    assert a == b


def test_costs_liquidity_and_metrics():
    data = candles([100] * 50)
    free = run_backtest(data, buy_and_hold(), "1h", costs=Costs(0, 0, 0))
    paid = run_backtest(data, buy_and_hold(), "1h")
    assert free.metrics["return_pct"] == 0 and paid.metrics["return_pct"] < 0
    assert paid.metrics["buy_hold_return_pct"] < 0
    thin = run_backtest(candles([100] * 50, volume=10), buy_and_hold(), "1h")
    assert thin.open_position == pytest.approx(0.1)  # 1% do volume


def test_walk_forward_chooses_parameters_from_train_only():
    data = candles([100 + i % 23 for i in range(400)])
    grid = [{"fast": 3, "slow": 10}, {"fast": 5, "slow": 20}]
    folds = walk_forward(data, sma_cross, grid, "1h", train=200, test=50)
    altered = data[:250] + candles([999] * 400)[250:]
    again = walk_forward(altered, sma_cross, grid, "1h", train=200, test=50)
    assert len(folds) == 4 and folds[0]["params"] == again[0]["params"]


def test_monte_carlo_is_reproducible_and_bounded():
    returns = [2, -1, 3, -2, 1, -1, 2, -3, 1, 1, -1, 2]
    a = monte_carlo(returns, simulations=10_000, seed=4)
    assert a == monte_carlo(returns, simulations=10_000, seed=4)
    assert 0 <= a["probability_of_loss"] <= 1
    assert monte_carlo(returns, extra_cost_pct=1)["probability_of_loss"] > a["probability_of_loss"]
    with pytest.raises(ValueError):
        monte_carlo(returns, simulations=10_001)
    with pytest.raises(ValueError):
        monte_carlo([1, 2])
