"""Ajustes Newey-West (HAC) e Lo (2002) para o Deflated Sharpe Ratio.

Corrige o viés de autocorrelação serial nos retornos que pode inflar o Sharpe clássico
e, consequentemente, o DSR/PSR.

Métodos:
1. Newey-West (Bartlett kernel): estimador HAC da variância de longo prazo.
2. Lo (2002): fator η(q) para agregação temporal com autocorrelação.

Unidades e horizontes:
- Sharpes reportados são no horizonte da série de entrada (per-period), salvo indicação explícita de agregação (q).
- Ω = variância de longo prazo por observação (mesma unidade de Var(r_t)).
- Var(μ̂) = Ω / T (variância da média amostral).
- T_eff = Var_amostral(r) / Ω. Pode exceder T sob autocorrelação negativa forte
  (quando a variância de longo prazo é menor que a variância contemporânea).

Referências:
- Newey, W. & West, K. (1987). A simple, positive semi-definite HAC estimator.
- Lo, A. (2002). The Statistics of Sharpe Ratios. Financial Analysts Journal.
- Ledoit, O. & Wolf, M. (2008). Robust performance hypothesis testing with the Sharpe ratio.
- Bailey, D. H. & López de Prado, M. (2014). The Deflated Sharpe Ratio.

AVISO: A combinação SR_HAC + T_eff no DSR é experimental. Não há calibração
demonstrada da taxa de falsos positivos sob a hipótese nula para essa combinação.
Por padrão ela está desativada. Prefira DSR clássico + análise de sensibilidade
via método delta / HAC sobre os momentos.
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
) -> dict:
    """Componentes da variância HAC (Newey-West / Bartlett).

    Returns:
        dict com:
        - omega: variância de longo prazo por observação (Ω)
        - var_mean: variância da média (Ω / T)
        - var_sample: variância amostral dos retornos (ddof=1)
        - lags: lags utilizados
        - n: tamanho da amostra
    """
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 2:
        return {
            "omega": 0.0,
            "var_mean": 0.0,
            "var_sample": 0.0,
            "lags": 0,
            "n": n,
        }

    if lags is None:
        lags = newey_west_bandwidth(n)
    lags = min(max(lags, 0), n - 1)

    demeaned = x - x.mean()
    gammas = np.empty(lags + 1)
    for k in range(lags + 1):
        gammas[k] = np.dot(demeaned[k:], demeaned[: n - k]) / n

    # Ω (long-run variance per observation)
    omega = gammas[0]
    for k in range(1, lags + 1):
        weight = 1.0 - k / (lags + 1.0)
        omega += 2.0 * weight * gammas[k]

    omega = max(omega, 1e-16)
    var_mean = omega / n
    var_sample = float(x.var(ddof=1))

    return {
        "omega": float(omega),
        "var_mean": float(var_mean),
        "var_sample": var_sample,
        "lags": lags,
        "n": n,
    }


def effective_sample_size(
    returns: Sequence[float],
    lags: int | None = None,
) -> dict:
    """Número efetivo de observações via Newey-West.

    T_eff = var_sample / omega.

    Nota: T_eff pode exceder T quando omega < var_sample, o que ocorre sob
    autocorrelação negativa (retornos que se alternam). Nesse caso o estimador
    clássico é conservador demais.
    """
    components = hac_long_run_variance(returns, lags)
    n = components["n"]
    var_sample = components["var_sample"]
    omega = components["omega"]

    if omega <= 0 or var_sample <= 0:
        n_eff = float(n)
    else:
        n_eff = var_sample / omega
        # Permite T_eff > T sob autocorrelação negativa
        n_eff = float(max(1.0, n_eff))

    return {
        "n": n,
        "n_eff": n_eff,
        "var_sample": var_sample,
        "omega": omega,
        "var_mean": components["var_mean"],
        "lags": components["lags"],
        "t_eff_exceeds_t": n_eff > n,
    }


def hac_adjusted_sharpe(
    returns: Sequence[float],
    lags: int | None = None,
) -> dict:
    """Sharpe ajustado por Newey-West (SR_HAC).

    SR_HAC = μ / sqrt(Var_HAC(μ)) = μ / sqrt(omega / T)

    Unidade: período da série de entrada.
    """
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 2:
        return {"sr_hac": 0.0, "sr_classical": 0.0, "n": n}

    components = hac_long_run_variance(x, lags)
    mean = float(x.mean())
    std_classical = float(x.std(ddof=1))
    sr_classical = mean / std_classical if std_classical > 0 else 0.0

    se_hac = math.sqrt(components["var_mean"]) if components["var_mean"] > 0 else 0.0
    sr_hac = mean / se_hac if se_hac > 0 else 0.0

    return {
        "sr_hac": sr_hac,
        "sr_classical": sr_classical,
        "mean": mean,
        "se_hac": se_hac,
        "omega": components["omega"],
        "var_mean": components["var_mean"],
        "n": n,
        "lags": components["lags"],
        "horizon": "per_period",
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

    Para q=1 retorna sempre 1.0 (sem agregação), independentemente das autocorrelações.

    Args:
        q: Fator de agregação (1 = sem agregação, 12 = mensal→anual, etc.).
        autocorrelations: Lista [ρ_1, ρ_2, ..., ρ_{q-1}].
        rho: Autocorrelação AR(1) de lag 1 (usado se autocorrelations is None).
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

    denominator = math.sqrt(max(q + 2.0 * weighted_sum, 1e-16))
    return q / denominator


def lo_ar1_asymptotic_factor(rho: float) -> float:
    """Fator assintótico de Lo para AR(1) no mesmo horizonte.

    sqrt((1-ρ)/(1+ρ)).

    Este fator NÃO é aplicado por padrão em lo_adjusted_sharpe(q=1).
    Use explicitamente quando desejar a correção assintótica de longo prazo
    sob a hipótese AR(1).
    """
    rho = float(np.clip(rho, -0.99, 0.99))
    return math.sqrt((1.0 - rho) / (1.0 + rho))


def lo_adjusted_sharpe(
    returns: Sequence[float],
    q: int = 1,
    use_ar1: bool = True,
) -> dict:
    """Sharpe ajustado pelo fator η(q) de Lo (2002).

    Para q=1 o Sharpe original é preservado (η(1)=1).
    O fator assintótico AR(1) sqrt((1-ρ)/(1+ρ)) está disponível em
    lo_ar1_asymptotic_factor e NÃO é aplicado automaticamente.

    Args:
        returns: Série de retornos no horizonte base.
        q: Fator de agregação.
        use_ar1: Se True, usa AR(1); se False, usa ACF empírica.
    """
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 2:
        return {
            "eta": 1.0,
            "sr_raw": 0.0,
            "sr_adjusted": 0.0,
            "n": n,
            "q": q,
            "horizon": "per_period" if q == 1 else f"aggregated_q{q}",
        }

    mean = float(x.mean())
    std = float(x.std(ddof=1))
    sr_raw = mean / std if std > 0 else 0.0

    if use_ar1 and n >= 3:
        rho = float(np.corrcoef(x[:-1], x[1:])[0, 1])
        rho = float(np.clip(rho, -0.99, 0.99))
        eta = lo_eta_factor(q, rho=rho)
        method = "ar1"
    else:
        acf = sample_autocorrelations(x, max_lag=max(1, q - 1))
        eta = lo_eta_factor(q, autocorrelations=acf)
        rho = float(acf[0]) if len(acf) > 0 else 0.0
        method = "empirical_acf"

    sr_adjusted = sr_raw * eta  # para q=1, eta=1 → preserva o original

    return {
        "eta": eta,
        "rho": rho,
        "sr_raw": sr_raw,
        "sr_adjusted": sr_adjusted,
        "sr_classical_annualized": sr_raw * math.sqrt(q),
        "n": n,
        "q": q,
        "method": method,
        "horizon": "per_period" if q == 1 else f"aggregated_q{q}",
    }


def lo_ar1_correction(returns: Sequence[float]) -> dict:
    """Correção AR(1) explícita (fator assintótico) no mesmo horizonte.

    Aplica sqrt((1-ρ)/(1+ρ)) ao Sharpe período. Diferente de lo_adjusted_sharpe(q=1),
    que preserva o Sharpe original.
    """
    x = np.asarray(returns, dtype=float)
    n = len(x)
    if n < 3:
        return {"rho": 0.0, "factor": 1.0, "sr_raw": 0.0, "sr_corrected": 0.0, "n": n}

    rho = float(np.corrcoef(x[:-1], x[1:])[0, 1])
    rho = float(np.clip(rho, -0.99, 0.99))
    factor = lo_ar1_asymptotic_factor(rho)

    mean = float(x.mean())
    std = float(x.std(ddof=1))
    sr_raw = mean / std if std > 0 else 0.0
    sr_corrected = sr_raw * factor

    return {
        "rho": rho,
        "factor": factor,
        "sr_raw": sr_raw,
        "sr_corrected": sr_corrected,
        "n": n,
        "horizon": "per_period",
    }


def deflated_sharpe_newey_west(
    returns: Sequence[float],
    n_trials: int,
    sr_variance: float,
    skew: float | None = None,
    kurtosis: float | None = None,
    lags: int | None = None,
    use_hac_sr: bool = False,  # desativado por padrão (experimental)
    use_effective_n: bool = False,  # desativado por padrão
) -> dict:
    """DSR com opções Newey-West (experimental).

    Por padrão usa SR clássico e T bruto (equivalente ao DSR clássico).
    As combinações SR_HAC e/ou T_eff são marcadas como experimentais
    e devem ser usadas apenas em análise de sensibilidade.

    O benchmark de seleção (SR0) deve estar na mesma escala do Sharpe observado
    (período da série de entrada).
    """
    x = np.asarray(returns, dtype=float)
    if len(x) < 2:
        raise ValueError("série muito curta")

    components = hac_long_run_variance(x, lags)
    eff = effective_sample_size(x, lags)
    hac_sr = hac_adjusted_sharpe(x, lags)

    if skew is None:
        skew = float(stats.skew(x, bias=False))
    if kurtosis is None:
        kurtosis = float(stats.kurtosis(x, fisher=False, bias=False))

    sr_classical = hac_sr["sr_classical"]
    sr_used = hac_sr["sr_hac"] if use_hac_sr else sr_classical
    n_obs_used = max(2, int(round(eff["n_eff"]))) if use_effective_n else len(x)

    result = deflated_sharpe_ratio(
        sr=sr_used,
        n_obs=n_obs_used,
        n_trials=n_trials,
        sr_variance=sr_variance,
        skew=skew,
        kurtosis=kurtosis,
    )

    experimental = use_hac_sr or use_effective_n
    result.update({
        "n_raw": len(x),
        "n_eff": eff["n_eff"],
        "lags": eff["lags"],
        "sr_classical": sr_classical,
        "sr_hac": hac_sr["sr_hac"],
        "sr_used": sr_used,
        "use_hac_sr": use_hac_sr,
        "use_effective_n": use_effective_n,
        "omega": components["omega"],
        "var_mean": components["var_mean"],
        "method": "newey_west_experimental" if experimental else "classical",
        "experimental": experimental,
        "horizon": "per_period",
        "note": (
            "Combinação SR_HAC + T_eff é experimental. "
            "Sem calibração demonstrada de taxa de falsos positivos. "
            "Benchmark SR0 deve estar na mesma escala do SR observado."
            if experimental
            else "DSR clássico (SR período + T bruto)."
        ),
    })
    return result


def compare_dsr_adjustments(
    returns: Sequence[float],
    n_trials: int,
    sr_variance: float,
    lags: int | None = None,
    q: int = 1,
) -> dict:
    """Compara DSR clássico, Lo η(q) e Newey-West experimental."""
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
    nw_exp = deflated_sharpe_newey_west(
        returns, n_trials, sr_variance, lags=lags, use_hac_sr=True, use_effective_n=True
    )

    return {
        "classical": classical,
        "lo": lo,
        "newey_west_experimental": nw_exp,
        "recommendation": (
            "Prefira DSR clássico. Use Lo η(q) para correção de anualização. "
            "Newey-West (SR_HAC + T_eff) é experimental e deve ser usado apenas "
            "em análise de sensibilidade."
        ),
    }
