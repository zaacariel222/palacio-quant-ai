"""Seletor adaptativo experimental.

Escolhe estratégia com base no regime causal.
Permanece em caixa quando sem edge.
"""
from __future__ import annotations

import numpy as np

from regime_detector import Regime, detect_regime


def adaptive_signal(
    prices: np.ndarray,
    volumes: np.ndarray | None = None,
) -> np.ndarray:
    """Gera sinal adaptativo. Causal. Spot-only."""
    regimes = detect_regime(prices, volumes)
    n = len(prices) - 1
    s = np.zeros(n)

    for i in range(1, n):
        regime = regimes[i]
        if regime == Regime.UPTREND:
            s[i] = 1.0
        elif regime in (Regime.DOWNTREND, Regime.HIGH_VOL, Regime.LOW_LIQUIDITY):
            s[i] = 0.0  # caixa
        else:
            s[i] = 0.0  # range: caixa

    return s
