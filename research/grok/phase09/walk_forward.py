"""Walk-forward: treino em períodos anteriores, validação em posteriores.

Parâmetros congelados: fast=20, slow=50.
Sem vazamento: sinal usa apenas dados até t-1.
"""
from __future__ import annotations

import json
import urllib.request

import numpy as np

from metrics_v3 import compute_metrics_v3
from run_all import sma_signal


def fetch(symbol: str) -> list:
    url = f"https://data-api.binance.vision/api/v3/klines?symbol={symbol}&interval=1d&limit=1000"
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read())


def walk_forward(prices: np.ndarray, train_size: int = 500, test_size: int = 100) -> list[dict]:
    """Divide em janelas de treino/teste sem sobreposição de teste."""
    results = []
    n = len(prices)
    start = train_size
    fold = 0
    while start + test_size <= n:
        # Treino: apenas para referência (parâmetros congelados)
        train_prices = prices[start - train_size : start]
        test_prices = prices[start : start + test_size]
        # Sinal causal no teste
        full = np.concatenate([train_prices, test_prices])
        sig_full = sma_signal(full)
        # Extrai apenas a parte de teste
        sig_test = sig_full[len(train_prices) - 1 :]
        m = compute_metrics_v3(test_prices, sig_test[: len(test_prices) - 1], scenario="reinvest")
        results.append({
            "fold": fold,
            "test_start": start,
            "test_end": start + test_size,
            "return": m.compound_return,
            "drawdown": m.max_drawdown,
            "trades": m.closed_trades,
        })
        fold += 1
        start += test_size
    return results


def main():
    print("=== Walk-forward SMA 20/50 (parâmetros congelados) ===")
    for sym in ["BTCUSDT", "ETHUSDT"]:
        rows = fetch(sym)
        prices = np.array([float(r[4]) for r in rows])
        folds = walk_forward(prices)
        print(f"\n{sym}: {len(folds)} folds")
        for f in folds:
            print(f"  fold {f['fold']}: return={f['return']*100:+.1f}% dd={f['drawdown']:.1%} trades={f['trades']}")
        if folds:
            avg = np.mean([f["return"] for f in folds])
            print(f"  média: {avg*100:+.1f}%")


if __name__ == "__main__":
    main()
