"""Dados do laboratório: candles públicos da Binance (sem chaves) e leitura
do banco local do backend em modo somente-leitura.

Ambiente sempre de simulação/pesquisa. Nenhuma credencial é usada.
"""
from __future__ import annotations

import json
import os
import sqlite3
from dataclasses import dataclass
from pathlib import Path

import httpx
import numpy as np
import pandas as pd

BASE_URL = "https://data-api.binance.vision"


@dataclass
class Dataset:
    symbol: str
    interval: str
    frame: pd.DataFrame  # colunas: ts, open, high, low, close, volume
    source: str

    def split(self, holdout_frac: float = 0.25) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Divide cronologicamente: treino/validação e holdout inédito final."""
        n = len(self.frame)
        cut = int(n * (1 - holdout_frac))
        return self.frame.iloc[:cut].reset_index(drop=True), self.frame.iloc[cut:].reset_index(drop=True)


def _client() -> httpx.Client:
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    ca = os.environ.get("SSL_CERT_FILE")
    return httpx.Client(trust_env=False, proxy=proxy, verify=ca or True, timeout=30.0)


def download_klines(symbol: str, interval: str = "1h", limit: int = 1000) -> Dataset:
    """Baixa candles públicos (endpoint sem autenticação)."""
    with _client() as client:
        resp = client.get(f"{BASE_URL}/api/v3/klines",
                          params={"symbol": symbol, "interval": interval, "limit": limit})
        resp.raise_for_status()
        rows = resp.json()
    frame = pd.DataFrame(
        [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])) for r in rows],
        columns=["ts", "open", "high", "low", "close", "volume"],
    )
    return Dataset(symbol=symbol, interval=interval, frame=frame, source="binance_public_rest")


def load_local_candles(db_path: str | Path, symbol: str, interval: str) -> Dataset:
    """Lê candles já coletados pelo backend (somente leitura)."""
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT ts, open, high, low, close, volume FROM candles "
            "WHERE symbol=? AND interval=? ORDER BY ts", (symbol, interval)).fetchall()
    finally:
        con.close()
    frame = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "volume"])
    return Dataset(symbol=symbol, interval=interval, frame=frame, source="backend_market_db")


def save_dataset(ds: Dataset, path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    payload = {"symbol": ds.symbol, "interval": ds.interval, "source": ds.source,
               "rows": ds.frame.values.tolist()}
    Path(path).write_text(json.dumps(payload), encoding="utf-8")


def load_dataset(path: str | Path) -> Dataset:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    frame = pd.DataFrame(payload["rows"], columns=["ts", "open", "high", "low", "close", "volume"])
    return Dataset(symbol=payload["symbol"], interval=payload["interval"],
                   frame=frame, source=payload["source"])


def validate_frame(frame: pd.DataFrame) -> list[str]:
    """ARGUS: problemas estruturais de qualidade de dados."""
    problems: list[str] = []
    if frame.empty:
        return ["frame vazio"]
    if frame["ts"].duplicated().any():
        problems.append(f"{int(frame['ts'].duplicated().sum())} timestamps duplicados")
    if not frame["ts"].is_monotonic_increasing:
        problems.append("timestamps fora de ordem")
    diffs = np.diff(frame["ts"].to_numpy())
    if len(diffs):
        step = np.median(diffs)
        gaps = int((diffs > step * 1.5).sum())
        if gaps:
            problems.append(f"{gaps} lacunas temporais acima de 1,5x o passo mediano")
    bad_ohlc = int(((frame["high"] < frame["low"]) | (frame["close"] <= 0)).sum())
    if bad_ohlc:
        problems.append(f"{bad_ohlc} candles com OHLC inválido")
    jumps = frame["close"].pct_change().abs()
    if (jumps > 0.25).any():
        problems.append(f"{int((jumps > 0.25).sum())} saltos de preço acima de 25%")
    return problems
