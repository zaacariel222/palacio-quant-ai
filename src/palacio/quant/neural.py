"""NEURAL: regressão logística de referência (ideia do Muse, corrigida).

Correções: normalização só com o treino (sem vazamento) e previsão feita
para o candle SEGUINTE ao último conhecido.
"""
from typing import Sequence

import numpy as np

from palacio.quant.indicators import rsi

MIN_CANDLES = 150


def logistic_baseline(closes: Sequence[float], train_share: float = 0.7) -> dict:
    if len(closes) < MIN_CANDLES:
        raise ValueError(f"mínimo de {MIN_CANDLES} candles")
    close = np.asarray(closes, dtype=float)
    returns = np.diff(close) / close[:-1]
    rows = []
    for i in range(30, len(close)):  # cada linha usa apenas dados até i
        fast, slow = close[i - 8:i + 1].mean(), close[i - 20:i + 1].mean()
        rows.append((rsi(list(close[i - 29:i + 1])) / 100, (fast - slow) / close[i],
                     returns[i - 1], returns[i - 5:i].sum()))
    features = np.array(rows)
    known, latest = features[:-1], features[-1]
    target = (returns[30:] > 0).astype(float)  # alta do candle i para o i+1
    split = int(len(known) * train_share)
    mean, std = known[:split].mean(axis=0), known[:split].std(axis=0) + 1e-9
    design = lambda x: np.column_stack([np.ones(len(x)), (x - mean) / std])
    x, weights = design(known), np.zeros(features.shape[1] + 1)
    sigmoid = lambda z: 1 / (1 + np.exp(-np.clip(z, -30, 30)))
    for _ in range(300):
        error = sigmoid(x[:split] @ weights) - target[:split]
        weights -= 0.1 * (x[:split].T @ error / split + 0.01 * weights)
    test_prediction = sigmoid(x[split:] @ weights) >= 0.5
    majority = target[:split].mean() >= 0.5
    return {
        "test_accuracy": float((test_prediction == target[split:]).mean()),
        "majority_baseline_accuracy": float((target[split:] == majority).mean()),
        "test_samples": int(len(target) - split),
        "next_up_probability": float(sigmoid(design(latest[None, :]) @ weights)[0]),
    }
