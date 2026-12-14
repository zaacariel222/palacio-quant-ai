"""Seletor adaptativo experimental.

Usa apenas informação até t-1. Pode permanecer em caixa.
Não é oracle. Não usa informação futura.
"""
from __future__ import annotations

import numpy as np


def causal_features(prices: np.ndarray, lookback: int = 20) -> dict:
    """Features causais até t-1."""
    n = len(prices)
    rets = np.diff(prices) / prices[:-1]
    vol = np.zeros(n - 1)
    trend = np.zeros(n - 1)
    for i in range(lookback, n - 1):
        w = rets[i - lookback : i]
        vol[i] = w.std()
        trend[i] = w.mean()
    return {"vol": vol, "trend": trend, "rets": rets}


def adaptive_signal(prices: np.ndarray, vol_thresh: float = 0.02, trend_thresh: float = 0.001) -> np.ndarray:
    """Sinal adaptativo: opera apenas em tendência com vol controlada.

    Permanece em caixa se:
    - Volatilidade alta (> vol_thresh)
    - Sem tendência clara (|trend| < trend_thresh)
    """
    feat = causal_features(prices)
    n = len(feat["rets"])
    s = np.zeros(n)
    for i in range(20, n):
        if feat["vol"][i] > vol_thresh:
            s[i] = 0.0  # caixa: vol alta
        elif feat["trend"][i] > trend_thresh:
            s[i] = 1.0  # long: tendência de alta
        elif feat["trend"][i] < -trend_thresh:
            s[i] = 0.0  # caixa: tendência de baixa (spot-only)
        else:
            s[i] = 0.0  # caixa: sem tendência
    return s
