"""Classificador causal de regime.

Usa apenas informações disponíveis até t-1. Não é oracle.
"""
from __future__ import annotations

import numpy as np


def causal_regime(returns: np.ndarray, lookback: int = 20) -> np.ndarray:
    """Retorna regime em {0=trend_up, 1=range, 2=trend_down, 3=high_vol}.

    Causal: usa apenas r[t-lookback:t].
    """
    r = np.asarray(returns, dtype=float)
    n = len(r)
    regime = np.ones(n, dtype=int)  # default range
    for i in range(lookback, n):
        window = r[i - lookback : i]
        mu = window.mean()
        vol = window.std()
        if vol > 0.03:
            regime[i] = 3  # high vol
        elif mu > 0.001:
            regime[i] = 0  # trend up
        elif mu < -0.001:
            regime[i] = 2  # trend down
        else:
            regime[i] = 1  # range
    return regime


def regime_adaptive_signal(returns: np.ndarray, lookback: int = 20) -> np.ndarray:
    """Sinal baseado no regime causal."""
    regime = causal_regime(returns, lookback)
    s = np.zeros(len(returns))
    for i in range(len(returns)):
        if regime[i] == 0:
            s[i] = 1.0
        elif regime[i] == 2:
            s[i] = -1.0
        else:
            s[i] = 0.0
    return s
