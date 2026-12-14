"""Ajustes Newey-West (HAC) e Lo (AR(1)) para o Deflated Sharpe Ratio.

Corrige o viés de autocorrelação serial nos retornos que infla o Sharpe clássico
e, consequentemente, o DSR/PSR. Dois métodos complementares:

1. Newey-West (Bartlett kernel): estimador HAC da variância de longo prazo da média.
2. Correção de Lo (2002): ajuste analítico para AR(1).

Referências:
- Newey, W. & West, K. (1987). A simple, positive semi-definite, heteroskedasticity
  and autocorrelation consistent covariance matrix.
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
        Onde lrv_of_mean é a estimativa HAC de Var(\mû).
    """
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 2:
        return 0.0, 0

    if lags is None:
        lags = newey_west_bandwidth(n)
    lags = min(max(lags, 0), n - 1)

    demeaned = x - x.mean()
    # Autocovariâncias amostrais (divisor n)
    gammas = np.empty(lags + 1)
    for k in range(lags + 1):
        gammas[k] = np.dot(demeaned[k:], demeaned[: n - k]) / n

    # Kernel de Bartlett
    lrv = gammas[0]
    for k in range(1, lags + 1):
        weight = 1.0 - k / (lags + 1.0)
        lrv += 2.0 * weight * gammas[k]

    # Garante positividade numérica
    lrv = max(lrv, 1e-16)
    var_mean = lrv / n
    return float(var_mean), lags


def effective_sample_size(
    returns: Sequence[float],
    lags: int | None = None,
) -> dict:
    """Número efetivo de observações via Newey-West.

    T_eff = σ²_clássica / lrv_por_obs
    Onde lrv_por_obs = n * Var_HAC(μ̂).
    """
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
    """Sharpe ajustado por Newey-West.

    SR_HAC = μ / sqrt(Var_HAC(μ))
    Equivalente a usar o desvio-padrão de longo prazo da média.
    """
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


def lo_ar1_correction(returns: Sequence[float]) -> dict:
    """Correção de Lo (2002) para autocorrelação AR(1).

    SR_corr = SR * sqrt((1-ρ)/(1+ρ))
    """
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 3:
        return {"rho": 0.0, "factor": 1.0, "sr_raw": 0.0, "sr_corrected": 0.0, "n": n}

    rho = float(np.corrcoef(x[:-1], x[1:])[0, 1])
    rho = max(min(rho, 0.99), -0.99)

    mean = float(x.mean())
    std = float(x.std(ddof=1))
    sr_raw = mean / std if std > 0 else 0.0
    factor = math.sqrt((1.0 - rho) / (1.0 + rho))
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
    use_hac_sr: bool = True,
) -> dict:
    """DSR com ajuste Newey-West.

    Por padrão:
    - Usa o SR_HAC (em vez do SR clássico) como SR observado.
    - Substitui T por T_eff no cálculo do PSR/DSR.

    Args:
        returns: Série de retornos do trial selecionado.
        n_trials: Número de trials independentes.
        sr_variance: Variância dos Sharpes dos trials (período).
        skew, kurtosis: Se None, estimados da série.
        lags: Bandwidth; None = automático.
        use_hac_sr: Se True, usa SR_HAC; se False, usa SR clássico com T_eff.
    """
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
) -> dict:
    """Compara DSR clássico, Lo AR(1) e Newey-West."""
    from palacio.quant.deflated_sharpe import deflated_sharpe_from_returns

    # Clássico (usa SR clássico e T bruto)
    classical = deflated_sharpe_from_returns(
        returns,
        trial_sharpes=[0.0] * n_trials,  # placeholder; sr_variance é passado separado
    )
    # Override com os parâmetros corretos
    classical = deflated_sharpe_ratio(
        sr=classical["sr_observed"],
        n_obs=len(returns),
        n_trials=n_trials,
        sr_variance=sr_variance,
        skew=classical.get("estimated_skew", 0.0),
        kurtosis=classical.get("estimated_kurtosis", 3.0),
    )

    lo = lo_ar1_correction(returns)
    nw = deflated_sharpe_newey_west(returns, n_trials, sr_variance, lags=lags)

    return {
        "classical": classical,
        "lo_ar1": lo,
        "newey_west": nw,
        "recommendation": (
            "Use Newey-West quando a estrutura de dependência for desconhecida ou complexa. "
            "Use Lo quando a autocorrelação for predominantemente de lag 1."
        ),
    }
