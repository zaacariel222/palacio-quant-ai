"""Deflated Sharpe Ratio (Bailey & López de Prado, 2014).

Corrige o Sharpe Ratio pelo número de trials, não-normalidade e tamanho da amostra.
DSR é a probabilidade de que o Sharpe verdadeiro seja maior que o máximo esperado
por sorte (null de zero skill).

Referência:
Bailey, D. H. & López de Prado, M. (2014). The Deflated Sharpe Ratio.
Journal of Portfolio Management, 40(5), 94–107.
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np
from scipy import stats

EULER_GAMMA = 0.5772156649015329


def expected_max_sharpe(n_trials: int, sr_variance: float) -> float:
    """Sharpe máximo esperado sob a hipótese nula de zero skill.

    Args:
        n_trials: Número de trials independentes.
        sr_variance: Variância dos Sharpes dos trials (período, não anualizado).

    Returns:
        SR0 (período).
    """
    if n_trials < 2 or sr_variance <= 0:
        return 0.0
    z1 = stats.norm.ppf(1 - 1.0 / n_trials)
    z2 = stats.norm.ppf(1 - 1.0 / (n_trials * math.e))
    return math.sqrt(sr_variance) * ((1 - EULER_GAMMA) * z1 + EULER_GAMMA * z2)


def probabilistic_sharpe_ratio(
    sr: float,
    sr_benchmark: float,
    n_obs: int,
    skew: float = 0.0,
    kurtosis: float = 3.0,
) -> float:
    """Probabilistic Sharpe Ratio: P(true SR > sr_benchmark).

    Args:
        sr: Sharpe observado (período).
        sr_benchmark: Benchmark (normalmente SR0).
        n_obs: Número de observações (T).
        skew: Assimetria da série de retornos.
        kurtosis: Curtose de Pearson (3 = normal).

    Returns:
        Probabilidade em [0, 1].
    """
    if n_obs < 2:
        return 0.0
    variance_term = 1 - skew * sr + ((kurtosis - 1) / 4.0) * sr * sr
    if variance_term <= 0:
        return 0.0
    z = (sr - sr_benchmark) * math.sqrt(n_obs - 1) / math.sqrt(variance_term)
    return float(stats.norm.cdf(z))


def deflated_sharpe_ratio(
    sr: float,
    n_obs: int,
    n_trials: int,
    sr_variance: float,
    skew: float = 0.0,
    kurtosis: float = 3.0,
) -> dict:
    """Calcula o Deflated Sharpe Ratio.

    Args:
        sr: Sharpe observado do melhor trial (período, NÃO anualizado).
        n_obs: Número de observações de retorno.
        n_trials: Número de trials independentes testados.
        sr_variance: Variância dos Sharpes entre trials (período).
        skew: Assimetria dos retornos.
        kurtosis: Curtose de Pearson (3 = normal).

    Returns:
        Dicionário com dsr, sr0, psr_zero e metadados.
    """
    sr0 = expected_max_sharpe(n_trials, sr_variance)
    dsr = probabilistic_sharpe_ratio(sr, sr0, n_obs, skew, kurtosis)
    psr_zero = probabilistic_sharpe_ratio(sr, 0.0, n_obs, skew, kurtosis)
    return {
        "dsr": dsr,
        "sr0": sr0,
        "psr_vs_zero": psr_zero,
        "n_trials": n_trials,
        "n_obs": n_obs,
        "sr_observed": sr,
    }


def deflated_sharpe_from_returns(
    returns: Sequence[float],
    trial_sharpes: Sequence[float],
    skew: float | None = None,
    kurtosis: float | None = None,
) -> dict:
    """Calcula DSR a partir da série de retornos e dos Sharpes dos trials.

    Args:
        returns: Série de retornos do trial selecionado (período).
        trial_sharpes: Lista de Sharpes (período) de todos os trials.
        skew / kurtosis: Se None, são estimados da série.

    Returns:
        Resultado de deflated_sharpe_ratio + estatísticas.
    """
    arr = np.asarray(returns, dtype=float)
    trials = np.asarray(trial_sharpes, dtype=float)
    if len(arr) < 2 or len(trials) < 2:
        raise ValueError("dados insuficientes")

    mean = arr.mean()
    std = arr.std(ddof=1)
    sr = mean / std if std > 0 else 0.0
    sr_var = float(trials.var(ddof=1))

    if skew is None:
        skew = float(stats.skew(arr, bias=False))
    if kurtosis is None:
        kurtosis = float(stats.kurtosis(arr, fisher=False, bias=False))  # Pearson

    result = deflated_sharpe_ratio(
        sr=sr,
        n_obs=len(arr),
        n_trials=len(trials),
        sr_variance=sr_var,
        skew=skew,
        kurtosis=kurtosis,
    )
    result["estimated_skew"] = skew
    result["estimated_kurtosis"] = kurtosis
    result["sr_variance"] = sr_var
    return result
