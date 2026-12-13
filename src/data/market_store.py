"""Persistência de mercado: candles em SQLite + estado de frescor dos dados."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from core.schemas import Candle, MarketSnapshot

INTERVAL_SECONDS = {"1m": 60, "5m": 300, "15m": 900, "30m": 1800, "1h": 3600, "4h": 14400, "1d": 86400}


class MarketStore:
    def __init__(self, db_path: str | Path = "data/market.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS candles (
                symbol TEXT, interval TEXT, ts TEXT,
                open REAL, high REAL, low REAL, close REAL, volume REAL,
                PRIMARY KEY (symbol, interval, ts)
            )
            """
        )
        self._conn.commit()
        self.latest_tick: dict[str, dict] = {}

    def save_snapshot(self, snapshot: MarketSnapshot, interval: str) -> None:
        self._conn.executemany(
            "INSERT OR REPLACE INTO candles VALUES (?,?,?,?,?,?,?,?)",
            [
                (snapshot.symbol, interval, c.timestamp.isoformat(), c.open, c.high, c.low, c.close, c.volume)
                for c in snapshot.candles
            ],
        )
        self._conn.commit()

    def load_snapshot(self, symbol: str, interval: str, limit: int = 200) -> Optional[MarketSnapshot]:
        rows = self._conn.execute(
            "SELECT ts, open, high, low, close, volume FROM candles WHERE symbol=? AND interval=? ORDER BY ts DESC LIMIT ?",
            (symbol, interval, limit),
        ).fetchall()
        if not rows:
            return None
        candles = [
            Candle(timestamp=datetime.fromisoformat(r[0]), open=r[1], high=r[2], low=r[3], close=r[4], volume=r[5])
            for r in reversed(rows)
        ]
        return MarketSnapshot(symbol=symbol, candles=candles, source="binance_rest_cache")

    def update_tick(self, msg: dict) -> None:
        self.latest_tick[msg["symbol"]] = msg

    def staleness_seconds(self, symbol: str, interval: str = "15m") -> Optional[float]:
        snap = self.load_snapshot(symbol, interval, limit=1)
        if not snap or not snap.candles:
            return None
        last = snap.candles[-1].timestamp
        return (datetime.now(timezone.utc) - last).total_seconds()

    def is_fresh(self, symbol: str, interval: str = "15m", max_age_factor: float = 2.5) -> bool:
        age = self.staleness_seconds(symbol, interval)
        if age is None:
            return False
        return age <= INTERVAL_SECONDS.get(interval, 900) * max_age_factor
