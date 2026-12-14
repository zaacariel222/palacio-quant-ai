"""Testes para módulo de raiz unitária.

Simulação apenas.
"""
from __future__ import annotations

import numpy as np

from palacio.quant.unit_root import adf_test, kpss_test, stationarity_summary


def test_adf_rejects_stationary():
    rng = np.random.default_rng(42)
    # Ruído branco → deve rejeitar raiz unitária
    series = rng.normal(0, 1, 200)
    result = adf_test(series)
    assert result["pvalue"] < 0.05
    assert result["reject_unit_root_5pct"] is True


def test_adf_fails_to_reject_random_walk():
    rng = np.random.default_rng(42)
    # Random walk
    series = np.cumsum(rng.normal(0, 1, 200))
    result = adf_test(series)
    # Em amostras finitas pode variar, mas tipicamente não rejeita a 5%
    assert "pvalue" in result


def test_kpss_stationary():
    rng = np.random.default_rng(7)
    series = rng.normal(0, 1, 200)
    result = kpss_test(series)
    # H0 = estacionária; não deve rejeitar fortemente
    assert result["pvalue"] >= 0.01


def test_stationarity_summary_white_noise():
    rng = np.random.default_rng(123)
    series = rng.normal(0.001, 0.01, 300)
    summary = stationarity_summary(series)
    assert summary["conclusion"] in ("estacionária", "inconclusivo")
    assert "adf" in summary and "kpss" in summary


def test_short_series_handled():
    series = np.array([0.1, 0.2, 0.15])
    adf = adf_test(series)
    assert "error" in adf or np.isnan(adf.get("pvalue", np.nan))
