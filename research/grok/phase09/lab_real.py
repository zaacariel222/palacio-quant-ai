"""FASE 09.3 — Laboratório integrado com métricas v2 e custos oficiais.

Usa patrimônio disponível para dimensionar posições.
regime_oracle excluído do ranking.
"""
from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path

import numpy as np

from costs import BACKTEST
from metrics_v2 import compute_metrics_v2
from regime import regime_adaptive_signal

DATA_DIR = Path(__file__).parent / "data"


def fetch_klines(symbol: str, interval: str = "1d", limit: int = 1000) -> list:
    url = f"https://data-api.binance.vision/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read())


def load_or_fetch(symbol: str) -> tuple[np.ndarray, dict]:
    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / f"{symbol}_1d.json"
    if path.exists():
        rows = json.loads(path.read_text())
    else:
        rows = fetch_klines(symbol)
        path.write_text(json.dumps(rows))
    closes = np.array([float(r[4]) for r in rows])
    rets = np.diff(closes) / closes[:-1]
    meta = {
        "symbol": symbol,
        "source": "https://data-api.binance.vision",
        "interval": "1d",
        "n": len(rows),
        "start_ms": rows[0][0],
        "end_ms": rows[-1][0],
        "sha256": hashlib.sha256(json.dumps(rows).encode()).hexdigest(),
    }
    return rets, meta


def strategy_buy_hold(n: int) -> np.ndarray:
    return np.ones(n)


def strategy_cash(n: int) -> np.ndarray:
    return np.zeros(n)


def strategy_momentum(rets: np.ndarray, lookback: int = 20) -> np.ndarray:
    s = np.zeros(len(rets))
    for i in range(lookback, len(rets)):
        s[i] = 1.0 if rets[i - lookback : i].sum() > 0 else -1.0
    return s


def strategy_sma_cross(rets: np.ndarray, fast: int = 20, slow: int = 50) -> np.ndarray:
    prices = np.cumprod(1 + rets)
    s = np.zeros(len(rets))
    for i in range(slow, len(rets)):
        sma_f = prices[i - fast : i].mean()
        sma_s = prices[i - slow : i].mean()
        s[i] = 1.0 if sma_f > sma_s else 0.0
    return s


def strategy_mean_reversion(rets: np.ndarray, lookback: int = 20) -> np.ndarray:
    s = np.zeros(len(rets))
    for i in range(lookback, len(rets)):
        w = rets[i - lookback : i]
        z = (rets[i] - w.mean()) / max(w.std(), 1e-8)
        s[i] = -1.0 if z > 1.5 else (1.0 if z < -1.5 else 0.0)
    return s


def run_ranking(symbol: str = "BTCUSDT") -> list:
    rets, meta = load_or_fetch(symbol)
    strategies = {
        "buy_hold": strategy_buy_hold(len(rets)),
        "cash": strategy_cash(len(rets)),
        "momentum_20": strategy_momentum(rets),
        "sma_20_50": strategy_sma_cross(rets),
        "mean_rev_20": strategy_mean_reversion(rets),
        "regime_causal": regime_adaptive_signal(rets),
    }
    results = []
    for name, sig in strategies.items():
        m = compute_metrics_v2(rets, sig, scenario=BACKTEST, periods_per_year=365)
        results.append((name, m, meta))
    return results
