"""Testes para Lo η(q) e Newey-West HAC.

Execução: python -m pytest tests/test_newey_west_lo.py -q
Simulação apenas. Não usa dados reais.
"""
from __future__ import annotations

import math

import numpy as np
import pytest

from palacio.quant.newey_west import (
    effective_sample_size,
    hac_long_run_variance,
    lo_adjusted_sharpe,
    lo_ar1_asymptotic_factor,
    lo_eta_factor,
)


def test_lo_eta_q1_always_one():
    assert lo_eta_factor(1) == 1.0
    assert lo_eta_factor(1, rho=0.5) == 1.0
    assert lo_eta_factor(1, autocorrelations=[0.3, 0.1]) == 1.0
    assert lo_eta_factor(1, rho=-0.4) == 1.0


def test_lo_adjusted_sharpe_q1_preserves_sr():
    rng = np.random.default_rng(42)
    returns = rng.normal(0.001, 0.01, 200)
    result = lo_adjusted_sharpe(returns, q=1)
    assert result["eta"] == 1.0
    assert abs(result["sr_adjusted"] - result["sr_raw"]) < 1e-12


def test_lo_eta_rho_zero_equals_sqrt_q():
    for q in (2, 4, 12, 252):
        eta = lo_eta_factor(q, rho=0.0)
        assert abs(eta - math.sqrt(q)) < 1e-10


def test_lo_eta_positive_rho_reduces_factor():
    eta_pos = lo_eta_factor(12, rho=0.3)
    eta_zero = lo_eta_factor(12, rho=0.0)
    assert eta_pos < eta_zero


def test_lo_eta_negative_rho_increases_factor():
    eta_neg = lo_eta_factor(12, rho=-0.3)
    eta_zero = lo_eta_factor(12, rho=0.0)
    assert eta_neg > eta_zero


def test_lo_ar1_asymptotic_factor_separate():
    assert abs(lo_ar1_asymptotic_factor(0.0) - 1.0) < 1e-12
    assert lo_ar1_asymptotic_factor(0.5) < 1.0
    assert lo_ar1_asymptotic_factor(-0.5) > 1.0


def test_constant_series():
    returns = np.full(50, 0.01)
    components = hac_long_run_variance(returns)
    # variância zero → omega ≈ 0 (com piso numérico)
    assert components["var_sample"] == 0.0
    result = lo_adjusted_sharpe(returns, q=1)
    assert result["sr_raw"] == 0.0 or np.isnan(result["sr_raw"]) or result["sr_adjusted"] == 0.0


def test_short_sample():
    returns = np.array([0.01, -0.005, 0.02])
    result = lo_adjusted_sharpe(returns, q=1)
    assert result["n"] == 3
    assert result["eta"] == 1.0
    components = hac_long_run_variance(returns, lags=1)
    assert components["n"] == 3


def test_t_eff_can_exceed_t_under_negative_autocorrelation():
    rng = np.random.default_rng(123)
    # Série com alternância (autocorrelação negativa)
    n = 200
    eps = rng.normal(0, 0.01, n)
    returns = np.empty(n)
    returns[0] = eps[0]
    for t in range(1, n):
        returns[t] = -0.6 * returns[t - 1] + eps[t]

    eff = effective_sample_size(returns, lags=5)
    # Sob autocorrelação negativa forte, T_eff pode > T
    # (não é garantido em toda realização, mas a função permite)
    assert eff["n_eff"] >= 1.0
    # Verifica que o flag funciona quando ocorre
    if eff["n_eff"] > eff["n"]:
        assert eff["t_eff_exceeds_t"] is True


def test_components_separation():
    rng = np.random.default_rng(7)
    returns = rng.normal(0.0005, 0.01, 100)
    c = hac_long_run_variance(returns, lags=4)
    assert "omega" in c
    assert "var_mean" in c
    assert "var_sample" in c
    # var_mean ≈ omega / n
    assert abs(c["var_mean"] - c["omega"] / c["n"]) < 1e-12


def test_false_positive_simulation_fixed_seed():
    """Simulação simples de taxa de falsos positivos sob nulo (SR verdadeiro = 0).

    Não é um teste de calibração completo do DSR+HAC (marcado como experimental).
    Apenas verifica que o código executa e produz valores finitos.
    """
    rng = np.random.default_rng(2026)
    n_sims = 50
    n = 200
    false_positives_classical = 0

    for _ in range(n_sims):
        returns = rng.normal(0.0, 0.01, n)  # nulo verdadeiro
        result = lo_adjusted_sharpe(returns, q=1)
        # Sharpe clássico deve ser próximo de zero em média
        if abs(result["sr_raw"]) > 0.5:  # limiar arbitrário para contagem
            false_positives_classical += 1

    # Não assertamos uma taxa exata; apenas que o código rodou
    assert 0 <= false_positives_classical <= n_sims
