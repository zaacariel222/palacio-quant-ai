"""Avaliador de sinais de agentes com matriz de confusão.

Separa BUY (+1), SELL (-1), WAIT (0).
Calcula precisão, recall, F1, cobertura e redundância real.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class AgentResult:
    name: str
    accuracy: float
    precision: float
    recall: float
    f1: float
    coverage: float
    false_positive_rate: float
    redundancy_score: float
    confusion: dict


def evaluate_agent(
    signals: np.ndarray,
    actual_returns: np.ndarray,
    name: str = "agent",
) -> AgentResult:
    """Avalia qualidade com matriz de confusão por classe."""
    n = min(len(signals), len(actual_returns))
    sig = np.sign(signals[:n])
    act = np.sign(actual_returns[:n])

    classes = [1, -1, 0]
    confusion = {}
    tp_total = fp_total = fn_total = 0

    for c in classes:
        tp = int(((sig == c) & (act == c)).sum())
        fp = int(((sig == c) & (act != c)).sum())
        fn = int(((sig != c) & (act == c)).sum())
        tn = n - tp - fp - fn
        confusion[str(c)] = {"tp": tp, "fp": fp, "fn": fn, "tn": tn}
        tp_total += tp
        fp_total += fp
        fn_total += fn

    accuracy = (sig == act).mean() if n else 0.0
    precision = tp_total / (tp_total + fp_total) if (tp_total + fp_total) else 0.0
    recall = tp_total / (tp_total + fn_total) if (tp_total + fn_total) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    coverage = (sig != 0).mean() if n else 0.0

    tn_wait = int(((sig == 0) & (act == 0)).sum())
    denom = fp_total + tn_wait
    fpr = fp_total / denom if denom else 0.0

    return AgentResult(
        name=name,
        accuracy=float(accuracy),
        precision=float(precision),
        recall=float(recall),
        f1=float(f1),
        coverage=float(coverage),
        false_positive_rate=float(fpr),
        redundancy_score=0.0,
        confusion=confusion,
    )


def compute_redundancy(
    signals_a: np.ndarray,
    signals_b: np.ndarray,
) -> float:
    """Correlação entre sinais. 1.0 = idênticos."""
    n = min(len(signals_a), len(signals_b))
    if n < 2:
        return 0.0
    a, b = signals_a[:n], signals_b[:n]
    if a.std() == 0 or b.std() == 0:
        return 1.0 if np.array_equal(a, b) else 0.0
    return float(np.corrcoef(a, b)[0, 1])


def leave_one_out(
    all_signals: dict[str, np.ndarray],
    actual_returns: np.ndarray,
) -> dict[str, dict]:
    """Contribuição marginal: F1 com e sem cada agente.

    Nota: combinação por média simples. Não substitui o conselho oficial.
    """
    results = {}
    names = list(all_signals.keys())

    full = np.mean([s[: len(actual_returns)] for s in all_signals.values()], axis=0)
    full_result = evaluate_agent(full, actual_returns, "full")

    for exclude in names:
        others = [s[: len(actual_returns)] for n, s in all_signals.items() if n != exclude]
        if others:
            combined = np.mean(others, axis=0)
        else:
            combined = np.zeros(len(actual_returns))
        r = evaluate_agent(combined, actual_returns, f"without_{exclude}")
        results[exclude] = {
            "f1_without": r.f1,
            "f1_full": full_result.f1,
            "marginal": full_result.f1 - r.f1,
        }
    return results
