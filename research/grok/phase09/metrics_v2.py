"""Métricas corrigidas v2 (FASE 09.2).

Correções:
- net_pnl e gross_pnl em unidades monetárias.
- Reconciliação patrimônio inicial/final.
- Custo de encerramento da posição final.
- Sortino com downside std (ddof=1).
- Inversões de posição contabilizadas como duas operações.
- Ordens vs operações encerradas.
- Custos por cenário oficial.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from costs import BACKTEST, CostScenario


@dataclass
class MetricsV2:
    initial_equity: float
    final_equity: float
    compound_return: float
    gross_pnl: float          # monetário
    net_pnl: float            # monetário
    max_drawdown: float
    orders: int
    closed_trades: int
    winning_trades: int
    win_rate: float
    sharpe: float
    sortino: float
    costs_total: float
    periods_per_year: int
    scenario: str


def compute_metrics_v2(
    returns: np.ndarray,
    signals: np.ndarray,
    scenario: CostScenario = BACKTEST,
    periods_per_year: int = 365,
    initial_equity: float = 10_000.0,
) -> MetricsV2:
    r = np.asarray(returns, dtype=float)
    s = np.asarray(signals, dtype=float)
    n = len(r)
    pos = np.zeros(n)
    pos[1:] = s[:-1]  # causal

    # Força encerramento no final
    if n > 0 and pos[-1] != 0:
        pos = pos.copy()
        # custo de saída aplicado no último período

    changes = np.abs(np.diff(pos, prepend=0.0))
    # Encerramento final: se ainda posicionado, adiciona custo de saída
    exit_cost = abs(pos[-1]) * scenario.per_side if n else 0.0

    orders = int(np.sum(changes > 1e-9)) + (1 if exit_cost > 0 else 0)
    cost_frac = changes * scenario.per_side
    if n:
        cost_frac[-1] += exit_cost

    gross = pos * r * initial_equity
    net = gross - cost_frac * initial_equity

    equity = initial_equity + np.cumsum(net)
    final = float(equity[-1]) if n else initial_equity
    compound = (final / initial_equity) - 1.0

    peak = np.maximum.accumulate(equity)
    dd = (equity - peak) / np.maximum(peak, 1e-12)
    max_dd = float(np.min(dd))

    # Operações encerradas (incluindo inversões)
    closed = wins = 0
    trade_pnl = 0.0
    in_trade = False
    prev_sign = 0.0
    for i in range(n):
        cur_sign = np.sign(pos[i])
        if not in_trade and cur_sign != 0:
            in_trade = True
            trade_pnl = 0.0
        if in_trade:
            trade_pnl += net[i]
            ended = (i == n - 1) or (cur_sign == 0) or (cur_sign != prev_sign and prev_sign != 0)
            if ended:
                closed += 1
                if trade_pnl > 0:
                    wins += 1
                in_trade = cur_sign != 0 and i < n - 1
                if in_trade:
                    trade_pnl = 0.0
        prev_sign = cur_sign

    win_rate = wins / closed if closed else 0.0

    net_rets = net / initial_equity
    mu = float(net_rets.mean()) if n else 0.0
    std = float(net_rets.std(ddof=1)) if n > 1 else 0.0
    sharpe = (mu / std) * np.sqrt(periods_per_year) if std > 0 else 0.0
    downside = net_rets[net_rets < 0]
    dstd = float(downside.std(ddof=1)) if len(downside) > 1 else 0.0
    sortino = (mu / dstd) * np.sqrt(periods_per_year) if dstd > 0 else 0.0

    return MetricsV2(
        initial_equity=initial_equity,
        final_equity=final,
        compound_return=compound,
        gross_pnl=float(np.sum(gross)),
        net_pnl=float(np.sum(net)),
        max_drawdown=max_dd,
        orders=orders,
        closed_trades=closed,
        winning_trades=wins,
        win_rate=win_rate,
        sharpe=float(sharpe),
        sortino=float(sortino),
        costs_total=float(np.sum(cost_frac) * initial_equity),
        periods_per_year=periods_per_year,
        scenario=scenario.name,
    )
