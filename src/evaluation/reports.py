"""Relatórios automáticos de desempenho (24h, 7d, 30d, 90d).

Métricas: capital inicial/atual, lucro líquido, prejuízo bruto, número de
operações, taxa de acerto, drawdown, expectativa matemática, profit
factor, Sharpe, Sortino, taxas, slippage, custos de IA e comparação com
comprar e manter. Resultados históricos (backtest) são separados dos
resultados da simulação contínua. Nenhuma estratégia experimental é
promovida automaticamente.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from quantitative.backtester import ema_crossover_backtest
from simulation.wallet import VirtualWallet

WINDOWS = {
    "1h": timedelta(hours=1),
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
    "30d": timedelta(days=30),
    "90d": timedelta(days=90),
}


def buy_and_hold_return(frame: pd.DataFrame, since: datetime) -> float | None:
    if frame is None or frame.empty:
        return None
    window = frame[frame["timestamp"] >= since]
    if len(window) < 2:
        return None
    return float((window["close"].iloc[-1] / window["close"].iloc[0] - 1) * 100)


def _sharpe_sortino(equity_points: list[dict]) -> tuple[float | None, float | None]:
    if len(equity_points) < 3:
        return None, None
    equities = np.array([p["equity"] for p in equity_points], dtype=float)
    returns = np.diff(equities) / equities[:-1]
    if returns.std() == 0:
        return None, None
    sharpe = float(returns.mean() / returns.std() * np.sqrt(365))
    downside = returns[returns < 0]
    sortino = float(returns.mean() / downside.std() * np.sqrt(365)) if len(downside) > 1 and downside.std() > 0 else None
    return sharpe, sortino


def window_report(wallet: VirtualWallet, window: str, frame: pd.DataFrame | None = None,
                  meetings: list | None = None) -> dict:
    delta = WINDOWS[window]
    since = datetime.now(timezone.utc) - delta
    since_iso = since.isoformat()
    trades = wallet.trades_since(since_iso)
    equity_points = wallet.equity_since(since_iso)
    closed = [t for t in trades if t["side"] == "SELL"]
    wins = [t for t in closed if t["realized_pnl"] > 0]
    losses = [t for t in closed if t["realized_pnl"] < 0]
    gross_profit = sum(t["realized_pnl"] for t in wins)
    gross_loss = abs(sum(t["realized_pnl"] for t in losses))
    realized = sum(t["realized_pnl"] for t in trades)
    fees = sum(t["fee"] for t in trades)
    slippage = sum(t["slippage_usd"] for t in trades)
    summary = wallet.summary()
    if equity_points:
        start_eq = equity_points[0]["equity"]
        end_eq = equity_points[-1]["equity"]
        net_return_pct = (end_eq / start_eq - 1) * 100 if start_eq else 0.0
        max_dd = max(p["drawdown_pct"] for p in equity_points)
    else:
        net_return_pct = 0.0
        max_dd = summary["drawdown_pct"]
    sharpe, sortino = _sharpe_sortino(equity_points)
    win_rate = len(wins) / len(closed) if closed else None
    avg_win = gross_profit / len(wins) if wins else 0.0
    avg_loss = gross_loss / len(losses) if losses else 0.0
    expectancy = (win_rate * avg_win - (1 - win_rate) * avg_loss) if win_rate is not None else None
    benchmarks = {}
    historical = {}
    if frame is not None:
        benchmarks["buy_and_hold_pct"] = buy_and_hold_return(frame, since)
        bt = ema_crossover_backtest(frame)
        if "out_of_sample" in bt:
            historical = {
                "strategy": bt["strategy"],
                "out_of_sample_return_pct": bt["out_of_sample"]["total_return_pct"],
                "out_of_sample_drawdown_pct": bt["out_of_sample"]["max_drawdown_pct"],
                "note": "resultado histórico de backtest, separado da simulação contínua",
            }
    divergences = []
    for m in meetings or []:
        if m.started_at >= since:
            divergences.extend(m.divergences)
    return {
        "window": window,
        "since": since_iso,
        "initial_capital": summary["initial_balance"],
        "current_capital": summary["equity"],
        "net_profit": summary["total_pnl"],
        "net_profit_after_ai_costs": summary["net_pnl_after_ai_costs"],
        "gross_loss": gross_loss,
        "trades": len(trades),
        "closed_trades": len(closed),
        "win_rate_pct": (win_rate * 100) if win_rate is not None else None,
        "max_drawdown_pct": max_dd,
        "expectancy_usd": expectancy,
        "profit_factor": (gross_profit / gross_loss) if gross_loss > 0 else None,
        "sharpe_ratio": sharpe,
        "sortino_ratio": sortino,
        "fees": fees,
        "slippage": slippage,
        "ai_cost_usd": summary["ai_cost_usd"],
        "net_return_pct": net_return_pct,
        "benchmarks": benchmarks,
        "historical_backtest": historical,
        "divergences": divergences,
        "by_asset": wallet.performance_by("symbol"),
        "by_strategy": wallet.performance_by("strategy"),
        "note": "Estratégias experimentais não são promovidas automaticamente; promoção exige decisão do proprietário.",
    }


def all_windows(wallet: VirtualWallet, frame: pd.DataFrame | None = None, meetings: list | None = None) -> dict:
    return {w: window_report(wallet, w, frame=frame, meetings=meetings) for w in WINDOWS}
