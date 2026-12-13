import numpy as np
import pandas as pd

from data.market_data import SyntheticMarketData, candles_to_frame
from quantitative.indicators import compute_all, fibonacci_retracement, rsi, sma
from quantitative.monte_carlo import monte_carlo_paths
from quantitative.backtester import ema_crossover_backtest


def frame():
    return candles_to_frame(SyntheticMarketData(seed=3).get_snapshot(n_candles=200))


def test_sma_matches_manual():
    s = pd.Series([1.0, 2.0, 3.0, 4.0])
    assert sma(s, 2).iloc[-1] == 3.5


def test_rsi_bounds():
    values = rsi(frame()["close"]).dropna()
    assert ((values >= 0) & (values <= 100)).all()


def test_compute_all_has_core_indicators():
    out = compute_all(frame())
    for key in ("rsi_14", "macd", "ema_9", "atr_14", "vwap", "adx_14", "support", "resistance"):
        assert key in out


def test_fibonacci_levels():
    fib = fibonacci_retracement(100.0, 0.0)
    assert fib["0.500"] == 50.0


def test_monte_carlo_distribution():
    result = monte_carlo_paths(frame()["close"], n_simulations=2000)
    assert result["n_simulations"] == 2000
    assert 0.0 <= result["prob_positive"] <= 1.0


def test_backtest_runs_with_costs():
    result = ema_crossover_backtest(frame())
    assert "out_of_sample" in result
    assert result["fee_pct"] == 0.1
