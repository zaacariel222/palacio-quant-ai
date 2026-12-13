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


# ---- portados da implementação do Muse (b1fbfcf), com sementes clássicas (SMA/Wilder) ----

def _ema_series(values: Sequence[float], period: int) -> list[float]:
    alpha, out = 2 / (period + 1), [sum(values[:period]) / period]
    for value in values[period:]:
        out.append(out[-1] + alpha * (value - out[-1]))
    return out


def macd(closes: Sequence[float], fast: int = 12, slow: int = 26, signal: int = 9) -> dict | None:
    if len(closes) < slow + signal - 1:
        return None
    a, b = _ema_series(closes, fast), _ema_series(closes, slow)
    line = [x - y for x, y in zip(a[slow - fast:], b)]
    sig = _ema_series(line, signal)[-1]
    return {"macd": line[-1], "signal": sig, "histogram": line[-1] - sig}


def bollinger(closes: Sequence[float], period: int = 20, width: float = 2.0) -> dict | None:
    middle = sma(closes, period)
    if middle is None or period < 2:
        return None
    std = (sum((c - middle) ** 2 for c in closes[-period:]) / (period - 1)) ** 0.5
    return {"lower": middle - width * std, "middle": middle, "upper": middle + width * std}


def obv(closes: Sequence[float], volumes: Sequence[float]) -> float | None:
    if len(closes) < 2:
        return None
    return sum(v if b > a else -v if b < a else 0 for a, b, v in zip(closes, closes[1:], volumes[1:]))


def vwap(highs, lows, closes, volumes, period: int = 24) -> float | None:
    """VWAP dos últimos `period` candles (janela móvel explícita)."""
    _check(period)
    total = sum(volumes[-period:])
    if len(closes) < period or total == 0:
        return None
    return sum((h + l + c) / 3 * v for h, l, c, v in zip(
        highs[-period:], lows[-period:], closes[-period:], volumes[-period:])) / total


def adx(highs, lows, closes, period: int = 14) -> float | None:
    _check(period)
    if len(closes) < 2 * period:
        return None
    rows = []
    for i in range(1, len(closes)):
        up, down = highs[i] - highs[i - 1], lows[i - 1] - lows[i]
        rows.append((max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1])),
                     up if up > down and up > 0 else 0.0, down if down > up and down > 0 else 0.0))
    smooth = [sum(r[k] for r in rows[:period]) for k in range(3)]
    dx = []
    for i in range(period - 1, len(rows)):
        if i >= period:
            smooth = [s - s / period + rows[i][k] for k, s in enumerate(smooth)]
        plus, minus = smooth[1], smooth[2]
        dx.append(100 * abs(plus - minus) / (plus + minus) if plus + minus else 0.0)
    result = sum(dx[:period]) / period
    for value in dx[period:]:
        result = (result * (period - 1) + value) / period
    return result


def fibonacci(high: float, low: float) -> dict[str, float]:
    return {f"{level:.3f}": high - (high - low) * level
            for level in (0.0, 0.236, 0.382, 0.5, 0.618, 0.786, 1.0)}


def volume_profile(closes, volumes, bins: int = 24) -> list[tuple[float, float]] | None:
    """(preço central, volume) por faixa; aproximação pelo preço de fechamento."""
    _check(bins)
    if not closes or max(closes) == min(closes):
        return None
    low, width = min(closes), (max(closes) - min(closes)) / bins
    totals = [0.0] * bins
    for price, volume in zip(closes, volumes):
        totals[min(int((price - low) / width), bins - 1)] += volume
    return [(low + width * (i + 0.5), total) for i, total in enumerate(totals)]
