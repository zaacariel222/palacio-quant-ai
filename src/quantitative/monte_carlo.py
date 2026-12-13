"""Simulações Monte Carlo computacionais (agente MULTIVERSE).

Executa simulações reais com NumPy — nunca simula cálculos em texto.
Retorna distribuições, perdas extremas e limitações do modelo.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def monte_carlo_paths(
    close: pd.Series,
    horizon: int = 30,
    n_simulations: int = 10_000,
    seed: int = 42,
) -> dict:
    rets = close.pct_change().dropna().to_numpy(dtype=float)
    if len(rets) < 20:
        return {"error": "histórico insuficiente para Monte Carlo (mínimo 20 retornos)", "n_simulations": 0}
    rng = np.random.default_rng(seed)
    # Bootstrap de retornos históricos (preserva a distribuição empírica).
    sampled = rng.choice(rets, size=(n_simulations, horizon), replace=True)
    final_returns = np.prod(1.0 + sampled, axis=1) - 1.0
    percentiles = {f"p{int(p)}": float(np.percentile(final_returns, p)) for p in (1, 5, 25, 50, 75, 95, 99)}
    return {
        "n_simulations": int(n_simulations),
        "horizon_steps": int(horizon),
        "mean_final_return": float(final_returns.mean()),
        "std_final_return": float(final_returns.std()),
        "prob_positive": float((final_returns > 0).mean()),
        "prob_loss_over_10pct": float((final_returns < -0.10).mean()),
        "worst_final_return": float(final_returns.min()),
        "percentiles": percentiles,
        "model_limitations": [
            "Bootstrap assume retornos independentes e identicamente distribuídos.",
            "Não modela mudanças de regime nem eventos extremos fora do histórico.",
            "Resultados são distribuições de cenários, não previsões.",
        ],
    }
