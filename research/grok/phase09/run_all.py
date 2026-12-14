"""FASE 10 — Runner único reproduzível.

Uso: PYTHONPATH=. python research/grok/phase09/run_all.py

Produz: ranking, bootstrap (retornos), Monte Carlo, relatório.
Semente: 42. Custos: oficiais (backtest).
"""
from __future__ import annotations

import hashlib
import json
import urllib.request

import numpy as np

from costs import BACKTEST
from metrics_v3 import compute_metrics_v3, buy_hold_reconcile

SEED = 42
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"]


def fetch(symbol: str) -> list:
    url = f"https://data-api.binance.vision/api/v3/klines?symbol={symbol}&interval=1d&limit=1000"
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read())


def sma_signal(prices: np.ndarray, fast: int = 20, slow: int = 50) -> np.ndarray:
    n = len(prices) - 1
    s = np.zeros(n)
    for i in range(slow, n):
        if prices[i - fast : i].mean() > prices[i - slow : i].mean():
            s[i] = 1.0
    return s


def bootstrap_returns(prices: np.ndarray, n_boot: int = 100, block: int = 20, seed: int = SEED) -> dict:
    """Bootstrap de RETORNOS (não preços) para evitar descontinuidade."""
    rets = np.diff(prices) / prices[:-1]
    rng = np.random.default_rng(seed)
    n = len(rets)
    results = []
    for _ in range(n_boot):
        idx = []
        while len(idx) < n:
            start = rng.integers(0, max(1, n - block))
            idx.extend(range(start, min(start + block, n)))
        idx = idx[:n]
        boot_rets = rets[idx]
        boot_prices = prices[0] * np.cumprod(np.concatenate([[1], 1 + boot_rets]))
        boot_sig = sma_signal(boot_prices)
        m = compute_metrics_v3(boot_prices, boot_sig, scenario="reinvest")
        results.append(m.compound_return)
    arr = np.array(results)
    return {"mean": float(arr.mean()), "p5": float(np.percentile(arr, 5)), "p95": float(np.percentile(arr, 95)), "n": n_boot}


def monte_carlo(prices: np.ndarray, n_sim: int = 1000, seed: int = SEED) -> dict:
    """Monte Carlo: permutação de retornos."""
    rets = np.diff(prices) / prices[:-1]
    rng = np.random.default_rng(seed)
    results = []
    for _ in range(n_sim):
        shuffled = rng.permutation(rets)
        mc_prices = prices[0] * np.cumprod(np.concatenate([[1], 1 + shuffled]))
        mc_sig = sma_signal(mc_prices)
        m = compute_metrics_v3(mc_prices, mc_sig, scenario="reinvest")
        results.append(m.compound_return)
    arr = np.array(results)
    return {"mean": float(arr.mean()), "p5": float(np.percentile(arr, 5)), "p95": float(np.percentile(arr, 95)), "n": n_sim}


def main():
    print("=== FASE 10 — Laboratório reproduzível ===")
    print(f"Semente: {SEED} | Custos: backtest (0.16%/lado)")
    print()

    for sym in SYMBOLS:
        rows = fetch(sym)
        prices = np.array([float(r[4]) for r in rows])
        h = hashlib.sha256(json.dumps(rows).encode()).hexdigest()[:16]
        sig = sma_signal(prices)
        m = compute_metrics_v3(prices, sig, scenario="reinvest")
        bh = buy_hold_reconcile(prices[0], prices[-1])

        print(f"{sym} (sha={h})")
        print(f"  SMA: {m.compound_return*100:+.1f}% | BH: {bh['return_pct']:+.1f}% | DD: {m.max_drawdown:.1%} | trades: {m.closed_trades}")

        if sym == "BTCUSDT":
            boot = bootstrap_returns(prices, n_boot=50)
            mc = monte_carlo(prices, n_sim=200)
            print(f"  Bootstrap (50): mean={boot['mean']*100:.1f}% p5={boot['p5']*100:.1f}% p95={boot['p95']*100:.1f}%")
            print(f"  Monte Carlo (200): mean={mc['mean']*100:.1f}% p5={mc['p5']*100:.1f}% p95={mc['p95']*100:.1f}%")
        print()

    print("Nota: bootstrap reamostra RETORNOS para evitar descontinuidade de preços.")
    print("Bootstrap anterior (-96.7%) reamostrava preços diretamente — inválido.")


if __name__ == "__main__":
    main()
