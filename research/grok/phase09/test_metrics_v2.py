"""Testes com resultados matemáticos conhecidos (FASE 09.3)."""
from __future__ import annotations

import numpy as np
import pytest

from costs import BACKTEST
from metrics_v2 import compute_metrics_v2


def test_known_buy_hold_no_cost():
    """Retorno composto conhecido: +10% em 2 períodos, sem custo."""
    rets = np.array([0.05, 0.047619])  # (1.05 * 1.047619) - 1 = 0.10
    sig = np.ones(2)
    # Sem custo para isolar o cálculo
    from costs import CostScenario
    zero = CostScenario("zero", 0, 0, 0)
    m = compute_metrics_v2(rets, sig, scenario=zero, initial_equity=1000)
    assert abs(m.compound_return - 0.10) < 0.01
    assert abs(m.final_equity - 1100) < 10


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


def test_sortino_finite_with_losses():
    rets = np.array([0.02, -0.03, 0.01, -0.02])
    sig = np.ones(4)
    m = compute_metrics_v2(rets, sig)
    assert np.isfinite(m.sortino)
    assert m.sortino != m.sharpe or m.sortino == 0
