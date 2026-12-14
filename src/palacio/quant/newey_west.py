"""Ajustes de autocorrelação para o Deflated Sharpe Ratio.

Dois métodos complementares:
1. Correção de Lo (2002) — ajusta o Sharpe point estimate para AR(1).
2. Newey-West (HAC) — estima a variância de longo prazo da média e
   deriva um número efetivo de observações para o PSR/DSR.

Referências:
- Lo, A. (2002). The Statistics of Sharpe Ratios. FAJ.
- Newey, W. & West, K. (1987). A Simple, Positive Semi-definite HAC estimator.
- Ledoit & Wolf (2008). Robust performance hypothesis testing with the Sharpe ratio.
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np
from numpy.typing import NDArray


def newey_west_bandwidth(n: int) -> int:
    """Bandwidth heurístico de Newey-West: floor(4*(n/100)^(2/9))."""
    if n < 2:
        return 1
    return max(1, int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0))))


def hac_variance_mean(returns: Sequence[float], lags: int | None = None) -> tuple[float, int]:
    """Variância Newey-West (Bartlett) da média amostral.

    Returns:
        (var_mean, lags_used)
    """
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 2:
        return 0.0, 0
    if lags is None:
        lags = newey_west_bandwidth(n)
    lags = min(lags, n - 1)

    demeaned = x - x.mean()
    # Autocovariâncias
    gammas = np.empty(lags + 1)
    for k in range(lags + 1):
        gammas[k] = np.dot(demeaned[k:], demeaned[: n - k]) / n

    # Bartlett weights
    lrv = gammas[0]
    for k in range(1, lags + 1):
        weight = 1.0 - k / (lags + 1.0)
        lrv += 2.0 * weight * gammas[k]

    var_mean = max(lrv / n, 0.0)
    return float(var_mean), lags


def effective_sample_size(returns: Sequence[float], lags: int | None = None) -> dict:
    """Número efetivo de observações via Newey-West.

    T_eff = σ² / var_NW  (onde σ² é a variância amostral clássica).
    """
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 2:
        return {"n": n, "n_eff": float(n), "var_classical": 0.0, "var_nw": 0.0, "lags": 0}

    var_classical = float(x.var(ddof=1))
    var_nw, lags_used = hac_variance_mean(x, lags)
    # var_nw é a variância da média; a variância de longo prazo por observação é n * var_nw
    lrv_per_obs = n * var_nw
    n_eff = var_classical / lrv_per_obs if lrv_per_obs > 0 else float(n)
    n_eff = max(1.0, min(n_eff, float(n)))  # não pode exceder n

    return {
        "n": n,
        "n_eff": n_eff,
        "var_classical": var_classical,
        "var_nw_mean": var_nw,
        "lags": lags_used,
    }


def lo_ar1_correction(returns: Sequence[float]) -> dict:
    """Correção de Lo (2002) para Sharpe sob AR(1).

    SR_corrected = SR * sqrt( (1-ρ) / (1+ρ) )   (para anualização q=1, ou generalizável)
    """
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 3:
        return {"rho": 0.0, "factor": 1.0, "sr_raw": 0.0, "sr_corrected": 0.0}

    # Autocorrelação de lag 1
    x0 = x[:-1]
    x1 = x[1:]
    rho = float(np.corrcoef(x0, x1)[0, 1])
    rho = max(min(rho, 0.99), -0.99)

    mean = x.mean()
    std = x.std(ddof=1)
    sr_raw = mean / std if std > 0 else 0.0
    factor = math.sqrt((1 - rho) / (1 + rho))
    sr_corrected = sr_raw * factor

    return {
        "rho": rho,
        "factor": factor,
        "sr_raw": sr_raw,
        "sr_corrected": sr_corrected,
        "n": n,
    }


def deflated_sharpe_newey_west(
    returns: Sequence[float],
    n_trials: int,
    sr_variance: float,
    skew: float | None = None,
    kurtosis: float | None = None,
    lags: int | None = None,
) -> dict:
    """DSR usando número efetivo de observações via Newey-West.

    Usa o DSR clássico, mas substitui T por T_eff estimado pelo HAC.
    """
    from palacio.quant.deflated_sharpe import deflated_sharpe_from_returns

    eff = effective_sample_size(returns, lags)
    # Recalcula o DSR com n_obs = n_eff (arredondado)
    n_eff_int = max(2, int(round(eff["n_eff"])))

    # Para manter a interface, calculamos o SR e momentos manualmente
    # e chamamos a função principal com n_obs ajustado.
    x = np.asarray(returns, dtype=float)
    mean = x.mean()
    std = x.std(ddof=1)
    sr = mean / std if std > 0 else 0.0

    if skew is None:
        from scipy import stats
        skew = float(stats.skew(x, bias=False))
    if kurtosis is None:
        from scipy import stats
        kurtosis = float(stats.kurtosis(x, fisher=False, bias=False))

    from palacio.quant.deflated_sharpe import deflated_sharpe_ratio

    result = deflated_sharpe_ratio(
        sr=sr,
        n_obs=n_eff_int,
        n_trials=n_trials,
        sr_variance=sr_variance,
        skew=skew,
        kurtosis=kurtosis,
    )
    result["n_raw"] = eff["n"]
    result["n_eff"] = eff["n_eff"]
    result["lags"] = eff["lags"]
    result["method"] = "newey_west_effective_n"
    return result
