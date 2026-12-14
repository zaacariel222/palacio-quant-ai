"""FASE 09.5 — Laboratório integrado com métricas v3.

Cenários separados: fixed, reinvest, official.
regime_oracle excluído.
"""
from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path

import numpy as np

from costs import BACKTEST
from metrics_v3 import compute_metrics_v3, buy_hold_reconcile

DATA_DIR = Path(__file__).parent / "data"


def fetch_klines(symbol: str, interval: str = "1d", limit: int = 1000) -> list:
    url = f"https://data-api.binance.vision/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read())


def load_prices(symbol: str) -> tuple[np.ndarray, dict]:
    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / f"{symbol}_1d.json"
    if path.exists():
        rows = json.loads(path.read_text())
    else:
        rows = fetch_klines(symbol)
        path.write_text(json.dumps(rows))
    prices = np.array([float(r[4]) for r in rows])
    meta = {
        "symbol": symbol,
        "source": "https://data-api.binance.vision",
        "interval": "1d",
        "n": len(rows),
        "first": float(prices[0]),
        "last": float(prices[-1]),
        "sha256": hashlib.sha256(json.dumps(rows).encode()).hexdigest(),
    }
    return prices, meta


def sma_signal(prices: np.ndarray, fast: int = 20, slow: int = 50) -> np.ndarray:
    n = len(prices) - 1
    s = np.zeros(n)
    for i in range(slow, n):
        if prices[i - fast : i].mean() > prices[i - slow : i].mean():
            s[i] = 1.0
    return s


def run_ranking(symbol: str = "BTCUSDT", scenario: str = "reinvest") -> dict:
    prices, meta = load_prices(symbol)
    sig = sma_signal(prices)
    m = compute_metrics_v3(prices, sig, scenario=scenario, cost=BACKTEST)
    bh = buy_hold_reconcile(prices[0], prices[-1])
    return {
        "symbol": symbol,
        "scenario": scenario,
        "sma": m,
        "buy_hold_pct": bh["return_pct"],
        "meta": meta,
    }


def main():
    print("=== FASE 09.5 — Ranking SMA 20/50 (reinvest, custos oficiais) ===")
    for sym in ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"]:
        r = run_ranking(sym, "reinvest")
        m = r["sma"]
        vs_bh = m.compound_return * 100 - r["buy_hold_pct"]
        print(f"{sym}: SMA={m.compound_return*100:+.1f}% BH={r['buy_hold_pct']:+.1f}% delta={vs_bh:+.1f}% dd={m.max_drawdown:.1%} trades={m.closed_trades}")


if __name__ == "__main__":
    main()
