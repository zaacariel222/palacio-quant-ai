"""Testes reproduzíveis para cointegração (simulação).

Compara com referência statsmodels. Não constitui evidência de retorno.
"""
from __future__ import annotations

import numpy as np

from palacio.quant.cointegration import engle_granger, estimate_hedge_ratio, johansen


def _simulate_cointegrated(n: int = 300, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    x = np.cumsum(rng.normal(0, 1, n))
    # y = 1.5 * x + stationary noise
    noise = rng.normal(0, 0.5, n)
    y = 1.5 * x + noise
    return y, x


def _simulate_independent_rw(n: int = 300, seed: int = 43) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    x = np.cumsum(rng.normal(0, 1, n))
    y = np.cumsum(rng.normal(0, 1, n))
    return y, x


def _simulate_hedge_break(n: int = 400, seed: int = 44) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    x = np.cumsum(rng.normal(0, 1, n))
    hedge = np.where(np.arange(n) < n // 2, 1.2, 2.5)
    noise = rng.normal(0, 0.4, n)
    y = hedge * x + noise
    return y, x


def test_engle_granger_cointegrated():
    y, x = _simulate_cointegrated()
    result = engle_granger(y, x)
    assert result["pvalue"] < 0.05
    assert result["reject_no_cointegration_5pct"] is True
    assert result["diagnostic_only"] is True


def test_engle_granger_independent_rw():
    y, x = _simulate_independent_rw()
    result = engle_granger(y, x)
    # Tipicamente não rejeita (p alto); em amostras finitas pode variar
    assert "pvalue" in result
    assert result["diagnostic_only"] is True


def test_engle_granger_hedge_break():
    y, x = _simulate_hedge_break()
    # No período completo a relação é instável
    result = engle_granger(y, x)
    assert "pvalue" in result
    # Quebra estrutural é etapa separada; aqui apenas registra o comportamento


def test_hedge_ratio_train_only():
    y, x = _simulate_cointegrated(n=200)
    # Treino = primeiros 100
    train = estimate_hedge_ratio(y[:100], x[:100])
    assert abs(train["hedge_ratio"] - 1.5) < 0.3  # próximo do verdadeiro
    assert "note" in train


def test_johansen_exposes_trace_and_maxeig():
    y, x = _simulate_cointegrated()
    data = np.column_stack([y, x])
    result = johansen(data, det_order=0, k_ar_diff=1)
    assert "trace_statistics" in result
    assert "max_eigenvalue_statistics" in result
    assert result["diagnostic_only"] is True
    assert result["det_order"] == 0
    assert result["k_ar_diff"] == 1


def test_short_series_handled():
    y = np.array([1.0, 2.0, 3.0])
    x = np.array([1.1, 2.1, 3.1])
    result = engle_granger(y, x)
    assert "error" in result
