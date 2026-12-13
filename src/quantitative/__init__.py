"""Ferramentas quantitativas determinísticas."""
from .backtester import ema_crossover_backtest
from .indicators import compute_all
from .monte_carlo import monte_carlo_paths
from .stats import correlation, regime_by_volatility, returns_stats, significance_of_mean_return

__all__ = [
    "compute_all", "ema_crossover_backtest", "monte_carlo_paths",
    "correlation", "regime_by_volatility", "returns_stats", "significance_of_mean_return",
]
