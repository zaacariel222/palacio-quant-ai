"""Testes unitários das correções de métricas (FASE 09.2)."""
from __future__ import annotations

import numpy as np
import pytest

from costs import BACKTEST, SIMULATOR
from metrics_v2 import compute_metrics_v2


def test_monetary_pnl():
    rets = np.array([0.01, -0.005, 0.02])
    sig = np.array([1.0, 1.0, 0.0])
    m = compute_metrics_v2(rets, sig, initial_equity=10_000)
    assert m.gross_pnl != m.compound_return  # unidades diferentes
    assert abs(m.final_equity - (m.initial_equity + m.net_pnl)) < 1e-6


def test_exit_cost_charged():
    rets = np.array([0.01, 0.01])
    sig = np.array([1.0, 1.0])  # permanece posicionado
    m = compute_metrics_v2(rets, sig, scenario=BACKTEST)
    assert m.costs_total > 0
    assert m.orders >= 2  # entrada + saída forçada


def test_sortino_uses_downside():
    rets = np.array([0.01, -0.02, 0.01, -0.01])
    sig = np.ones(4)
    m = compute_metrics_v2(rets, sig)
    assert np.isfinite(m.sortino)


def test_scenario_difference():
    rets = np.array([0.01, 0.01, 0.01])
    sig = np.ones(3)
    a = compute_metrics_v2(rets, sig, scenario=SIMULATOR)
    b = compute_metrics_v2(rets, sig, scenario=BACKTEST)
    assert b.costs_total >= a.costs_total  # backtest inclui spread


def test_reconciliation():
    rets = np.random.default_rng(0).normal(0, 0.01, 50)
    sig = np.sign(np.random.default_rng(1).normal(0, 1, 50))
    m = compute_metrics_v2(rets, sig, initial_equity=10_000)
    assert abs(m.final_equity - m.initial_equity - m.net_pnl) < 1e-4
