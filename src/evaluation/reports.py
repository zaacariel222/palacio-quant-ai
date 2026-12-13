"""Relatórios automáticos de desempenho (1h, 24h, 7d, 30d).

Compara a carteira virtual com referências simples (buy-and-hold e
cruzamento de EMAs), avalia o resultado líquido após custos, registra
erros de previsão e divergências. Nenhuma estratégia experimental é
promovida automaticamente: promoção exige decisão do proprietário.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pandas as pd

from quantitative.backtester import ema_crossover_backtest
from simulation.wallet import VirtualWallet

WINDOWS = {"1h": timedelta(hours=1), "24h": timedelta(hours=24), "7d": timedelta(days=7), "30d": timedelta(days=30)}


def buy_and_hold_return(frame: pd.DataFrame, since: datetime) -> float | None:
    if frame is None or frame.empty:
        return None
    window = frame[frame["timestamp"] >= since]
    if len(window) < 2:
        return None
    return float((window["close"].iloc[-1] / window["close"].iloc[0] - 1) * 100)


def window_report(wallet: VirtualWallet, window: str, frame: pd.DataFrame | None = None,
                  meetings: list | None = None) -> dict:
    delta = WINDOWS[window]
    since = datetime.now(timezone.utc) - delta
    since_iso = since.isoformat()
    trades = wallet.trades_since(since_iso)
    equity_points = wallet.equity_since(since_iso)
    realized = sum(t["realized_pnl"] for t in trades)
    fees = sum(t["fee"] for t in trades)
    slippage = sum(t["slippage_usd"] for t in trades)
    if equity_points:
        start_eq = equity_points[0]["equity"]
        end_eq = equity_points[-1]["equity"]
        net_return_pct = (end_eq / start_eq - 1) * 100 if start_eq else 0.0
        max_dd = max(p["drawdown_pct"] for p in equity_points)
    else:
        net_return_pct = 0.0
        max_dd = 0.0
    benchmarks = {}
    if frame is not None:
        benchmarks["buy_and_hold_pct"] = buy_and_hold_return(frame, since)
        bt = ema_crossover_backtest(frame)
        if "out_of_sample" in bt:
            benchmarks["ema_crossover_oos_pct"] = bt["out_of_sample"]["total_return_pct"]
    divergences = []
    forecast_errors = []
    for m in meetings or []:
        if m.started_at >= since:
            divergences.extend(m.divergences)
    wins = [t for t in trades if t["realized_pnl"] > 0]
    closed = [t for t in trades if t["side"] == "SELL"]
    return {
        "window": window,
        "since": since_iso,
        "trades": len(trades),
        "closed_trades": len(closed),
        "win_rate_pct": (len(wins) / len(closed) * 100) if closed else None,
        "realized_pnl": realized,
        "fees": fees,
        "slippage": slippage,
        "net_return_pct": net_return_pct,
        "max_drawdown_pct": max_dd,
        "benchmarks": benchmarks,
        "divergences": divergences,
        "forecast_errors": forecast_errors,
        "by_asset": wallet.performance_by("symbol"),
        "by_strategy": wallet.performance_by("strategy"),
        "note": "Estratégias experimentais não são promovidas automaticamente; promoção exige decisão do proprietário.",
    }


def all_windows(wallet: VirtualWallet, frame: pd.DataFrame | None = None, meetings: list | None = None) -> dict:
    return {w: window_report(wallet, w, frame=frame, meetings=meetings) for w in WINDOWS}
