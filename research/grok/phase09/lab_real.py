"""FASE 09.1 — Laboratório com dados reais e métricas corrigidas.

Dados: Binance pública (data-api.binance.vision), sem custo.
Sintéticos apenas para testes unitários.
regime_oracle excluído do ranking implementável.
"""
from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path

import numpy as np

from metrics import compute_metrics
from regime import regime_adaptive_signal

DATA_DIR = Path(__file__).parent / "data"


def fetch_klines(symbol: str, interval: str = "1d", limit: int = 1000) -> list:
    url = f"https://data-api.binance.vision/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read())


def load_or_fetch(symbol: str) -> tuple[np.ndarray, dict]:
    """Carrega do cache local ou busca da Binance."""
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
        "mean_rev_20": strategy_mean_reversion(rets),
        "regime_causal": regime_adaptive_signal(rets),
    }
    results = []
    for name, sig in strategies.items():
        m = compute_metrics(rets, sig, periods_per_year=365)
        results.append((name, m, meta))
    return results
