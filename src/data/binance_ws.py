"""Cliente WebSocket público da Binance com reconexão automática.

Streams combinados: bookTicker (preço/spread em tempo real) e kline_15m
(fechamento de candles como gatilho de ciclo) para os 10 símbolos.
O estado da conexão alimenta o monitor de integridade: desconectado ou
sem mensagens recentes = dados desatualizados = operações bloqueadas.
"""
from __future__ import annotations

import asyncio
import json
import os
import ssl
from datetime import datetime, timezone
from typing import Awaitable, Callable, Optional

from .binance_rest import SYMBOLS

MessageHandler = Callable[[dict], Awaitable[None]]


def build_stream_url(symbols: list[str] | None = None, kline_interval: str = "15m") -> str:
    symbols = symbols or SYMBOLS
    streams = []
    for s in symbols:
        streams.append(f"{s.lower()}@bookTicker")
        streams.append(f"{s.lower()}@kline_{kline_interval}")
    return "wss://data-stream.binance.vision/stream?streams=" + "/".join(streams)


def parse_message(raw: str) -> Optional[dict]:
    """Normaliza mensagens do stream combinado. Retorna None se inválida."""
    try:
        payload = json.loads(raw)
        data = payload.get("data", payload)
        event = data.get("e")
        if event == "bookTicker" or ("b" in data and "a" in data and "s" in data):
            return {
                "type": "book_ticker",
                "symbol": data["s"],
                "bid": float(data["b"]), "ask": float(data["a"]),
                "bid_qty": float(data.get("B", 0)), "ask_qty": float(data.get("A", 0)),
                "at": datetime.now(timezone.utc),
            }
        if event == "kline":
            k = data["k"]
            return {
                "type": "kline",
                "symbol": data["s"],
                "interval": k["i"],
                "closed": bool(k["x"]),
                "open": float(k["o"]), "high": float(k["h"]), "low": float(k["l"]),
                "close": float(k["c"]), "volume": float(k["v"]),
                "at": datetime.now(timezone.utc),
            }
    except (ValueError, KeyError, TypeError):
        return None
    return None


class BinanceWSClient:
    def __init__(self, on_message: MessageHandler, url: Optional[str] = None) -> None:
        self.on_message = on_message
        self.url = url or build_stream_url()
        self.connected = False
        self.last_message_at: Optional[datetime] = None
        self.reconnects = 0
        self._stop = False

    @property
    def healthy(self) -> bool:
        if not self.connected or self.last_message_at is None:
            return False
        age = (datetime.now(timezone.utc) - self.last_message_at).total_seconds()
        return age < 30

    async def run(self) -> None:
        import websockets

        proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
        ca = os.environ.get("SSL_CERT_FILE")
        ssl_ctx = ssl.create_default_context(cafile=ca) if ca else None
        backoff = 1.0
        while not self._stop:
            try:
                async with websockets.connect(
                    self.url, proxy=proxy, ssl=ssl_ctx,
                    open_timeout=30, ping_interval=20, ping_timeout=20,
                ) as ws:
                    self.connected = True
                    backoff = 1.0
                    async for raw in ws:
                        self.last_message_at = datetime.now(timezone.utc)
                        msg = parse_message(raw)
                        if msg is not None:
                            await self.on_message(msg)
                        if self._stop:
                            break
            except asyncio.CancelledError:
                break
            except Exception:
                self.connected = False
                self.reconnects += 1
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 60.0)
        self.connected = False

    def stop(self) -> None:
        self._stop = True
