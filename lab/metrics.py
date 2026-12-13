"""Métricas financeiras e estatística do laboratório (determinístico)."""
from __future__ import annotations

import math

import numpy as np


def max_drawdown(equity: np.ndarray) -> float:
    if len(equity) == 0:
        return 0.0
    peak = np.maximum.accumulate(equity)
    dd = (equity - peak) / np.where(peak == 0, 1, peak)
    return float(abs(dd.min()))


def sharpe(returns: np.ndarray, periods_per_year: float) -> float:
    if len(returns) < 2 or returns.std(ddof=1) == 0:
        return 0.0
    return float(returns.mean() / returns.std(ddof=1) * math.sqrt(periods_per_year))


def sortino(returns: np.ndarray, periods_per_year: float) -> float:
    if len(returns) < 2:
        return 0.0
    downside = returns[returns < 0]
    if len(downside) == 0 or downside.std(ddof=1) == 0:
        return 0.0
    return float(returns.mean() / downside.std(ddof=1) * math.sqrt(periods_per_year))


def profit_factor(trade_pnls: list[float]) -> float:
    gains = sum(p for p in trade_pnls if p > 0)
    losses = abs(sum(p for p in trade_pnls if p < 0))
    if losses == 0:
        return float("inf") if gains > 0 else 0.0
    return gains / losses


def bootstrap_ci(values: np.ndarray, statistic=np.mean, n_boot: int = 2000,
                 alpha: float = 0.05, seed: int = 42) -> tuple[float, float]:
    """Intervalo de confiança percentílico por bootstrap (reprodutível)."""
    if len(values) < 5:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    stats = np.empty(n_boot)
    for i in range(n_boot):
        sample = rng.choice(values, size=len(values), replace=True)
        stats[i] = statistic(sample)
    lo = float(np.quantile(stats, alpha / 2))
    hi = float(np.quantile(stats, 1 - alpha / 2))
    return lo, hi


def binomial_pvalue(successes: int, trials: int, p0: float = 0.5) -> float:
    """P-valor bilateral do teste binomial exato (sem scipy)."""
    if trials == 0:
        return 1.0
    def pmf(k: int) -> float:
        return math.comb(trials, k) * (p0 ** k) * ((1 - p0) ** (trials - k))
    p_obs = pmf(successes)
    return float(min(1.0, sum(pmf(k) for k in range(trials + 1) if pmf(k) <= p_obs + 1e-12)))


def bonferroni(pvalues: list[float], alpha: float = 0.05) -> list[bool]:
    """Correção de Bonferroni para múltiplos testes."""
    if not pvalues:
        return []
    threshold = alpha / len(pvalues)
    return [p <= threshold for p in pvalues]


def consistency_score(window_returns: list[float]) -> float:
    """Fração de janelas com retorno positivo (0..1)."""
    if not window_returns:
        return 0.0
    return float(np.mean([1.0 if r > 0 else 0.0 for r in window_returns]))
