"""Testes dos módulos da Fase 13."""
from __future__ import annotations

import numpy as np

from adaptive_selector import adaptive_signal
from agent_evaluator import evaluate_agent, leave_one_out
from portfolio_protection import max_exposure, reduce_turnover, volatility_target
from regime_detector import Regime, detect_regime


def test_regime_detector_causal():
    prices = np.array([100, 101, 102, 103, 104, 105] * 10, dtype=float)
    regimes = detect_regime(prices, lookback=5)
    assert len(regimes) == len(prices)
    assert regimes[-1] == Regime.UPTREND


def test_adaptive_signal_cash_on_downtrend():
    prices = np.array([100, 99, 98, 97, 96, 95] * 10, dtype=float)
    sig = adaptive_signal(prices)
    assert sig.sum() == 0.0


def test_volatility_target_reduces_exposure():
    sig = np.ones(50)
    rets = np.random.default_rng(42).normal(0, 0.05, 50)
    scaled = volatility_target(sig, rets, target_vol=0.10)
    assert np.max(np.abs(scaled)) <= 1.0


def test_max_exposure():
    sig = np.array([1.5, -1.5, 0.3])
    limited = max_exposure(sig, max_pct=0.5)
    assert np.max(np.abs(limited)) <= 0.5


def test_reduce_turnover():
    sig = np.array([1, 0, 1, 0, 1, 0, 1])
    reduced = reduce_turnover(sig, min_hold=3)
    changes = np.sum(np.abs(np.diff(reduced)) > 0)
    assert changes < np.sum(np.abs(np.diff(sig)) > 0)


def test_agent_evaluator():
    sig = np.array([1, 1, -1, -1, 1])
    ret = np.array([0.01, 0.02, -0.01, -0.02, 0.01])
    r = evaluate_agent(sig, ret)
    assert r.accuracy == 1.0


def test_leave_one_out():
    signals = {
        "a": np.array([1, 1, 1, 1]),
        "b": np.array([1, -1, 1, -1]),
    }
    ret = np.array([0.01, 0.01, 0.01, 0.01])
    results = leave_one_out(signals, ret)
    assert "a" in results
    assert "b" in results
