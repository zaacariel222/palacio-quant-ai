"""Estatística determinística para o agente EINSTEIN."""
from __future__ import annotations

import numpy as np
import pandas as pd


def returns_stats(close: pd.Series) -> dict[str, float | None]:
    rets = close.pct_change().dropna()
    if len(rets) < 10:
        return {"n": float(len(rets)), "mean": None, "std": None, "skew": None, "kurtosis": None}
    return {
        "n": float(len(rets)),
        "mean": float(rets.mean()),
        "std": float(rets.std()),
        "skew": float(rets.skew()),
        "kurtosis": float(rets.kurtosis()),
        "sharpe_annualized": float(rets.mean() / rets.std() * np.sqrt(252)) if rets.std() > 0 else None,
    }


def correlation(a: pd.Series, b: pd.Series) -> float | None:
    joined = pd.concat([a, b], axis=1).dropna()
    if len(joined) < 10:
        return None
    return float(joined.iloc[:, 0].corr(joined.iloc[:, 1]))


def regime_by_volatility(close: pd.Series, window: int = 20) -> str:
    vol = close.pct_change().rolling(window).std()
    if vol.dropna().empty:
        return "desconhecido"
    current = float(vol.iloc[-1])
    median = float(vol.median())
    if current > median * 1.5:
        return "alta volatilidade"
    if current < median * 0.6:
        return "baixa volatilidade"
    return "volatilidade normal"


def significance_of_mean_return(close: pd.Series) -> dict[str, float | None]:
    """Teste t simples (sem scipy): t = média / (desvio/sqrt(n))."""
    rets = close.pct_change().dropna()
    n = len(rets)
    if n < 10 or rets.std() == 0:
        return {"t_stat": None, "n": float(n)}
    t = float(rets.mean() / (rets.std() / np.sqrt(n)))
    return {"t_stat": t, "n": float(n), "significant_5pct": bool(abs(t) > 1.96)}
