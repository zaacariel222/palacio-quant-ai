"""Verificação de autenticidade e consistência dos dados de mercado.

Validações executadas a cada ciclo:
- relógio do servidor Binance vs. relógio local (desvio máximo tolerado);
- frescor: último candle alinhado ao horário do servidor;
- continuidade: sem buracos na sequência de candles;
- consistência cruzada: preço do ticker vs. fechamento do último candle
  vs. meio do livro (WebSocket), com tolerância percentual;
- saltos anormais de preço entre candles consecutivos.
Qualquer falha reprova a integridade e bloqueia operações simuladas.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Optional

from core.schemas import MarketSnapshot

from .binance_rest import BinanceRestClient
from .market_store import INTERVAL_SECONDS

MAX_CLOCK_SKEW_SECONDS = 10.0
MAX_PRICE_DIVERGENCE_PCT = 0.5
MAX_CANDLE_JUMP_PCT = 25.0


def server_clock_skew_seconds(client: BinanceRestClient) -> float:
    t0 = time.time()
    data = client._get("/api/v3/time", {}, "ping")
    t1 = time.time()
    server_s = data["serverTime"] / 1000.0
    return abs((t0 + t1) / 2 - server_s)


def check_candle_continuity(snapshot: MarketSnapshot, interval: str) -> list[str]:
    problems = []
    step = INTERVAL_SECONDS.get(interval, 3600)
    candles = snapshot.candles
    for prev, cur in zip(candles, candles[1:]):
        gap = (cur.timestamp - prev.timestamp).total_seconds()
        if gap != step:
            problems.append(f"buraco de {gap:.0f}s entre candles (esperado {step}s)")
        if prev.close > 0:
            jump = abs(cur.close / prev.close - 1) * 100
            if jump > MAX_CANDLE_JUMP_PCT:
                problems.append(f"salto anormal de {jump:.1f}% entre candles")
    return problems


def check_price_consistency(
    snapshot: MarketSnapshot,
    ticker_price: Optional[float] = None,
    ws_mid: Optional[float] = None,
) -> list[str]:
    problems = []
    last = snapshot.last_price
    if last is None:
        return ["snapshot sem candles"]
    for name, price in (("ticker", ticker_price), ("websocket", ws_mid)):
        if price:
            divergence = abs(price / last - 1) * 100
            if divergence > MAX_PRICE_DIVERGENCE_PCT:
                problems.append(f"divergência {name} vs candle: {divergence:.3f}%")
    return problems


def check_freshness(snapshot: MarketSnapshot, interval: str, server_now: Optional[datetime] = None) -> list[str]:
    if not snapshot.candles:
        return ["snapshot sem candles"]
    now = server_now or datetime.now(timezone.utc)
    step = INTERVAL_SECONDS.get(interval, 3600)
    last_open = snapshot.candles[-1].timestamp
    age = (now - last_open).total_seconds()
    if age > step * 2.5:
        return [f"último candle de {interval} com {age:.0f}s de idade (limite {step * 2.5:.0f}s)"]
    return []


def verify_market_data(
    client: BinanceRestClient,
    snapshot: MarketSnapshot,
    interval: str = "1h",
    ticker_price: Optional[float] = None,
    ws_mid: Optional[float] = None,
) -> dict:
    problems: list[str] = []
    skew = server_clock_skew_seconds(client)
    if skew > MAX_CLOCK_SKEW_SECONDS:
        problems.append(f"desvio de relógio local vs servidor: {skew:.1f}s")
    problems += check_candle_continuity(snapshot, interval)
    problems += check_price_consistency(snapshot, ticker_price, ws_mid)
    problems += check_freshness(snapshot, interval)
    return {
        "ok": not problems,
        "problems": problems,
        "clock_skew_seconds": round(skew, 3),
        "symbol": snapshot.symbol,
        "source": snapshot.source,
        "last_price": snapshot.last_price,
        "last_candle_open": snapshot.candles[-1].timestamp.isoformat() if snapshot.candles else None,
        "candles": len(snapshot.candles),
    }
