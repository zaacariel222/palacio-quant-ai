"""MULTIVERSE: bootstrap em blocos dos retornos por operação."""
import numpy as np

MAX_SIMULATIONS = 10_000


def monte_carlo(trade_returns_pct, simulations: int = 10_000, seed: int = 0,
                block: int = 3, extra_cost_pct: float = 0.0, horizon: int | None = None) -> dict:
    returns = np.asarray(trade_returns_pct, dtype=float) / 100
    if returns.size < 10:
        raise ValueError("menos de 10 operações: amostra insuficiente para simular")
    if not np.isfinite(returns).all() or (returns <= -1).any():
        raise ValueError("retornos inválidos")
    if not 1 <= simulations <= MAX_SIMULATIONS:
        raise ValueError(f"simulations deve ficar entre 1 e {MAX_SIMULATIONS}")
    horizon = horizon or returns.size
    block = max(1, min(block, returns.size))
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, returns.size, (simulations, -(-horizon // block)))
    index = ((starts[..., None] + np.arange(block)) % returns.size).reshape(simulations, -1)[:, :horizon]
    paths = np.maximum(returns[index] - extra_cost_pct / 100, -1.0)
    equity = np.cumprod(1 + paths, axis=1)
    final = (equity[:, -1] - 1) * 100
    peaks = np.maximum.accumulate(np.maximum(equity, 1.0), axis=1)
    drawdown = ((peaks - equity) / peaks).max(axis=1) * 100
    streak = run = np.zeros(simulations, dtype=int)
    for column in (paths < 0).T:
        run = np.where(column, run + 1, 0)
        streak = np.maximum(streak, run)
    loss = float((final < 0).mean())
    q = lambda a, p: float(np.percentile(a, p))
    return {
        "final_return_pct": {f"p{p}": q(final, p) for p in (1, 5, 50, 95, 99)},
        "max_drawdown_pct": {f"p{p}": q(drawdown, p) for p in (50, 95, 99)},
        "losing_streak": {"p50": q(streak, 50), "p95": q(streak, 95), "max": int(streak.max())},
        "probability_of_loss": loss,
        # erro de amostragem da simulação; NÃO mede o erro do modelo
        "probability_std_error": float(np.sqrt(loss * (1 - loss) / simulations)),
        "assumptions": {
            "method": "bootstrap circular em blocos", "block": block, "seed": seed,
            "simulations": simulations, "horizon_trades": horizon, "sample_trades": int(returns.size),
            "extra_cost_pct": extra_cost_pct,
            "limitations": "supõe que o futuro se parece com a amostra; não cria choques inéditos",
        },
    }


def cost_sensitivity(trade_returns_pct, extra_costs=(0.0, 0.1, 0.25, 0.5), **kwargs) -> list[dict]:
    out = []
    for cost in extra_costs:
        r = monte_carlo(trade_returns_pct, extra_cost_pct=cost, **kwargs)
        out.append({"extra_cost_pct": cost, "median_return_pct": r["final_return_pct"]["p50"],
                    "probability_of_loss": r["probability_of_loss"]})
    return out
