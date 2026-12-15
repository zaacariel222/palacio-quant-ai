"""Runner de experimentos. Produz CSV e JSON."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from adaptive_selector import adaptive_signal
from portfolio_protection import volatility_target
from regime_detector import detect_regime


def run_experiment(prices: np.ndarray, name: str = "test") -> dict:
    """Executa experimento e retorna métricas."""
    regimes = detect_regime(prices)
    sig = adaptive_signal(prices)
    rets = np.diff(prices) / prices[:-1]
    protected = volatility_target(sig, rets)

    pnl = protected[:-1] * rets[1 : len(protected)]
    total = float(np.sum(pnl))
    dd = float(np.min(np.cumsum(pnl) - np.maximum.accumulate(np.cumsum(pnl))))

    return {
        "name": name,
        "return": total,
        "drawdown": dd,
        "trades": int(np.sum(np.abs(np.diff(sig)) > 0)),
        "exposure": float(np.mean(np.abs(sig))),
    }


def save_results(results: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix(".json").write_text(json.dumps(results, indent=2))
    lines = ["name,return,drawdown,trades,exposure"]
    for r in results:
        lines.append(f"{r['name']},{r['return']},{r['drawdown']},{r['trades']},{r['exposure']}")
    path.with_suffix(".csv").write_text("\n".join(lines))
