"""Testes reproduzíveis para cointegração (simulação).

Compara com referência statsmodels. Não constitui evidência de retorno.
Sementes fixas para reprodutibilidade.
"""
from __future__ import annotations

import numpy as np

from palacio.quant.cointegration import engle_granger, estimate_hedge_ratio, johansen


def _simulate_cointegrated(n: int = 300, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    """DGP cointegrado: y = 1.5 * x + ruído estacionário."""
    rng = np.random.default_rng(seed)
    x = np.cumsum(rng.normal(0, 1, n))
    noise = rng.normal(0, 0.5, n)
    y = 1.5 * x + noise
    return y, x


def _simulate_independent_rw(n: int = 300, seed: int = 43) -> tuple[np.ndarray, np.ndarray]:
    """Dois passeios aleatórios independentes (sem cointegração)."""
    rng = np.random.default_rng(seed)
    x = np.cumsum(rng.normal(0, 1, n))
    y = np.cumsum(rng.normal(0, 1, n))
    return y, x


def _simulate_hedge_break(n: int = 400, seed: int = 44) -> tuple[np.ndarray, np.ndarray]:
    """Quebra no hedge ratio na metade da amostra."""
    rng = np.random.default_rng(seed)
    x = np.cumsum(rng.normal(0, 1, n))
    hedge = np.where(np.arange(n) < n // 2, 1.2, 2.5)
    noise = rng.normal(0, 0.4, n)
    y = hedge * x + noise
    return y, x


def test_engle_granger_cointegrated():
    """Séries cointegradas devem rejeitar H0 a 5%."""
    y, x = _simulate_cointegrated()
    result = engle_granger(y, x)
    assert result["pvalue"] < 0.05, f"p-valor inesperado: {result['pvalue']}"
    assert result["reject_no_cointegration_5pct"] is True
    assert result["diagnostic_only"] is True
    # Valores críticos presentes (referência statsmodels)
    assert "1%" in result["critical_values"]
    assert "5%" in result["critical_values"]


def test_engle_granger_independent_rw():
    """Passeios independentes tipicamente não rejeitam H0."""
    y, x = _simulate_independent_rw()
    result = engle_granger(y, x)
    assert "pvalue" in result
    assert result["diagnostic_only"] is True
    # Não forçamos p > 0.05 porque amostra finita pode variar;
    # o teste registra o comportamento para revisão.


def test_engle_granger_hedge_break():
    """Quebra no hedge ratio: registra comportamento (etapa de quebra é separada)."""
    y, x = _simulate_hedge_break()
    result = engle_granger(y, x)
    assert "pvalue" in result
    assert result["diagnostic_only"] is True
    # Não se afirma rejeição ou não-rejeição como critério de aceite.


def test_hedge_ratio_train_only():
    """Hedge ratio estimado apenas no treino deve aproximar o verdadeiro."""
    y, x = _simulate_cointegrated(n=200)
    train = estimate_hedge_ratio(y[:100], x[:100])
    assert abs(train["hedge_ratio"] - 1.5) < 0.3, f"hedge={train['hedge_ratio']}"
    assert "note" in train


def test_johansen_exposes_trace_and_maxeig():
    """Johansen deve expor trace e max-eigenvalue."""
    y, x = _simulate_cointegrated()
    data = np.column_stack([y, x])
    result = johansen(data, det_order=0, k_ar_diff=1)
    assert "trace_statistics" in result
    assert "max_eigenvalue_statistics" in result
    assert len(result["trace_statistics"]) >= 1
    assert result["diagnostic_only"] is True
    assert result["det_order"] == 0
    assert result["k_ar_diff"] == 1


def test_short_series_handled():
    """Séries curtas devem retornar erro controlado."""
    y = np.array([1.0, 2.0, 3.0])
    x = np.array([1.1, 2.1, 3.1])
    result = engle_granger(y, x)
    assert "error" in result
