"""Runner de experimentos com patrimônio composto e custos.

Integra custos oficiais. Drawdown sobre curva patrimonial.
Alinhamento causal: sinal em t aplica-se ao retorno t+1.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from adaptive_selector import adaptive_signal
from portfolio_protection import volatility_target

COST_PER_SIDE = 0.0016  # backtest oficial


def run_experiment(
    prices: np.ndarray,
    name: str = "test",
    cost_per_side: float = COST_PER_SIDE,
    initial_equity: float = 10_000.0,
) -> dict:
    """Executa experimento com patrimônio composto."""
    n = len(prices) - 1
    rets = np.diff(prices) / prices[:-1]
    sig = adaptive_signal(prices)
    protected = volatility_target(sig[:n], rets[:n])

    # Alinhamento causal: posição em t usa sinal de t-1
    pos = np.zeros(n)
    pos[1:] = protected[:-1]

    equity = initial_equity
    peak = equity
    max_dd = 0.0
    costs_total = 0.0

    for i in range(n):
        change = abs(pos[i] - (pos[i - 1] if i else 0))
        cost = change * cost_per_side * equity
        costs_total += cost
        pnl = pos[i] * rets[i] * equity - cost
        equity += pnl
        peak = max(peak, equity)
        dd = (equity - peak) / peak if peak > 0 else 0
        max_dd = min(max_dd, dd)

    return {
        "name": name,
        "initial": initial_equity,
        "final": float(equity),
        "return": float(equity / initial_equity - 1),
        "drawdown": float(max_dd),
        "trades": int(np.sum(np.abs(np.diff(pos, prepend=0)) > 1e-9)),
        "exposure": float(np.mean(np.abs(pos))),
        "costs": float(costs_total),
    }


def save_results(results: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix(".json").write_text(json.dumps(results, indent=2))
    lines = ["name,initial,final,return,drawdown,trades,exposure,costs"]
    for r in results:
        lines.append(f"{r['name']},{r['initial']},{r['final']},{r['return']},{r['drawdown']},{r['trades']},{r['exposure']},{r['costs']}")
    path.with_suffix(".csv").write_text("\n".join(lines))
