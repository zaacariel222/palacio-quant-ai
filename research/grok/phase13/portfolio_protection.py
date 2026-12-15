"""Mecanismos de proteção patrimonial.

Cada função pode ser testada isoladamente.
"""
from __future__ import annotations

import numpy as np


def volatility_target(
    signals: np.ndarray,
    returns: np.ndarray,
    target_vol: float = 0.15,
    lookback: int = 20,
) -> np.ndarray:
    """Escala posição para volatilidade alvo."""
    n = len(signals)
    scaled = np.zeros(n)
    for i in range(lookback, n):
        realized = returns[i - lookback : i].std() * np.sqrt(365)
        if realized > 0:
            scale = min(1.0, target_vol / realized)
            scaled[i] = signals[i] * scale
    return scaled


def max_exposure(signals: np.ndarray, max_pct: float = 0.5) -> np.ndarray:
    """Limita exposição máxima."""
    return np.clip(signals, -max_pct, max_pct)


def reduce_turnover(signals: np.ndarray, min_hold: int = 5) -> np.ndarray:
    """Força posição mínima para reduzir giro."""
    n = len(signals)
    out = signals.copy()
    last_change = 0
    for i in range(1, n):
        if out[i] != out[i - 1]:
            if i - last_change < min_hold:
                out[i] = out[i - 1]
            else:
                last_change = i
    return out
