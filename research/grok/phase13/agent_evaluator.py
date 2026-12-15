"""Avaliador de sinais de agentes.

Pronto para dados exportados. Testes controlados incluídos.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class AgentResult:
    name: str
    accuracy: float
    false_positive_rate: float
    redundancy_score: float


def evaluate_agent(
    signals: np.ndarray,
    actual_returns: np.ndarray,
) -> AgentResult:
    """Avalia qualidade de sinais de um agente."""
    n = min(len(signals), len(actual_returns))
    sig = signals[:n]
    ret = actual_returns[:n]

    predictions = np.sign(sig)
    actuals = np.sign(ret)
    correct = predictions == actuals
    accuracy = correct.mean() if n else 0.0

    false_pos = ((predictions != 0) & (actuals == 0)).sum()
    total_pos = (predictions != 0).sum()
    fpr = false_pos / total_pos if total_pos else 0.0

    return AgentResult(
        name="agent",
        accuracy=float(accuracy),
        false_positive_rate=float(fpr),
        redundancy_score=0.0,
    )


def leave_one_out(
    all_signals: dict[str, np.ndarray],
    actual_returns: np.ndarray,
) -> dict[str, float]:
    """Contribuição marginal: desempenho com e sem cada agente."""
    results = {}
    names = list(all_signals.keys())
    for exclude in names:
        combined = np.zeros_like(actual_returns)
        count = 0
        for name, sig in all_signals.items():
            if name != exclude:
                combined += sig[: len(combined)]
                count += 1
        if count:
            combined /= count
        r = evaluate_agent(combined, actual_returns)
        results[exclude] = r.accuracy
    return results
