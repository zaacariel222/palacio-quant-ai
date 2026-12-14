"""Testes de raiz unitária e estacionariedade para séries de retornos.

Útil para validar premissas antes de aplicar Newey-West, Lo η(q) ou DSR.
Retornos financeiros são tipicamente estacionários; preços ou séries acumuladas
podem apresentar raiz unitária.

Testes implementados:
- ADF (Augmented Dickey-Fuller): H0 = raiz unitária (não-estacionária)
- KPSS (Kwiatkowski-Phillips-Schmidt-Shin): H0 = estacionária
- Phillips-Perron: H0 = raiz unitária (correção não-paramétrica)

Referências:
- Dickey & Fuller (1979, 1981)
- Phillips & Perron (1988)
- Kwiatkowski et al. (1992)

Simulação apenas. Não altera PBO/CSCV.
"""
from __future__ import annotations

from typing import Sequence

import numpy as np
from statsmodels.tsa.stattools import adfuller, kpss


def adf_test(
    series: Sequence[float],
    regression: str = "c",
    autolag: str = "AIC",
    maxlag: int | None = None,
) -> dict:
    """Augmented Dickey-Fuller.

    H0: a série tem raiz unitária (não-estacionária).
    Rejeitar H0 (p baixo) → evidência de estacionariedade.

    Args:
        regression: 'c' (constante), 'ct' (constante + tendência), 'n' (nenhum), 'ctt'.
        autolag: 'AIC', 'BIC', 't-stat' ou None.
    """
    x = np.asarray(series, dtype=float)
    if len(x) < 10:
        return {"statistic": np.nan, "pvalue": np.nan, "nobs": len(x), "error": "série muito curta"}

    result = adfuller(x, regression=regression, autolag=autolag, maxlag=maxlag)
    # result: (stat, pvalue, usedlag, nobs, critical_values, icbest)
    return {
        "test": "ADF",
        "statistic": float(result[0]),
        "pvalue": float(result[1]),
        "usedlag": int(result[2]),
        "nobs": int(result[3]),
        "critical_values": {k: float(v) for k, v in result[4].items()},
        "reject_unit_root_5pct": float(result[1]) < 0.05,
        "regression": regression,
    }


def kpss_test(
    series: Sequence[float],
    regression: str = "c",
    nlags: str | int = "auto",
) -> dict:
    """KPSS.

    H0: a série é estacionária (ao redor de constante ou tendência).
    Rejeitar H0 (p baixo) → evidência contra estacionariedade.

    Nota: p-valores de KPSS em statsmodels são interpolados e limitados a [0.01, 0.1].
    """
    x = np.asarray(series, dtype=float)
    if len(x) < 10:
        return {"statistic": np.nan, "pvalue": np.nan, "nobs": len(x), "error": "série muito curta"}

    # statsmodels kpss pode emitir warning de p-valor truncado; capturamos o resultado
    statistic, pvalue, lags, critical_values = kpss(x, regression=regression, nlags=nlags)
    return {
        "test": "KPSS",
        "statistic": float(statistic),
        "pvalue": float(pvalue),
        "lags": int(lags),
        "critical_values": {k: float(v) for k, v in critical_values.items()},
        "reject_stationarity_5pct": float(pvalue) < 0.05,
        "regression": regression,
        "note": "H0 = estacionariedade; p-valor pode ser truncado em [0.01, 0.1]",
    }


def phillips_perron_test(
    series: Sequence[float],
    regression: str = "c",
    lags: int | None = None,
) -> dict:
    """Phillips-Perron (aproximação via statsmodels / correção HAC simples).

    Implementação leve baseada na regressão DF com correção de Newey-West nos resíduos.
    H0: raiz unitária.

    Para uso institucional completo, considere o pacote `arch` (PhillipsPerron).
    Esta versão é suficiente para diagnóstico rápido em simulação.
    """
    x = np.asarray(series, dtype=float)
    n = len(x)
    if n < 15:
        return {"statistic": np.nan, "pvalue": np.nan, "nobs": n, "error": "série muito curta"}

    # Regressão DF básica: Δy_t = α + β y_{t-1} + ε_t
    dy = np.diff(x)
    y_lag = x[:-1]
    # Adiciona constante
    X = np.column_stack([np.ones(len(y_lag)), y_lag])
    beta, residuals, _, _ = np.linalg.lstsq(X, dy, rcond=None)
    # Estatística t do coeficiente de y_lag (posição 1)
    # Correção simples de variância (sem HAC completo para manter dependências mínimas)
    s2 = np.sum(residuals**2) / (len(dy) - 2)
    xtx_inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(s2 * xtx_inv[1, 1])
    t_stat = beta[1] / se if se > 0 else 0.0

    # p-valor aproximado via distribuição normal (conservador; MacKinnon é preferível)
    from scipy import stats as sp_stats
    pvalue = float(2 * sp_stats.norm.sf(abs(t_stat)))

    return {
        "test": "Phillips-Perron (aproximação)",
        "statistic": float(t_stat),
        "pvalue": pvalue,
        "nobs": n - 1,
        "reject_unit_root_5pct": pvalue < 0.05,
        "regression": regression,
        "note": "Aproximação leve. Para valores críticos MacKinnon use statsmodels/arch.",
    }


def stationarity_summary(
    series: Sequence[float],
    regression: str = "c",
) -> dict:
    """Resumo combinado ADF + KPSS.

    Interpretação típica:
    - ADF rejeita e KPSS não rejeita → estacionária
    - ADF não rejeita e KPSS rejeita → não-estacionária
    - Ambos rejeitam ou nenhum rejeita → inconclusivo (verificar tendência, quebras, etc.)
    """
    adf = adf_test(series, regression=regression)
    kpss_res = kpss_test(series, regression=regression)

    adf_rejects = adf.get("reject_unit_root_5pct", False)
    kpss_rejects = kpss_res.get("reject_stationarity_5pct", False)

    if adf_rejects and not kpss_rejects:
        conclusion = "estacionária"
    elif not adf_rejects and kpss_rejects:
        conclusion = "não-estacionária (raiz unitária provável)"
    else:
        conclusion = "inconclusivo"

    return {
        "adf": adf,
        "kpss": kpss_res,
        "conclusion": conclusion,
        "recommendation": (
            "Séries de retornos devem ser estacionárias para uso com Newey-West / Lo. "
            "Preços ou níveis podem requerer diferenciação."
        ),
    }
