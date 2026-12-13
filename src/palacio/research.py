"""Avaliação honesta: parâmetros escolhidos no treino, teste final reservado."""
from palacio.backtest.engine import STRATEGIES, run_backtest, walk_forward
from palacio.data.binance import find_gaps
from palacio.quant.monte_carlo import cost_sensitivity, monte_carlo

GRIDS = {
    "sma_cross": [{"fast": 10, "slow": 30}, {"fast": 20, "slow": 50}, {"fast": 50, "slow": 200}],
    "rsi_reversion": [{"low": 25, "high": 50}, {"low": 30, "high": 55}, {"low": 35, "high": 60}],
    "buy_and_hold": [{}],
}


def evaluate(candles, interval: str, strategy: str, holdout: float = 0.3) -> dict:
    if strategy not in STRATEGIES:
        raise ValueError("estratégia desconhecida")
    split = int(len(candles) * (1 - holdout))
    if split < 300 or len(candles) - split < 100:
        raise ValueError("histórico insuficiente (mínimo aproximado de 430 candles)")
    factory, grid = STRATEGIES[strategy], GRIDS[strategy]
    train = candles[:split]
    best = max(grid, key=lambda p: run_backtest(train, factory(**p), interval).metrics["return_pct"])
    final = run_backtest(candles, factory(**best), interval, start=split)
    result = {
        "strategy": strategy, "interval": interval, "candles": len(candles),
        "gaps": len(find_gaps(candles, interval)), "params_chosen_on_train": best,
        "train": run_backtest(train, factory(**best), interval).metrics,
        "out_of_sample": final.metrics,
        "walk_forward": walk_forward(train, factory, grid, interval,
                                     train=len(train) // 2, test=len(train) // 10),
        "monte_carlo": None, "cost_sensitivity": None,
    }
    returns = [t.return_pct for t in final.trades]
    if len(returns) >= 10:
        result["monte_carlo"] = monte_carlo(returns)
        result["cost_sensitivity"] = cost_sensitivity(returns)
    return result
