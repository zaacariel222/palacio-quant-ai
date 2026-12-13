"""Backtesting determinístico (agente CHRONOS).

Considera taxas, slippage e separação treino/teste (fora da amostra).
Estratégia de referência: cruzamento de EMAs — serve como linha de base
auditável, não como recomendação de investimento.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .indicators import ema


def ema_crossover_backtest(
    df: pd.DataFrame,
    fast: int = 9,
    slow: int = 21,
    fee_pct: float = 0.1,
    slippage_pct: float = 0.05,
    initial_cash: float = 10_000.0,
    out_of_sample_ratio: float = 0.3,
) -> dict:
    if len(df) < slow + 10:
        return {"error": "histórico insuficiente para backtest", "trades": 0}
    close = df["close"].astype(float)
    fast_e = ema(close, fast)
    slow_e = ema(close, slow)
    signal = (fast_e > slow_e).astype(int)
    position = signal.shift(1).fillna(0)  # evita vazamento de dados futuros
    returns = close.pct_change().fillna(0)
    cost = (fee_pct + slippage_pct) / 100.0
    trades = position.diff().abs().fillna(0)
    strategy_returns = position * returns - trades * cost
    equity = initial_cash * (1 + strategy_returns).cumprod()

    split = int(len(df) * (1 - out_of_sample_ratio))
    def stats(rets: pd.Series, eq: pd.Series) -> dict:
        if len(rets) < 2 or rets.std() == 0:
            return {"total_return_pct": 0.0, "sharpe": None, "max_drawdown_pct": 0.0}
        peak = eq.cummax()
        dd = float(((eq - peak) / peak).min() * 100)
        return {
            "total_return_pct": float((eq.iloc[-1] / eq.iloc[0] - 1) * 100),
            "sharpe": float(rets.mean() / rets.std() * np.sqrt(252)),
            "max_drawdown_pct": dd,
        }

    return {
        "strategy": f"EMA crossover {fast}/{slow}",
        "fee_pct": fee_pct,
        "slippage_pct": slippage_pct,
        "trades": int(trades.sum()),
        "in_sample": stats(strategy_returns.iloc[:split], equity.iloc[:split]),
        "out_of_sample": stats(strategy_returns.iloc[split:], equity.iloc[split:]),
        "final_equity": float(equity.iloc[-1]),
        "warnings": [
            "Resultados passados não garantem resultados futuros.",
            "Viés de sobrevivência e sobreajuste devem ser avaliados pelo CHRONOS.",
        ],
    }
