"""Ajustes Newey-West (HAC) e Lo (2002) para o Deflated Sharpe Ratio.

Corrige o viés de autocorrelação serial nos retornos que infla o Sharpe clássico
e, consequentemente, o DSR/PSR.

Métodos:
1. Newey-West (Bartlett kernel): estimador HAC da variância de longo prazo da média.
2. Lo (2002): fator η(q) completo para agregação temporal com autocorrelação.

Referências:
- Newey, W. & West, K. (1987). A simple, positive semi-definite HAC estimator.
- Lo, A. (2002). The Statistics of Sharpe Ratios. Financial Analysts Journal.
- Ledoit, O. & Wolf, M. (2008). Robust performance hypothesis testing with the Sharpe ratio.
- Bailey, D. H. & López de Prado, M. (2014). The Deflated Sharpe Ratio.
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np
from numpy.typing import NDArray
from scipy import stats

from palacio.quant.deflated_sharpe import deflated_sharpe_ratio


def newey_west_bandwidth(n: int) -> int:
    """Bandwidth automático de Newey-West: floor(4*(n/100)^(2/9))."""
    if n < 2:
        return 1
    return max(1, int(math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0))))


def hac_long_run_variance(
    returns: Sequence[float],
    lags: int | None = None,
) -> tuple[float, int]:
    """Variância de longo prazo (Newey-West / Bartlett) da média amostral.

    Returns:
        (lrv_of_mean, lags_used)
    """
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 2:
        return 0.0, 0

    if lags is None:
        lags = newey_west_bandwidth(n)
    lags = min(max(lags, 0), n - 1)

    demeaned = x - x.mean()
    gammas = np.empty(lags + 1)
    for k in range(lags + 1):
        gammas[k] = np.dot(demeaned[k:], demeaned[: n - k]) / n

    lrv = gammas[0]
    for k in range(1, lags + 1):
        weight = 1.0 - k / (lags + 1.0)
        lrv += 2.0 * weight * gammas[k]

    lrv = max(lrv, 1e-16)
    var_mean = lrv / n
    return float(var_mean), lags


def effective_sample_size(
    returns: Sequence[float],
    lags: int | None = None,
) -> dict:
    """Número efetivo de observações via Newey-West."""
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 2:
        return {
            "n": n,
            "n_eff": float(n),
            "var_classical": 0.0,
            "var_hac_mean": 0.0,
            "lags": 0,
        }

    var_classical = float(x.var(ddof=1))
    var_hac_mean, lags_used = hac_long_run_variance(x, lags)
    lrv_per_obs = n * var_hac_mean

    if lrv_per_obs <= 0 or var_classical <= 0:
        n_eff = float(n)
    else:
        n_eff = var_classical / lrv_per_obs
        n_eff = float(max(1.0, min(n_eff, float(n))))

    return {
        "n": n,
        "n_eff": n_eff,
        "var_classical": var_classical,
        "var_hac_mean": var_hac_mean,
        "lags": lags_used,
    }


def hac_adjusted_sharpe(
    returns: Sequence[float],
    lags: int | None = None,
) -> dict:
    """Sharpe ajustado por Newey-West (SR_HAC)."""
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 2:
        return {"sr_hac": 0.0, "sr_classical": 0.0, "n": n}

    mean = float(x.mean())
    std_classical = float(x.std(ddof=1))
    sr_classical = mean / std_classical if std_classical > 0 else 0.0

    var_hac_mean, lags_used = hac_long_run_variance(x, lags)
    se_hac = math.sqrt(var_hac_mean) if var_hac_mean > 0 else 0.0
    sr_hac = mean / se_hac if se_hac > 0 else 0.0

    return {
        "sr_hac": sr_hac,
        "sr_classical": sr_classical,
        "mean": mean,
        "se_hac": se_hac,
        "n": n,
        "lags": lags_used,
    }


def sample_autocorrelations(returns: Sequence[float], max_lag: int) -> NDArray[np.float64]:
    """Autocorrelações amostrais ρ_1 ... ρ_max_lag."""
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 2 or max_lag < 1:
        return np.array([])

    max_lag = min(max_lag, n - 1)
    demeaned = x - x.mean()
    var = np.dot(demeaned, demeaned) / n
    if var <= 0:
        return np.zeros(max_lag)

    acf = np.empty(max_lag)
    for k in range(1, max_lag + 1):
        acf[k - 1] = np.dot(demeaned[k:], demeaned[:-k]) / (n * var)
    return acf


def lo_eta_factor(
    q: int,
    autocorrelations: Sequence[float] | None = None,
    rho: float | None = None,
) -> float:
    """Fator η(q) de Lo (2002) para agregação temporal.

    η(q) = q / sqrt( q + 2 * Σ_{k=1}^{q-1} (q-k) * ρ_k )

    Args:
        q: Fator de agregação (12 para mensal→anual, 252 para diário→anual).
        autocorrelations: Lista [ρ_1, ρ_2, ..., ρ_{q-1}]. Se None, usa AR(1) com `rho`.
        rho: Autocorrelação AR(1) de lag 1 (usado se autocorrelations is None).

    Returns:
        η(q). Quando todas as autocorrelações são zero, retorna sqrt(q).
    """
    if q < 1:
        raise ValueError("q deve ser >= 1")
    if q == 1:
        return 1.0

    if autocorrelations is not None:
        rhos = np.asarray(autocorrelations, dtype=float)
        if len(rhos) < q - 1:
            rhos = np.pad(rhos, (0, q - 1 - len(rhos)))
        else:
            rhos = rhos[: q - 1]
    elif rho is not None:
        rho = float(np.clip(rho, -0.99, 0.99))
        rhos = np.array([rho**k for k in range(1, q)])
    else:
        rhos = np.zeros(q - 1)

    weighted_sum = 0.0
    for k in range(1, q):
        weighted_sum += (q - k) * rhos[k - 1]

    denominator = math.sqrt(q + 2.0 * weighted_sum)
    if denominator <= 0:
        return math.sqrt(q)
    return q / denominator


def lo_adjusted_sharpe(
    returns: Sequence[float],
    q: int = 1,
    use_ar1: bool = True,
) -> dict:
    """Sharpe ajustado pelo fator η(q) de Lo (2002).

    Args:
        returns: Série de retornos no horizonte base.
        q: Fator de agregação (1 = sem agregação, 12 = mensal→anual, etc.).
        use_ar1: Se True, estima apenas ρ_1 e assume AR(1). Se False, usa ACF empírica.
    """
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 3:
        return {"eta": 1.0, "sr_raw": 0.0, "sr_adjusted": 0.0, "n": n, "q": q}

    mean = float(x.mean())
    std = float(x.std(ddof=1))
    sr_raw = mean / std if std > 0 else 0.0

    if use_ar1:
        rho = float(np.corrcoef(x[:-1], x[1:])[0, 1])
        rho = float(np.clip(rho, -0.99, 0.99))
        eta = lo_eta_factor(q, rho=rho)
        method = "ar1"
    else:
        acf = sample_autocorrelations(x, max_lag=q - 1)
        eta = lo_eta_factor(q, autocorrelations=acf)
        rho = float(acf[0]) if len(acf) > 0 else 0.0
        method = "empirical_acf"

    # Quando q=1, η(1)=1; a correção simplificada sqrt((1-ρ)/(1+ρ)) é aplicada opcionalmente
    if q == 1 and use_ar1:
        simple_factor = math.sqrt((1.0 - rho) / (1.0 + rho))
        sr_adjusted = sr_raw * simple_factor
        eta_reported = simple_factor
    else:
        sr_adjusted = sr_raw * eta
        eta_reported = eta

    return {
        "eta": eta_reported,
        "eta_full": eta,
        "rho": rho,
        "sr_raw": sr_raw,
        "sr_adjusted": sr_adjusted,
        "sr_classical_annualized": sr_raw * math.sqrt(q),
        "n": n,
        "q": q,
        "method": method,
    }


def lo_ar1_correction(returns: Sequence[float]) -> dict:
    """Correção simplificada de Lo para AR(1) no mesmo horizonte (q=1).

    Mantida por compatibilidade. Prefira lo_adjusted_sharpe para o fator completo.
    """
    return lo_adjusted_sharpe(returns, q=1, use_ar1=True)


def deflated_sharpe_newey_west(
    returns: Sequence[float],
    n_trials: int,
    sr_variance: float,
    skew: float | None = None,
    kurtosis: float | None = None,
    lags: int | None = None,
    use_hac_sr: bool = True,
) -> dict:
    """DSR com ajuste Newey-West (SR_HAC + T_eff)."""
    x = np.asarray(returns, dtype=float)
    if len(x) < 2:
        raise ValueError("série muito curta")

    eff = effective_sample_size(x, lags)
    hac_sr = hac_adjusted_sharpe(x, lags)

    if skew is None:
        skew = float(stats.skew(x, bias=False))
    if kurtosis is None:
        kurtosis = float(stats.kurtosis(x, fisher=False, bias=False))

    sr_used = hac_sr["sr_hac"] if use_hac_sr else hac_sr["sr_classical"]
    n_obs_used = max(2, int(round(eff["n_eff"])))

    result = deflated_sharpe_ratio(
        sr=sr_used,
        n_obs=n_obs_used,
        n_trials=n_trials,
        sr_variance=sr_variance,
        skew=skew,
        kurtosis=kurtosis,
    )

    result.update({
        "n_raw": eff["n"],
        "n_eff": eff["n_eff"],
        "lags": eff["lags"],
        "sr_classical": hac_sr["sr_classical"],
        "sr_hac": hac_sr["sr_hac"],
        "sr_used": sr_used,
        "use_hac_sr": use_hac_sr,
        "method": "newey_west_hac",
    })
    return result


def compare_dsr_adjustments(
    returns: Sequence[float],
    n_trials: int,
    sr_variance: float,
    lags: int | None = None,
    q: int = 1,
) -> dict:
    """Compara DSR clássico, Lo η(q) e Newey-West."""
    from palacio.quant.deflated_sharpe import deflated_sharpe_from_returns

    classical = deflated_sharpe_from_returns(
        returns,
        trial_sharpes=[0.0] * n_trials,
    )
    classical = deflated_sharpe_ratio(
        sr=classical["sr_observed"],
        n_obs=len(returns),
        n_trials=n_trials,
        sr_variance=sr_variance,
        skew=classical.get("estimated_skew", 0.0),
        kurtosis=classical.get("estimated_kurtosis", 3.0),
    )

    lo = lo_adjusted_sharpe(returns, q=q, use_ar1=True)
    nw = deflated_sharpe_newey_west(returns, n_trials, sr_variance, lags=lags)

    return {
        "classical": classical,
        "lo": lo,
        "newey_west": nw,
        "recommendation": (
            "Use Newey-West para inferência robusta com estrutura de dependência desconhecida. "
            "Use Lo η(q) quando o objetivo principal for corrigir a anualização sob AR(1)."
        ),
    }
