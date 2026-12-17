"""Testes com resultados matemáticos conhecidos."""
from __future__ import annotations

import numpy as np

from agent_evaluator import compute_redundancy, evaluate_agent, leave_one_out


def test_perfect_agent():
    """Agente que acerta tudo: precisão=1, recall=1, F1=1."""
    sig = np.array([1, 1, -1, -1, 0])
    ret = np.array([0.01, 0.02, -0.01, -0.02, 0.0])
    r = evaluate_agent(sig, ret)
    assert r.accuracy == 1.0
    assert r.precision == 1.0
    assert r.recall == 1.0
    assert r.f1 == 1.0


def test_always_wrong():
    """Agente que erra tudo: precisão=0."""
    sig = np.array([1, 1, 1, 1])
    ret = np.array([-0.01, -0.02, -0.01, -0.02])
    r = evaluate_agent(sig, ret)
    assert r.precision == 0.0
    assert r.f1 == 0.0


def test_always_wait():
    """Agente que sempre espera: cobertura=0."""
    sig = np.zeros(5)
    ret = np.array([0.01, -0.01, 0.02, -0.02, 0.0])
    r = evaluate_agent(sig, ret)
    assert r.coverage == 0.0


def test_false_positive_on_negative_market():
    """Compra em mercado negativo: falso positivo."""
    sig = np.array([1, 1, 1])
    ret = np.array([-0.01, -0.02, -0.03])
    r = evaluate_agent(sig, ret)
    assert r.confusion["1"]["fp"] == 3
    assert r.precision == 0.0


def test_redundancy_identical():
    """Sinais idênticos: redundância=1."""
    a = np.array([1, -1, 1, -1])
    b = np.array([1, -1, 1, -1])
    assert compute_redundancy(a, b) == 1.0


def test_redundancy_opposite():
    """Sinais opostos: redundância=-1."""
    a = np.array([1, -1, 1, -1])
    b = np.array([-1, 1, -1, 1])
    assert abs(compute_redundancy(a, b) - (-1.0)) < 1e-9


def test_leave_one_out_marginal():
    """Contribuição marginal calculada."""
    signals = {
        "good": np.array([1, 1, 1, 1]),
        "bad": np.array([-1, -1, -1, -1]),
    }
    ret = np.array([0.01, 0.01, 0.01, 0.01])
    results = leave_one_out(signals, ret)
    assert "good" in results
    assert "marginal" in results["good"]
