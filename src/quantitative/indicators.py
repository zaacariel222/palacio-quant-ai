"""Indicadores técnicos determinísticos (NumPy/Pandas).

Nenhum valor é inventado: séries curtas demais retornam NaN/None de forma
explícita, e os agentes devem declarar dados ausentes nesse caso.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window=window, min_periods=window).mean()


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False, min_periods=span).mean()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    macd_line = ema(close, fast) - ema(close, slow)
    signal_line = macd_line.ewm(span=signal, adjust=False, min_periods=signal).mean()
    return pd.DataFrame({"macd": macd_line, "signal": signal_line, "histogram": macd_line - signal_line})


def true_range(df: pd.DataFrame) -> pd.Series:
    prev_close = df["close"].shift(1)
    ranges = pd.concat(
        [df["high"] - df["low"], (df["high"] - prev_close).abs(), (df["low"] - prev_close).abs()], axis=1
    )
    return ranges.max(axis=1)


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    return true_range(df).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def vwap(df: pd.DataFrame) -> pd.Series:
    typical = (df["high"] + df["low"] + df["close"]) / 3.0
    cumulative = (typical * df["volume"]).cumsum()
    volume_cum = df["volume"].cumsum().replace(0, np.nan)
    return cumulative / volume_cum


def bollinger_bands(close: pd.Series, window: int = 20, num_std: float = 2.0) -> pd.DataFrame:
    mid = sma(close, window)
    std = close.rolling(window=window, min_periods=window).std()
    return pd.DataFrame({"middle": mid, "upper": mid + num_std * std, "lower": mid - num_std * std})


def obv(df: pd.DataFrame) -> pd.Series:
    direction = np.sign(df["close"].diff()).fillna(0)
    return (direction * df["volume"]).cumsum()


def adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    up = df["high"].diff()
    down = -df["low"].diff()
    plus_dm = pd.Series(np.where((up > down) & (up > 0), up, 0.0), index=df.index)
    minus_dm = pd.Series(np.where((down > up) & (down > 0), down, 0.0), index=df.index)
    tr = true_range(df)
    atr_s = tr.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    plus_di = 100 * plus_dm.ewm(alpha=1 / period, adjust=False, min_periods=period).mean() / atr_s.replace(0, np.nan)
    minus_di = 100 * minus_dm.ewm(alpha=1 / period, adjust=False, min_periods=period).mean() / atr_s.replace(0, np.nan)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    return dx.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def fibonacci_retracement(high: float, low: float) -> dict[str, float]:
    diff = high - low
    return {f"{lvl:.3f}": high - diff * lvl for lvl in (0.0, 0.236, 0.382, 0.5, 0.618, 0.786, 1.0)}


def volume_profile(df: pd.DataFrame, bins: int = 24) -> pd.DataFrame:
    prices = df["close"].to_numpy(dtype=float)
    volumes = df["volume"].to_numpy(dtype=float)
    hist, edges = np.histogram(prices, bins=bins, weights=volumes)
    centers = (edges[:-1] + edges[1:]) / 2
    return pd.DataFrame({"price": centers, "volume": hist})


def support_resistance(df: pd.DataFrame, window: int = 20) -> dict[str, float]:
    recent = df.tail(window)
    return {"support": float(recent["low"].min()), "resistance": float(recent["high"].max())}


def compute_all(df: pd.DataFrame) -> dict[str, float | None]:
    """Resumo dos indicadores no último candle (None quando não calculável)."""
    if df.empty:
        return {}
    close = df["close"]
    out: dict[str, float | None] = {}

    def last(s: pd.Series) -> float | None:
        v = s.iloc[-1]
        return None if pd.isna(v) else float(v)

    out["rsi_14"] = last(rsi(close))
    m = macd(close)
    out["macd"] = last(m["macd"])
    out["macd_signal"] = last(m["signal"])
    out["macd_histogram"] = last(m["histogram"])
    out["ema_9"] = last(ema(close, 9))
    out["ema_21"] = last(ema(close, 21))
    out["sma_50"] = last(sma(close, 50))
    out["atr_14"] = last(atr(df))
    out["vwap"] = last(vwap(df))
    bb = bollinger_bands(close)
    out["bb_upper"] = last(bb["upper"])
    out["bb_middle"] = last(bb["middle"])
    out["bb_lower"] = last(bb["lower"])
    out["obv"] = last(obv(df))
    out["adx_14"] = last(adx(df))
    sr = support_resistance(df)
    out.update(sr)
    out["last_price"] = float(close.iloc[-1])
    out["volatility_pct"] = float(close.pct_change().tail(20).std() * 100) if len(close) > 20 else None
    return out
