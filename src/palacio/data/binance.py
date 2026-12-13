"""Coletor de candles PÚBLICOS da Binance (sem chaves), com cache no banco."""
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Callable

from palacio.db import Database
from palacio.schemas import Frozen

BASE_URL = "https://data-api.binance.vision"
SYMBOLS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT")
INTERVAL_MS = {"1m": 60_000, "5m": 300_000, "15m": 900_000,
               "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}
PAGE = 1000
MAX_WEIGHT_PER_MINUTE = 4000  # margem abaixo do limite publicado pela Binance


class MarketDataError(RuntimeError):
    pass


class Candle(Frozen):
    open_time: int  # ms UTC
    open: float
    high: float
    low: float
    close: float
    volume: float

    def valid(self, step: int) -> bool:
        prices = (self.open, self.high, self.low, self.close)
        return (all(math.isfinite(v) and v > 0 for v in prices)
                and math.isfinite(self.volume) and self.volume >= 0
                and self.high >= max(prices) and self.low <= min(prices)
                and self.open_time % step == 0)


Transport = Callable[[str, float], tuple[int, dict, bytes]]


def http_get(url: str, timeout: float) -> tuple[int, dict, bytes]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()


class BinanceClient:
    def __init__(self, transport: Transport = http_get, sleep=time.sleep,
                 base_url: str = BASE_URL, retries: int = 4):
        self._transport, self._sleep = transport, sleep
        self.base_url, self._retries = base_url, retries

    def _get(self, path: str, params: dict):
        url = f"{self.base_url}{path}?{urllib.parse.urlencode(params)}"
        last = "sem resposta"
        for attempt in range(self._retries):
            try:
                status, headers, body = self._transport(url, 15.0)
            except OSError as exc:
                last = str(exc)
                self._sleep(2 ** attempt)
                continue
            if status == 200:
                if int(headers.get("x-mbx-used-weight-1m", 0)) >= MAX_WEIGHT_PER_MINUTE:
                    self._sleep(60)
                try:
                    return json.loads(body)
                except ValueError as exc:
                    raise MarketDataError("resposta não é JSON") from exc
            last = f"HTTP {status}"
            if status == 418:  # IP banido: insistir piora
                raise MarketDataError("IP bloqueado pela Binance (418)")
            if status == 429:
                self._sleep(float(headers.get("retry-after", 60)))
            elif status >= 500:
                self._sleep(2 ** attempt)
            else:
                raise MarketDataError(last)
        raise MarketDataError(f"Binance indisponível: {last}")

    def klines(self, symbol: str, interval: str, start_ms: int, end_ms: int) -> list[list]:
        return self._get("/api/v3/klines", {"symbol": symbol, "interval": interval,
                         "startTime": start_ms, "endTime": end_ms, "limit": PAGE})

    def depth(self, symbol: str, limit: int = 100) -> dict:
        data = self._get("/api/v3/depth", {"symbol": symbol, "limit": limit})
        return {"bids": data["bids"], "asks": data["asks"]}

    def clock_skew(self) -> float:
        """Relógio local menos o da corretora, em segundos (descontada metade da ida e volta)."""
        before = time.time()
        server = self._get("/api/v3/time", {})["serverTime"] / 1000
        return (before + time.time()) / 2 - server

    def price(self, symbol: str) -> float:
        value = float(self._get("/api/v3/ticker/price", {"symbol": symbol})["price"])
        if not (math.isfinite(value) and value > 0):
            raise MarketDataError("preço inválido")
        return value


class CandleCache:
    def __init__(self, target="data/market.db"):
        self.db = target if isinstance(target, Database) else Database(target)
        self.db.migrate(("CREATE TABLE IF NOT EXISTS candles(symbol TEXT, interval TEXT, "
                         "open_time BIGINT, open DOUBLE PRECISION, high DOUBLE PRECISION, "
                         "low DOUBLE PRECISION, close DOUBLE PRECISION, volume DOUBLE PRECISION, "
                         "source TEXT, fetched_at TEXT, PRIMARY KEY(symbol, interval, open_time))",))

    def save(self, symbol, interval, candles, source) -> None:
        stamp = datetime.now(timezone.utc).isoformat()
        with self.db.transaction():
            for c in candles:
                self.db.execute(
                    "INSERT INTO candles VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(symbol, interval, open_time) "
                    "DO UPDATE SET open=excluded.open, high=excluded.high, low=excluded.low, "
                    "close=excluded.close, volume=excluded.volume, source=excluded.source, "
                    "fetched_at=excluded.fetched_at",
                    (symbol, interval, c.open_time, c.open, c.high, c.low, c.close, c.volume, source, stamp))

    def load(self, symbol, interval, limit: int | None = None) -> list[Candle]:
        rows = self.db.execute(
            "SELECT open_time,open,high,low,close,volume FROM candles WHERE symbol=? AND interval=? "
            "ORDER BY open_time DESC LIMIT ?", (symbol, interval, limit or 10_000_000))
        return [Candle(**dict(zip(Candle.model_fields, r))) for r in reversed(rows)]


def find_gaps(candles: list[Candle], interval: str) -> list[tuple[int, int]]:
    """Intervalos ausentes como (primeiro_ms_faltante, último_ms_faltante)."""
    step = INTERVAL_MS[interval]
    return [(a.open_time + step, b.open_time - step)
            for a, b in zip(candles, candles[1:]) if b.open_time - a.open_time > step]


class SyncResult(Frozen):
    symbol: str
    interval: str
    received: int
    rejected: int
    duplicates: int
    gaps: tuple[tuple[int, int], ...]


def sync(client: BinanceClient, cache: CandleCache, symbol: str, interval: str,
         start_ms: int, end_ms: int | None = None) -> SyncResult:
    """Baixa candles FECHADOS; continua de onde o cache parou e preenche histórico anterior."""
    if symbol not in SYMBOLS or interval not in INTERVAL_MS:
        raise ValueError("símbolo ou intervalo não suportado")
    step = INTERVAL_MS[interval]
    end_ms = end_ms or int(time.time() * 1000)
    last_open = end_ms - step  # só candles já fechados
    cached = cache.load(symbol, interval)
    ranges = [(start_ms, last_open)]
    if cached:
        ranges = [(start_ms, cached[0].open_time - step),
                  *find_gaps(cached, interval),
                  (cached[-1].open_time + step, last_open)]
    received = rejected = duplicates = 0
    seen: set[int] = set()
    for first, last in ranges:
        cursor = max(first, start_ms)
        while cursor <= min(last, last_open):
            rows = client.klines(symbol, interval, cursor, min(last, last_open))
            if not rows:
                break
            page = []
            for row in rows:
                try:
                    candle = Candle(open_time=row[0], open=row[1], high=row[2], low=row[3],
                                    close=row[4], volume=row[5])
                except (ValueError, IndexError, TypeError):
                    rejected += 1
                    continue
                if candle.open_time + step > end_ms:  # ainda em formação
                    continue
                if not candle.valid(step):
                    rejected += 1
                elif candle.open_time in seen:
                    duplicates += 1
                else:
                    seen.add(candle.open_time)
                    page.append(candle)
            received += len(page)
            cache.save(symbol, interval, page, client.base_url)
            following = int(rows[-1][0]) + step
            if following <= cursor:
                raise MarketDataError("paginação sem avanço")
            cursor = following
    return SyncResult(symbol=symbol, interval=interval, received=received, rejected=rejected,
                      duplicates=duplicates,
                      gaps=tuple(find_gaps(cache.load(symbol, interval), interval)))
