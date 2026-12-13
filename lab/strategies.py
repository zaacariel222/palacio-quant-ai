"""Estratégias experimentais da QUANT ARENA.

Todas operam apenas com informação disponível até o candle anterior
(sem lookahead): o sinal calculado no candle t executa no fechamento de t
e rende a partir de t+1. Ambiente de simulação; sem dinheiro real.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def macd_hist(close: pd.Series) -> pd.Series:
    macd = ema(close, 12) - ema(close, 26)
    return macd - ema(macd, 9)


class Strategy:
    name = "base"
    description = ""

    def positions(self, frame: pd.DataFrame) -> np.ndarray:
        """Posição-alvo por candle: 1 comprado, 0 fora, -1 vendido (simulado)."""
        raise NotImplementedError


class BuyAndHold(Strategy):
    name = "buy_and_hold"
    description = "Referência simples: compra no início e mantém."

    def positions(self, frame):
        return np.ones(len(frame))


class EmaCrossover(Strategy):
    name = "ema_crossover"
    description = "EMA9 acima da EMA21 = comprado; abaixo = fora."

    def positions(self, frame):
        e9, e21 = ema(frame["close"], 9), ema(frame["close"], 21)
        return (e9 > e21).astype(float).to_numpy()


class RsiMeanReversion(Strategy):
    name = "rsi_mean_reversion"
    description = "Compra RSI<30, sai RSI>55 (reversão à média)."

    def positions(self, frame):
        r = rsi(frame["close"]).to_numpy()
        pos = np.zeros(len(frame))
        holding = 0.0
        for i, v in enumerate(r):
            if np.isnan(v):
                pos[i] = 0.0
                continue
            if holding == 0.0 and v < 30:
                holding = 1.0
            elif holding == 1.0 and v > 55:
                holding = 0.0
            pos[i] = holding
        return pos


class MacdTrend(Strategy):
    name = "macd_trend"
    description = "Histograma MACD positivo = comprado."

    def positions(self, frame):
        return (macd_hist(frame["close"]) > 0).astype(float).to_numpy()


class TrendGateReplica(Strategy):
    """Réplica da regra atual do sistema: alinhamento multiperíodo de alta
    (15m/1h/4h/1d via reamostragem do 1h) E RSI<70. Sem caminho de venda."""

    name = "trend_gate_replica"
    description = "Réplica da porta de decisão atual (TREND alinhado + RSI<70)."

    def positions(self, frame):
        close = frame["close"]
        # Aproxima períodos maiores reamostrando o 1h: 4h=4, 1d=24 candles.
        dirs = {}
        for label, factor in (("1h", 1), ("4h", 4), ("1d", 24)):
            sampled = close.iloc[::factor]
            e9, e21 = ema(sampled, 9), ema(sampled, 21)
            up = (e9 > e21).reindex(close.index, method="ffill").fillna(False)
            dirs[label] = up.to_numpy()
        aligned_up = dirs["1h"] & dirs["4h"] & dirs["1d"]
        r = rsi(close).to_numpy()
        return np.where(aligned_up & (r < 70), 1.0, 0.0)


class TrendGateRelaxed(Strategy):
    """Variante experimental: maioria dos períodos em alta (2 de 3) e RSI<70."""

    name = "trend_gate_relaxed"
    description = "Variante: 2 de 3 períodos em alta + RSI<70."

    def positions(self, frame):
        close = frame["close"]
        votes = np.zeros(len(frame))
        for factor in (1, 4, 24):
            sampled = close.iloc[::factor]
            up = (ema(sampled, 9) > ema(sampled, 21)).reindex(close.index, method="ffill").fillna(False)
            votes += up.to_numpy().astype(float)
        r = rsi(close).to_numpy()
        return np.where((votes >= 2) & (r < 70), 1.0, 0.0)


class RandomBaseline(Strategy):
    name = "random_baseline"
    description = "Controle negativo: posição aleatória reprodutível (seed fixa)."

    def positions(self, frame):
        rng = np.random.default_rng(7)
        return rng.integers(0, 2, size=len(frame)).astype(float)


ALL_STRATEGIES: list[Strategy] = [
    BuyAndHold(), EmaCrossover(), RsiMeanReversion(), MacdTrend(),
    TrendGateReplica(), TrendGateRelaxed(), RandomBaseline(),
]
