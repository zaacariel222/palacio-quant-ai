"""Cliente REST público da Binance com rate limit, cache e validação.

Sem chaves: apenas endpoints públicos de dados de mercado.
- Rate limiter por peso (weight) com orçamento conservador por minuto.
- Cache TTL por endpoint para evitar chamadas desnecessárias.
- Validação estrutural de candles e orderbook antes do uso.
- Respeita proxy/CA do ambiente (HTTPS_PROXY, SSL_CERT_FILE) sem depender
  do parsing de NO_PROXY do httpx.
"""
from __future__ import annotations

import os
import time
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from core.schemas import Candle, MarketSnapshot

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT",
           "ADAUSDT", "DOGEUSDT", "LINKUSDT", "AVAXUSDT", "LTCUSDT"]
TIMEFRAMES = ["1m", "5m", "15m", "30m", "1h", "4h", "1d"]

WEIGHTS = {"klines": 2, "depth": 5, "ticker24": 2, "book_ticker": 2, "ping": 1}


class RateLimiter:
    """Orçamento de peso por minuto deslizante (padrão conservador: 1000/min)."""

    def __init__(self, budget_per_minute: int = 1000) -> None:
        self.budget = budget_per_minute
        self._events: list[tuple[float, int]] = []

    def acquire(self, weight: int) -> None:
        now = time.time()
        self._events = [(t, w) for t, w in self._events if now - t < 60]
        used = sum(w for _, w in self._events)
        if used + weight > self.budget:
            wait = 60 - (now - self._events[0][0]) if self._events else 1.0
            time.sleep(max(wait, 0.05))
            return self.acquire(weight)
        self._events.append((now, weight))

    @property
    def used_weight(self) -> int:
        now = time.time()
        return sum(w for t, w in self._events if now - t < 60)


class TTLCache:
    def __init__(self) -> None:
        self._store: dict[str, tuple[float, Any]] = {}

    def get(self, key: str, ttl_seconds: float) -> Optional[Any]:
        item = self._store.get(key)
        if item and time.time() - item[0] < ttl_seconds:
            return item[1]
        return None

    def set(self, key: str, value: Any) -> None:
        self._store[key] = (time.time(), value)


def validate_candles(candles: list[Candle]) -> list[str]:
    problems = []
    prev_ts = None
    for c in candles:
        if c.high < max(c.open, c.close) or c.low > min(c.open, c.close):
            problems.append(f"candle inconsistente em {c.timestamp.isoformat()}")
        if c.volume < 0 or c.close <= 0:
            problems.append(f"valor inválido em {c.timestamp.isoformat()}")
        if prev_ts and c.timestamp <= prev_ts:
            problems.append("timestamps fora de ordem")
        prev_ts = c.timestamp
    return problems


class BinanceRestClient:
    def __init__(self, base_url: str = "https://data-api.binance.vision", budget_per_minute: int = 1000) -> None:
        self.base_url = base_url.rstrip("/")
        self.limiter = RateLimiter(budget_per_minute)
        self.cache = TTLCache()
        proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
        ca = os.environ.get("SSL_CERT_FILE")
        self._client = httpx.Client(trust_env=False, proxy=proxy, verify=ca or True, timeout=30.0)
        self.last_weight_header: Optional[str] = None

    def _get(self, path: str, params: dict, weight_key: str, cache_ttl: float = 0) -> Any:
        key = f"{path}?{sorted(params.items())}"
        if cache_ttl:
            cached = self.cache.get(key, cache_ttl)
            if cached is not None:
                return cached
        self.limiter.acquire(WEIGHTS.get(weight_key, 1))
        resp = self._client.get(f"{self.base_url}{path}", params=params)
        self.last_weight_header = resp.headers.get("x-mbx-used-weight-1m")
        if resp.status_code == 429:
            raise RuntimeError("Binance rate limit (429): pausar coletas.")
        resp.raise_for_status()
        data = resp.json()
        if cache_ttl:
            self.cache.set(key, data)
        return data

    def ping(self) -> bool:
        self._get("/api/v3/ping", {}, "ping")
        return True

    def klines(self, symbol: str, interval: str = "1h", limit: int = 200) -> MarketSnapshot:
        rows = self._get("/api/v3/klines", {"symbol": symbol, "interval": interval, "limit": limit}, "klines", cache_ttl=20)
        candles = [
            Candle(
                timestamp=datetime.fromtimestamp(r[0] / 1000, tz=timezone.utc),
                open=float(r[1]), high=float(r[2]), low=float(r[3]),
                close=float(r[4]), volume=float(r[5]),
            )
            for r in rows
        ]
        problems = validate_candles(candles)
        if problems:
            raise ValueError(f"Candles inválidos para {symbol}/{interval}: {problems[:3]}")
        return MarketSnapshot(symbol=symbol, candles=candles, source="binance_rest")

    def depth(self, symbol: str, limit: int = 20) -> dict:
        data = self._get("/api/v3/depth", {"symbol": symbol, "limit": limit}, "depth", cache_ttl=2)
        bids = [(float(p), float(q)) for p, q in data["bids"]]
        asks = [(float(p), float(q)) for p, q in data["asks"]]
        if not bids or not asks or bids[0][0] >= asks[0][0]:
            raise ValueError(f"Orderbook inválido para {symbol}")
        bid_vol = sum(q for _, q in bids)
        ask_vol = sum(q for _, q in asks)
        spread_pct = (asks[0][0] - bids[0][0]) / bids[0][0] * 100
        return {
            "symbol": symbol, "bid": bids[0][0], "ask": asks[0][0],
            "bid_volume": bid_vol, "ask_volume": ask_vol,
            "spread_pct": spread_pct,
            "imbalance": (bid_vol - ask_vol) / max(bid_vol + ask_vol, 1e-9),
            "liquidity_usd": sum(p * q for p, q in bids + asks),
            "source": "binance_rest",
        }

    def ticker_24h(self, symbol: str) -> dict:
        d = self._get("/api/v3/ticker/24hr", {"symbol": symbol}, "ticker24", cache_ttl=15)
        return {
            "symbol": symbol,
            "last_price": float(d["lastPrice"]),
            "price_change_pct_24h": float(d["priceChangePercent"]),
            "volume_24h": float(d["volume"]),
            "quote_volume_24h": float(d["quoteVolume"]),
            "high_24h": float(d["highPrice"]),
            "low_24h": float(d["lowPrice"]),
            "source": "binance_rest",
        }
