"""Cotações em tempo real pelo WebSocket público da Binance (portado do Muse e corrigido).

Correções: o original passava `ssl=None`, recusado pelas versões atuais de `websockets`; engolia a
exceção sem registrá-la; continuava "conectado" depois de um encerramento limpo; e processava o
ciclo dentro do leitor, parando a leitura. Aqui o leitor roda em thread própria e usa o horário da
corretora (campo `E`), não o de chegada.
"""
import asyncio
import json
import logging
import math
import threading
import time
from datetime import datetime, timezone
from typing import Callable

log = logging.getLogger("palacio")

STREAM_URL = "wss://data-stream.binance.vision/stream?streams="


def stream_url(symbols, interval: str) -> str:
    return STREAM_URL + "/".join(f"{s.lower()}@{kind}" for s in symbols
                                 for kind in ("miniTicker", f"kline_{interval}"))


def parse_message(raw: str | bytes) -> dict | None:
    """Mensagem normalizada, ou None se não for reconhecida ou tiver números inválidos."""
    try:
        data = json.loads(raw)["data"]
        if data["e"] == "24hrMiniTicker":
            price = float(data["c"])
            if not (math.isfinite(price) and price > 0):
                return None
            return {"type": "price", "symbol": data["s"], "price": data["c"], "at_ms": int(data["E"])}
        if data["e"] == "kline":
            return {"type": "kline", "symbol": data["s"], "interval": data["k"]["i"],
                    "closed": data["k"]["x"] is True, "open_time": int(data["k"]["t"])}
    except (ValueError, KeyError, TypeError):
        return None
    return None


class MarketStream:
    def __init__(self, symbols, interval: str, on_close: Callable[[str], None], url: str | None = None,
                 connect=None, sleep=asyncio.sleep):
        self.url, self._on_close = url or stream_url(symbols, interval), on_close
        self._connect, self._sleep = connect, sleep
        self._ticks: dict[str, tuple[str, int]] = {}
        self.connected, self.reconnects, self.last_error = False, 0, ""
        self._last_message = 0.0
        self._stop = threading.Event()

    @property
    def healthy(self) -> bool:
        return self.connected and time.monotonic() - self._last_message < 30

    def tick(self, symbol: str, max_age: float = 10.0) -> tuple[str, datetime] | None:
        """(preço, horário da corretora), só se recente."""
        found = self._ticks.get(symbol)
        if not found or not self.healthy or time.time() - found[1] / 1000 > max_age:
            return None
        return found[0], datetime.fromtimestamp(found[1] / 1000, timezone.utc)

    def handle(self, raw) -> None:
        self._last_message = time.monotonic()
        message = parse_message(raw)
        if message and message["type"] == "price":
            self._ticks[message["symbol"]] = (message["price"], message["at_ms"])
        elif message and message["closed"]:
            self._on_close(message["symbol"])

    async def run(self) -> None:
        connect = self._connect
        if connect is None:
            import websockets
            connect = lambda url: websockets.connect(url, open_timeout=20, ping_interval=20, ping_timeout=20)
        delay = 1.0
        while not self._stop.is_set():
            try:
                async with connect(self.url) as socket:
                    self.connected, self.last_error, delay = True, "", 1.0
                    async for raw in socket:
                        self.handle(raw)
                        if self._stop.is_set():
                            return
                self.last_error = "conexão encerrada pela corretora"
            except Exception as exc:
                self.last_error = f"{type(exc).__name__}: {exc}"[:200]
                log.warning("stream da Binance caiu: %s", self.last_error)
            finally:
                self.connected = False
            self.reconnects += 1
            await self._sleep(delay)
            delay = min(delay * 2, 60.0)

    def start(self) -> None:
        threading.Thread(target=lambda: asyncio.run(self.run()), daemon=True, name="stream").start()

    def stop(self) -> None:
        self._stop.set()
