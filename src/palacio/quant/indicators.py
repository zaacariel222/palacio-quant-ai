"""Indicadores determinísticos. Retornam None quando faltam dados."""
from typing import Sequence


def sma(values: Sequence[float], period: int) -> float | None:
    _check(period)
    if len(values) < period:
        return None
    return sum(values[-period:]) / period


def ema(values: Sequence[float], period: int) -> float | None:
    _check(period)
    if len(values) < period:
        return None
    result = sum(values[:period]) / period
    alpha = 2 / (period + 1)
    for value in values[period:]:
        result += alpha * (value - result)
    return result


def rsi(closes: Sequence[float], period: int = 14) -> float | None:
    """RSI com suavização de Wilder."""
    _check(period)
    if len(closes) <= period:
        return None
    changes = [b - a for a, b in zip(closes, closes[1:])]
    gain = sum(max(c, 0) for c in changes[:period]) / period
    loss = sum(max(-c, 0) for c in changes[:period]) / period
    for c in changes[period:]:
        gain = (gain * (period - 1) + max(c, 0)) / period
        loss = (loss * (period - 1) + max(-c, 0)) / period
    if loss == 0:
        return 50.0 if gain == 0 else 100.0
    return 100 - 100 / (1 + gain / loss)


def atr(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float],
        period: int = 14) -> float | None:
    """Average True Range com suavização de Wilder."""
    _check(period)
    if not len(highs) == len(lows) == len(closes):
        raise ValueError("séries com tamanhos diferentes")
    if len(closes) <= period:
        return None
    ranges = [
        max(h - l, abs(h - prev), abs(l - prev))
        for h, l, prev in zip(highs[1:], lows[1:], closes)
    ]
    result = sum(ranges[:period]) / period
    for r in ranges[period:]:
        result = (result * (period - 1) + r) / period
    return result


def _check(period: int) -> None:
    if period < 1:
        raise ValueError("period deve ser >= 1")
