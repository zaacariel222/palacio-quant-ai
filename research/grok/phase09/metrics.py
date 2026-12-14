"""Métricas corrigidas para FASE 09.1.

- Retorno acumulado composto.
- Reconciliação de patrimônio inicial/final.
- Taxa de acerto por operação encerrada.
- Diferenciação de ordens, operações e giro.
- Anualização por intervalo (1d = 365).
- Sharpe, Sortino, drawdown corretos.
- Custos separados: taxa, spread, slippage.
- Custo de encerramento incluído.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# Custos alinhados ao motor oficial (0,30% total, separado)
FEE_PCT = 0.0010       # 0,10% taxa
SPREAD_PCT = 0.0010    # 0,10% spread
SLIPPAGE_PCT = 0.0010  # 0,10% slippage
COST_PER_SIDE = FEE_PCT + SPREAD_PCT + SLIPPAGE_PCT  # 0,30% por lado


@dataclass
class TradeResult:
    initial_equity: float
    final_equity: float
    compound_return: float
    gross_pnl: float
    net_pnl: float
    max_drawdown: float
    closed_trades: int
    winning_trades: int
    win_rate: float
    orders: int
    turnover: float
    sharpe: float
    sortino: float
    costs_fee: float
    costs_spread: float
    costs_slippage: float
    costs_total: float
    periods_per_year: int


def compute_metrics(
    returns: np.ndarray,
    signals: np.ndarray,
    periods_per_year: int = 365,
    initial_equity: float = 10_000.0,
) -> TradeResult:
    """Sinais em {-1, 0, 1}. Posição defasada (causal)."""
    r = np.asarray(returns, dtype=float)
    s = np.asarray(signals, dtype=float)
    n = len(r)
    pos = np.zeros(n)
    pos[1:] = s[:-1]  # causal

    # Mudanças de posição (ordens)
    changes = np.abs(np.diff(pos, prepend=0.0))
    orders = int(np.sum(changes > 0))

    # Custos por lado (entrada e saída)
    cost_frac = changes * COST_PER_SIDE
    fee = float(np.sum(changes * FEE_PCT))
    spread = float(np.sum(changes * SPREAD_PCT))
    slip = float(np.sum(changes * SLIPPAGE_PCT))

    # PnL
    gross = pos * r
    net = gross - cost_frac
    equity = initial_equity * np.cumprod(1.0 + net)
    final = float(equity[-1]) if n else initial_equity
    compound = (final / initial_equity) - 1.0

    # Drawdown
    peak = np.maximum.accumulate(equity)
    dd = (equity - peak) / np.maximum(peak, 1e-12)
    max_dd = float(np.min(dd))

    # Operações encerradas (quando posição volta a zero ou inverte)
    closed = 0
    wins = 0
    trade_pnl = 0.0
    in_trade = False
    for i in range(n):
        if not in_trade and pos[i] != 0:
            in_trade = True
            trade_pnl = 0.0
        if in_trade:
            trade_pnl += net[i]
            if i == n - 1 or pos[i] == 0 or (i + 1 < n and np.sign(pos[i]) != np.sign(pos[i + 1]) and pos[i + 1] != 0):
                closed += 1
                if trade_pnl > 0:
                    wins += 1
                in_trade = pos[i] != 0 and i < n - 1 and np.sign(pos[i]) == np.sign(pos[i + 1])
                if not in_trade:
                    trade_pnl = 0.0

    win_rate = wins / closed if closed else 0.0
    turnover = float(np.sum(changes))

    # Sharpe / Sortino anualizados
    mu = float(net.mean()) if n else 0.0
    std = float(net.std(ddof=1)) if n > 1 else 0.0
    sharpe = (mu / std) * np.sqrt(periods_per_year) if std > 0 else 0.0
    downside = net[net < 0]
    dstd = float(downside.std(ddof=1)) if len(downside) > 1 else 0.0
    sortino = (mu / dstd) * np.sqrt(periods_per_year) if dstd > 0 else 0.0

    return TradeResult(
        initial_equity=initial_equity,
        final_equity=final,
        compound_return=compound,
        gross_pnl=float(np.sum(gross)),
        net_pnl=float(np.sum(net)),
        max_drawdown=max_dd,
        closed_trades=closed,
        winning_trades=wins,
        win_rate=win_rate,
        orders=orders,
        turnover=turnover,
        sharpe=float(sharpe),
        sortino=float(sortino),
        costs_fee=fee,
        costs_spread=spread,
        costs_slippage=slip,
        costs_total=fee + spread + slip,
        periods_per_year=periods_per_year,
    )
