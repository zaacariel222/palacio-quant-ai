"""QUANT ARENA — comparação experimental sob as mesmas condições.

Cada participante tem carteira virtual independente de 10.000 USDT,
mesmos candles, mesmas taxas (0,10% por operação) e slippage (0,05%).
A posição do candle t rende o retorno de t para t+1 (sem lookahead).
Vencedores NÃO são escolhidos só pelo lucro: o ranking usa escore composto
(Sharpe, consistência, drawdown, significância) e exige validação no holdout.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import metrics
from .strategies import Strategy

FEE = 0.001       # 0,10% por mudança de posição
SLIPPAGE = 0.0005  # 0,05% por mudança de posição
INITIAL = 10_000.0


@dataclass
class ArenaResult:
    strategy: str
    symbol: str
    net_return_pct: float
    final_equity: float
    n_trades: int
    win_rate: float
    avg_gain_pct: float
    avg_loss_pct: float
    profit_factor: float
    max_drawdown_pct: float
    sharpe: float
    sortino: float
    total_costs_usd: float
    consistency: float
    return_ci95: tuple[float, float]
    pvalue_vs_zero: float
    equity_curve: list[float] = field(default_factory=list, repr=False)

    def to_dict(self) -> dict:
        d = {k: v for k, v in self.__dict__.items() if k != "equity_curve"}
        d["return_ci95"] = [round(x, 6) if x == x else None for x in self.return_ci95]
        for k, v in list(d.items()):
            if isinstance(v, float):
                d[k] = round(v, 6) if v not in (float("inf"), float("-inf")) else str(v)
        return d


def run_strategy(strategy: Strategy, frame: pd.DataFrame, symbol: str,
                 periods_per_year: float = 24 * 365) -> ArenaResult:
    close = frame["close"].to_numpy(dtype=float)
    pos = strategy.positions(frame)
    rets = np.zeros(len(close))
    rets[1:] = close[1:] / close[:-1] - 1.0
    # posição definida em t rende rets[t+1]
    strat_rets = np.zeros(len(close))
    strat_rets[1:] = pos[:-1] * rets[1:]
    changes = np.abs(np.diff(pos, prepend=0.0))
    costs = changes * (FEE + SLIPPAGE)
    strat_rets = strat_rets - costs
    equity = INITIAL * np.cumprod(1.0 + strat_rets)
    # trades: segmentos contínuos de posição != 0
    trade_pnls: list[float] = []
    in_trade = False
    start_eq = INITIAL
    for i in range(len(close)):
        if pos[i] != 0 and not in_trade:
            in_trade, start_eq = True, equity[i]
        elif pos[i] == 0 and in_trade:
            in_trade = False
            trade_pnls.append(equity[i] / start_eq - 1.0)
    if in_trade:
        trade_pnls.append(equity[-1] / start_eq - 1.0)
    wins = [p for p in trade_pnls if p > 0]
    losses = [p for p in trade_pnls if p < 0]
    # consistência: janelas de 168 candles (1 semana em 1h)
    windows = [float(np.prod(1 + strat_rets[i:i + 168]) - 1)
               for i in range(0, max(len(strat_rets) - 167, 1), 168)]
    ci = metrics.bootstrap_ci(strat_rets[1:], statistic=lambda x: float(np.prod(1 + x) - 1), n_boot=500)
    wins_n = int((strat_rets[1:] > 0).sum())
    pval = metrics.binomial_pvalue(wins_n, int((strat_rets[1:] != 0).sum()))
    return ArenaResult(
        strategy=strategy.name, symbol=symbol,
        net_return_pct=float(equity[-1] / INITIAL - 1) * 100,
        final_equity=float(equity[-1]),
        n_trades=len(trade_pnls),
        win_rate=float(len(wins) / len(trade_pnls)) if trade_pnls else 0.0,
        avg_gain_pct=float(np.mean(wins) * 100) if wins else 0.0,
        avg_loss_pct=float(np.mean(losses) * 100) if losses else 0.0,
        profit_factor=metrics.profit_factor(trade_pnls),
        max_drawdown_pct=metrics.max_drawdown(equity) * 100,
        sharpe=metrics.sharpe(strat_rets[1:], periods_per_year),
        sortino=metrics.sortino(strat_rets[1:], periods_per_year),
        total_costs_usd=float((costs * equity).sum()),
        consistency=metrics.consistency_score(windows),
        return_ci95=ci, pvalue_vs_zero=pval,
        equity_curve=[float(x) for x in equity],
    )


def composite_score(result: ArenaResult, holdout: ArenaResult | None) -> float:
    """Escore composto: premia Sharpe e consistência, penaliza drawdown e
    exige que o holdout não contradiga o treino. Não é só lucro."""
    score = 0.4 * result.sharpe + 0.3 * result.consistency * 2 - 0.02 * result.max_drawdown_pct
    if holdout is not None:
        score += 0.3 * holdout.sharpe
        if holdout.net_return_pct < 0 and result.net_return_pct > 0:
            score -= 1.0  # sinal de sobreajuste
    if result.pvalue_vs_zero > 0.05:
        score -= 0.5  # sem significância estatística
    return float(score)


def walk_forward(strategy: Strategy, frame: pd.DataFrame, symbol: str,
                 n_folds: int = 4) -> list[dict]:
    """Validação walk-forward: janelas cronológicas sequenciais, sem embaralhar."""
    folds = []
    size = len(frame) // n_folds
    for i in range(n_folds):
        chunk = frame.iloc[i * size:(i + 1) * size if i < n_folds - 1 else len(frame)]
        r = run_strategy(strategy, chunk.reset_index(drop=True), symbol)
        folds.append({"fold": i + 1, "candles": len(chunk),
                      "net_return_pct": round(r.net_return_pct, 3),
                      "sharpe": round(r.sharpe, 3), "n_trades": r.n_trades})
    return folds


def run_arena(strategies: list[Strategy], train: pd.DataFrame, holdout: pd.DataFrame,
              symbol: str) -> list[dict]:
    rows = []
    for strat in strategies:
        train_r = run_strategy(strat, train, symbol)
        hold_r = run_strategy(strat, holdout, symbol)
        rows.append({
            "strategy": strat.name, "description": strat.description,
            "train": train_r.to_dict(), "holdout": hold_r.to_dict(),
            "composite_score": round(composite_score(train_r, hold_r), 4),
        })
    rows.sort(key=lambda r: r["composite_score"], reverse=True)
    return rows
