"""Testes do laboratório de arquiteturas."""
from __future__ import annotations

import numpy as np

from architecture_lab import (
    ArchitectureResult,
    check_equivalence,
    compare_architectures,
    evaluate_architecture,
)


def test_evaluate_insufficient_data():
    sig = np.array([1, 1])
    ret = np.array([0.01, 0.02])
    r = evaluate_architecture(sig, ret, name="test")
    assert r.status == "INCONCLUSIVO"


def test_evaluate_valid_data():
    sig = np.ones(50)
    ret = np.random.default_rng(42).normal(0.001, 0.02, 50)
    r = evaluate_architecture(sig, ret, name="test")
    assert r.status == "EVALUATED"
    assert r.return_net is not None


def test_compare_all_rejected():
    results = [
        ArchitectureResult("A", -0.1, -0.2, -0.5, 10, 0.01, "EVALUATED", ""),
        ArchitectureResult("B", -0.05, -0.1, -0.3, 5, 0.005, "EVALUATED", ""),
    ]
    cmp = compare_architectures(results)
    assert cmp["status"] == "TODAS REPROVADAS"
    assert cmp["winner"] is None


def test_compare_inconclusive():
    results = [
        ArchitectureResult("A", None, None, None, None, None, "INCONCLUSIVO", ""),
    ]
    cmp = compare_architectures(results)
    assert cmp["status"] == "INCONCLUSIVO"


def test_equivalence():
    results = [
        ArchitectureResult("A", 0.05, -0.1, 0.5, 10, 0.01, "EVALUATED", ""),
        ArchitectureResult("B", 0.0505, -0.1, 0.5, 10, 0.01, "EVALUATED", ""),
    ]
    eq = check_equivalence(results, tolerance=0.001)
    assert len(eq) == 1
    assert ("A", "B") in eq
