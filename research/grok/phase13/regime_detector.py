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
    vol_multiplier: float = 2.0,
) -> list[Regime]:
    """Classifica regime em cada ponto usando apenas dados passados."""
    n = len(prices)
    rets = np.diff(prices) / prices[:-1]
    regimes = [Regime.RANGE] * n

    for i in range(lookback + 1, n):
        w = rets[max(0, i - lookback - 1) : i - 1]
        if len(w) < 2:
            continue
        trend = w.mean()
        vol = w.std()
        # Vol histórica até t-1
        hist = rets[: i - 1]
        hist_vol = hist.std() if len(hist) > 1 else vol

        if vol > hist_vol * vol_multiplier:
            regimes[i] = Regime.HIGH_VOL
        elif trend > 0.0005:
            regimes[i] = Regime.UPTREND
        elif trend < -0.0005:
            regimes[i] = Regime.DOWNTREND
        else:
            regimes[i] = Regime.RANGE

        if volumes is not None and i > lookback:
            vol_avg = volumes[max(0, i - lookback) : i].mean()
            if volumes[i] < vol_avg * 0.5:
                regimes[i] = Regime.LOW_LIQUIDITY

    return regimes
