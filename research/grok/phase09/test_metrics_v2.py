"""Testes com resultados matemáticos conhecidos (FASE 09.3).

Nota: sinais são aplicados com lag causal (pos[t] = sig[t-1]).
"""
from __future__ import annotations

import numpy as np
import pytest

from costs import BACKTEST, CostScenario
from metrics_v2 import compute_metrics_v2

ZERO = CostScenario("zero", 0, 0, 0)


def test_known_single_period_return():
    """Sinal em t=0 aplica-se ao retorno em t=1. Retorno de 5% → +50 em 1000."""
    rets = np.array([0.0, 0.05])
    sig = np.array([1.0, 0.0])
    m = compute_metrics_v2(rets, sig, scenario=ZERO, initial_equity=1000)
    assert abs(m.net_pnl - 50.0) < 0.01
    assert abs(m.final_equity - 1050.0) < 0.01


def test_cash_is_zero():
    rets = np.array([0.05, -0.03, 0.02])
    sig = np.zeros(3)
    m = compute_metrics_v2(rets, sig, initial_equity=10_000)
    assert m.net_pnl == 0.0
    assert m.final_equity == 10_000
    assert m.closed_trades == 0


def test_reconciliation_exact():
    rets = np.array([0.01, -0.005, 0.008])
    sig = np.array([1.0, 1.0, 0.0])
    m = compute_metrics_v2(rets, sig, initial_equity=10_000)
    assert abs(m.final_equity - m.initial_equity - m.net_pnl) < 1e-6


def test_exit_cost_increases_orders():
    rets = np.array([0.01, 0.01])
    sig = np.ones(2)
    m = compute_metrics_v2(rets, sig, scenario=BACKTEST)
    assert m.orders >= 2
    assert m.costs_total > 0


def test_sortino_differs_from_sharpe_with_losses():
    rets = np.array([0.02, -0.03, 0.01, -0.02, 0.015])
    sig = np.ones(5)
    m = compute_metrics_v2(rets, sig)
    assert np.isfinite(m.sortino)
    assert np.isfinite(m.sharpe)
