"""Backtest long-only sem look-ahead.

A estratégia vê apenas candles fechados até i; a ordem executa na abertura
de i + latency_bars, com spread, slippage, taxa e teto de participação no volume.
"""
import math
from dataclasses import dataclass
from typing import Callable, Sequence

from palacio import custos
from palacio.data.binance import INTERVAL_MS, Candle
from palacio.quant.indicators import rsi, sma

Strategy = Callable[[Sequence[Candle], bool], bool]  # (histórico, posicionado) -> quer posição


@dataclass(frozen=True)
class Costs:
    fee_pct: float = float(custos.TAXA_PCT)            # Fase 24-J: premissa única (palacio.custos)
    slippage_pct: float = float(custos.DERRAPAGEM_PCT)
    spread_pct: float = 0.02
    latency_bars: int = 1
    max_volume_share: float = 0.01

    def __post_init__(self):
        if self.latency_bars < 1:
            raise ValueError("latency_bars < 1 permitiria look-ahead")


@dataclass(frozen=True)
class Trade:
    entry_time: int
    exit_time: int
    quantity: float
    pnl: float
    return_pct: float


@dataclass(frozen=True)
class Result:
    equity: list[float]
    trades: list[Trade]
    metrics: dict[str, float | int | None]
    open_position: float


def sma_cross(fast: int = 20, slow: int = 50) -> Strategy:
    def strategy(history, holding):
        closes = [c.close for c in history[-slow:]]
        a, b = sma(closes, fast), sma(closes, slow)
        return a is not None and b is not None and a > b
    return strategy


def rsi_reversion(period: int = 14, low: float = 30, high: float = 55) -> Strategy:
    def strategy(history, holding):
        value = rsi([c.close for c in history[-period * 10:]], period)
        if value is None:
            return False
        return value < high if holding else value < low
    return strategy


def buy_and_hold() -> Strategy:
    return lambda history, holding: True


STRATEGIES = {"sma_cross": sma_cross, "rsi_reversion": rsi_reversion, "buy_and_hold": buy_and_hold}


def run_backtest(candles: Sequence[Candle], strategy: Strategy, interval: str,
                 capital: float = 10_000.0, costs: Costs = Costs(), start: int = 0) -> Result:
    """`start` é o primeiro candle negociável; os anteriores servem só de aquecimento."""
    if capital <= 0 or len(candles) - start < 2:
        raise ValueError("capital e dados insuficientes")
    fee = costs.fee_pct / 100
    impact = (costs.slippage_pct + costs.spread_pct / 2) / 100
    cash, qty, entry_cost, entry_time = capital, 0.0, 0.0, 0
    sold_value = bought = 0.0
    wants: dict[int, bool] = {}
    equity, trades = [], []
    for i in range(start, len(candles)):
        bar = candles[i]
        target = wants.pop(i, None)
        if target is not None:
            # Liquidez estimada pelo volume do candle anterior (já conhecido).
            cap = candles[i - 1].volume * costs.max_volume_share if i else 0.0
            if target and qty == 0:
                price = bar.open * (1 + impact)
                q = min(cash / (price * (1 + fee)), cap)
                if q > 0:
                    cost = q * price * (1 + fee)
                    cash, qty, entry_cost, entry_time, sold_value = cash - cost, q, cost, bar.open_time, 0.0
                    bought = q
            elif not target and qty > 0:
                price = bar.open * (1 - impact)
                q = min(qty, cap)
                proceeds = q * price * (1 - fee)
                cost_share = entry_cost * q / qty
                cash += proceeds
                sold_value += proceeds - cost_share
                entry_cost -= cost_share
                qty -= q
                if qty <= 1e-12:
                    original = cash - sold_value
                    trades.append(Trade(entry_time, bar.open_time, bought, sold_value,
                                        sold_value / original * 100 if original > 0 else 0.0))
                    qty = 0.0
        equity.append(cash + qty * bar.close)
        due = i + costs.latency_bars
        if due < len(candles):
            wants[due] = strategy(candles[: i + 1], qty > 0)
    return Result(equity, trades, _metrics(candles[start:], equity, trades, capital, interval, costs),
                  qty)


def _metrics(candles, equity, trades, capital, interval, costs) -> dict:
    returns = [b / a - 1 for a, b in zip([capital, *equity], equity) if a > 0]
    mean = sum(returns) / len(returns)
    std = math.sqrt(sum((r - mean) ** 2 for r in returns) / max(len(returns) - 1, 1))
    downside = math.sqrt(sum(min(r, 0) ** 2 for r in returns) / len(returns))
    yearly = math.sqrt(365 * 86_400_000 / INTERVAL_MS[interval])
    peak, drawdown = capital, 0.0
    for value in equity:
        peak = max(peak, value)
        drawdown = max(drawdown, (peak - value) / peak)
    gains = sum(t.pnl for t in trades if t.pnl > 0)
    losses = -sum(t.pnl for t in trades if t.pnl < 0)
    fee, impact = costs.fee_pct / 100, (costs.slippage_pct + costs.spread_pct / 2) / 100
    hold = (candles[-1].close * (1 - impact) * (1 - fee)) / (candles[0].open * (1 + impact) * (1 + fee))
    return {
        "net_profit": equity[-1] - capital,
        "return_pct": (equity[-1] / capital - 1) * 100,
        "buy_hold_return_pct": (hold - 1) * 100,
        "max_drawdown_pct": drawdown * 100,
        "sharpe": mean / std * yearly if std > 0 else None,
        "sortino": mean / downside * yearly if downside > 0 else None,
        "profit_factor": gains / losses if losses > 0 else None,
        "win_rate_pct": sum(t.pnl > 0 for t in trades) / len(trades) * 100 if trades else None,
        "expectancy": sum(t.pnl for t in trades) / len(trades) if trades else None,
        "trades": len(trades),
    }


def walk_forward(candles: Sequence[Candle], factory: Callable[..., Strategy], grid: list[dict],
                 interval: str, train: int, test: int, costs: Costs = Costs()) -> list[dict]:
    """Escolhe parâmetros SÓ no treino e avalia no bloco seguinte."""
    if not grid or train < 2 or test < 2:
        raise ValueError("grade ou janelas inválidas")
    folds, start = [], train
    while start + test <= len(candles):
        past = candles[start - train:start]
        best = max(grid, key=lambda p: run_backtest(past, factory(**p), interval,
                                                    costs=costs).metrics["return_pct"])
        window = candles[start - train:start + test]
        result = run_backtest(window, factory(**best), interval, costs=costs, start=train)
        folds.append({"test_start": candles[start].open_time, "params": best, **result.metrics})
        start += test
    return folds
