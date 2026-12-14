"""Métricas v3 — contabilização pelo patrimônio disponível.

Cenários:
- fixed: posição dimensionada pelo capital inicial (não reinveste).
- reinvest: posição dimensionada pelo patrimônio corrente.
- official: igual a reinvest (motor oficial usa patrimônio corrente).

Buy-and-hold reconciliado: qty = capital / (preço_entrada * (1+custo)),
saída a preço_final * (1-custo).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from costs import BACKTEST, CostScenario


@dataclass
class MetricsV3:
    scenario: str
    initial_equity: float
    final_equity: float
    compound_return: float
    net_pnl: float
    max_drawdown: float
    sharpe: float
    sortino: float
    closed_trades: int
    win_rate: float
    costs_total: float
    periods_per_year: int


def compute_metrics_v3(
    prices: np.ndarray,
    signals: np.ndarray,
    scenario: str = "reinvest",
    cost: CostScenario = BACKTEST,
    periods_per_year: int = 365,
    initial_equity: float = 10_000.0,
) -> MetricsV3:
    """prices: array de preços de fechamento. signals: {-1,0,1} causal."""
    p = np.asarray(prices, dtype=float)
    s = np.asarray(signals, dtype=float)
    n = len(p) - 1
    if n < 1:
        return MetricsV3(scenario, initial_equity, initial_equity, 0, 0, 0, 0, 0, 0, 0, 0, periods_per_year)

    # Retornos do preço
    rets = np.diff(p) / p[:-1]
    # Posição causal
    pos = np.zeros(n)
    pos[1:] = s[:-1]

    equity = initial_equity
    peak = equity
    max_dd = 0.0
    net_series = []
    costs_total = 0.0
    closed = wins = 0
    in_trade = False
    trade_pnl = 0.0
    prev_sign = 0.0

    for i in range(n):
        # Dimensionamento
        if scenario == "fixed":
            base = initial_equity
        else:  # reinvest / official
            base = equity

        # PnL do período
        pnl = pos[i] * rets[i] * base
        # Custo de mudança
        change = abs(pos[i] - (pos[i - 1] if i else 0))
        cost_amt = change * cost.per_side * base
        net = pnl - cost_amt
        costs_total += cost_amt

        equity += net
        net_series.append(net)
        peak = max(peak, equity)
        dd = (equity - peak) / peak if peak > 0 else 0
        max_dd = min(max_dd, dd)

        # Trades
        cur_sign = np.sign(pos[i])
        if not in_trade and cur_sign != 0:
            in_trade = True
            trade_pnl = 0.0
        if in_trade:
            trade_pnl += net
            ended = (i == n - 1) or cur_sign == 0 or (cur_sign != prev_sign and prev_sign != 0)
            if ended:
                closed += 1
                if trade_pnl > 0:
                    wins += 1
                in_trade = cur_sign != 0 and i < n - 1
                if in_trade:
                    trade_pnl = 0.0
        prev_sign = cur_sign

    # Encerramento final
    if pos[-1] != 0:
        exit_cost = abs(pos[-1]) * cost.per_side * equity
        equity -= exit_cost
        costs_total += exit_cost

    final = equity
    compound = (final / initial_equity) - 1.0
    net_pnl = final - initial_equity

    ns = np.array(net_series)
    mu = ns.mean() / initial_equity if len(ns) else 0
    std = ns.std(ddof=1) / initial_equity if len(ns) > 1 else 0
    sharpe = (mu / std) * np.sqrt(periods_per_year) if std > 0 else 0.0
    down = ns[ns < 0]
    dstd = down.std(ddof=1) / initial_equity if len(down) > 1 else 0
    sortino = (mu / dstd) * np.sqrt(periods_per_year) if dstd > 0 else 0.0

    return MetricsV3(
        scenario=scenario,
        initial_equity=initial_equity,
        final_equity=final,
        compound_return=compound,
        net_pnl=net_pnl,
        max_drawdown=max_dd,
        sharpe=float(sharpe),
        sortino=float(sortino),
        closed_trades=closed,
        win_rate=wins / closed if closed else 0.0,
        costs_total=costs_total,
        periods_per_year=periods_per_year,
    )


def buy_hold_reconcile(first_price: float, last_price: float, capital: float = 10_000.0, cost_per_side: float = 0.0016) -> dict:
    """Reconciliação explícita do buy-and-hold."""
    entry = first_price * (1 + cost_per_side)
    exit_ = last_price * (1 - cost_per_side)
    qty = capital / entry
    proceeds = qty * exit_
    return {
        "qty": qty,
        "entry_price": entry,
        "exit_price": exit_,
        "proceeds": proceeds,
        "net_pnl": proceeds - capital,
        "return_pct": (proceeds / capital - 1) * 100,
    }
