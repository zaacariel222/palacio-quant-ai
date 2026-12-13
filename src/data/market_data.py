"""Provedores de dados de mercado.

- SyntheticMarketData: gerador determinístico (seed fixa) para simulação e testes.
  Os dados são rotulados como "simulated" em toda evidência.
- BinancePublicData: candles públicos da Binance (sem credenciais) via REST.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from core.schemas import Candle, MarketSnapshot


def candles_to_frame(snapshot: MarketSnapshot) -> pd.DataFrame:
    rows = [
        {
            "timestamp": c.timestamp,
            "open": c.open,
            "high": c.high,
            "low": c.low,
            "close": c.close,
            "volume": c.volume,
        }
        for c in snapshot.candles
    ]
    return pd.DataFrame(rows)


class SyntheticMarketData:
    """Movimento browniano geométrico com regimes — apenas para simulação."""

    def __init__(self, seed: int = 7) -> None:
        self.seed = seed

    def get_snapshot(self, symbol: str = "BTCUSDT", n_candles: int = 200, start_price: float = 65_000.0) -> MarketSnapshot:
        rng = np.random.default_rng(self.seed)
        drift = 0.0004
        vol = 0.012
        shocks = rng.normal(drift, vol, n_candles)
        # Regime de volatilidade no terço final para exercitar os agentes.
        shocks[-40:] = rng.normal(-0.0008, 0.02, 40)
        closes = start_price * np.cumprod(1 + shocks)
        now = datetime.now(timezone.utc)
        candles: list[Candle] = []
        prev = start_price
        for i, close in enumerate(closes):
            open_ = prev
            high = max(open_, close) * (1 + abs(rng.normal(0, 0.002)))
            low = min(open_, close) * (1 - abs(rng.normal(0, 0.002)))
            volume = float(abs(rng.normal(1200, 300)) * (1 + abs(shocks[i]) * 30))
            candles.append(
                Candle(
                    timestamp=now - timedelta(hours=n_candles - i),
                    open=float(open_), high=float(high), low=float(low),
                    close=float(close), volume=volume,
                )
            )
            prev = float(close)
        return MarketSnapshot(symbol=symbol, candles=candles, source="simulated")


class BinancePublicData:
    """Candles públicos (klines) sem credenciais. Requer rede."""

    def __init__(self, base_url: str = "https://api.binance.com") -> None:
        self.base_url = base_url.rstrip("/")

    def get_snapshot(self, symbol: str = "BTCUSDT", interval: str = "1h", limit: int = 200) -> MarketSnapshot:
        import httpx

        resp = httpx.get(
            f"{self.base_url}/api/v3/klines",
            params={"symbol": symbol, "interval": interval, "limit": limit},
            timeout=30.0,
        )
        resp.raise_for_status()
        candles = [
            Candle(
                timestamp=datetime.fromtimestamp(row[0] / 1000, tz=timezone.utc),
                open=float(row[1]), high=float(row[2]), low=float(row[3]),
                close=float(row[4]), volume=float(row[5]),
            )
            for row in resp.json()
        ]
        return MarketSnapshot(symbol=symbol, candles=candles, source="binance_public")
