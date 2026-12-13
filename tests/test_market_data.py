import json
from datetime import datetime, timezone

from core.schemas import Candle
from data.binance_rest import RateLimiter, validate_candles
from data.binance_ws import build_stream_url, parse_message


def candle(ts, o=100, h=110, l=90, c=105, v=10):
    return Candle(timestamp=ts, open=o, high=h, low=l, close=c, volume=v)


def test_validate_candles_ok():
    now = datetime.now(timezone.utc)
    assert validate_candles([candle(now)]) == []


def test_validate_candles_detects_inconsistency():
    now = datetime.now(timezone.utc)
    problems = validate_candles([candle(now, h=95)])  # high abaixo do close
    assert problems


def test_rate_limiter_tracks_weight():
    rl = RateLimiter(budget_per_minute=100)
    rl.acquire(10)
    rl.acquire(5)
    assert rl.used_weight == 15


def test_stream_url_has_all_symbols():
    url = build_stream_url()
    assert "btcusdt@bookTicker" in url
    assert "ltcusdt@kline_15m" in url


def test_parse_book_ticker():
    raw = json.dumps({"stream": "btcusdt@bookTicker", "data": {"s": "BTCUSDT", "b": "100.0", "a": "100.1", "B": "1.5", "A": "2.0"}})
    msg = parse_message(raw)
    assert msg["type"] == "book_ticker" and msg["bid"] == 100.0


def test_parse_kline_closed():
    raw = json.dumps({"data": {"e": "kline", "s": "ETHUSDT", "k": {"i": "15m", "x": True, "o": "1", "h": "2", "l": "0.5", "c": "1.5", "v": "10"}}})
    msg = parse_message(raw)
    assert msg["type"] == "kline" and msg["closed"] is True


def test_parse_invalid_returns_none():
    assert parse_message("não é json") is None
    assert parse_message(json.dumps({"data": {"e": "desconhecido"}})) is None
