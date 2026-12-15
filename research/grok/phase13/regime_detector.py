"""Detector causal de regime de mercado.

Usa apenas informação até t-1. Sem look-ahead.
"""
from __future__ import annotations

from enum import Enum

import numpy as np


class Regime(Enum):
    UPTREND = "uptrend"
    DOWNTREND = "downtrend"
    RANGE = "range"
    HIGH_VOL = "high_vol"
    LOW_LIQUIDITY = "low_liquidity"


def detect_regime(
    prices: np.ndarray,
    volumes: np.ndarray | None = None,
    lookback: int = 20,
    vol_percentile: float = 0.8,
) -> list[Regime]:
    """Classifica regime em cada ponto usando apenas dados passados."""
    n = len(prices)
    rets = np.diff(prices) / prices[:-1]
    regimes = [Regime.RANGE] * n

    for i in range(lookback + 1, n):
        w = rets[i - lookback - 1 : i - 1]
        trend = w.mean()
        vol = w.std()
        vol_thresh = np.percentile(rets[: i - 1], vol_percentile * 100) if i > lookback else vol

        if vol > vol_thresh:
            regimes[i] = Regime.HIGH_VOL
        elif trend > 0.001:
            regimes[i] = Regime.UPTREND
        elif trend < -0.001:
            regimes[i] = Regime.DOWNTREND
        else:
            regimes[i] = Regime.RANGE

        if volumes is not None and i > lookback:
            vol_avg = volumes[i - lookback : i].mean()
            if volumes[i] < vol_avg * 0.5:
                regimes[i] = Regime.LOW_LIQUIDITY

    return regimes
