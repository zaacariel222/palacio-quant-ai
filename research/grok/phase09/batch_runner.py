"""Execução em lotes com checkpoint isolado por ativo/tarefa.

Uso:
    PYTHONPATH=. python batch_runner.py --task bootstrap --symbol BTCUSDT --n 10000
    PYTHONPATH=. python batch_runner.py --task bootstrap --symbol BTCUSDT --resume

Checkpoint: data/checkpoint_{task}_{symbol}.json
Retoma sem alterar resultados anteriores.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from metrics_v3 import compute_metrics_v3
from run_all import fetch, sma_signal

DATA = Path(__file__).parent / "data"
DATA.mkdir(exist_ok=True)


def checkpoint_path(task: str, symbol: str) -> Path:
    return DATA / f"checkpoint_{task}_{symbol}.json"


def load_checkpoint(task: str, symbol: str) -> dict:
    p = checkpoint_path(task, symbol)
    if p.exists():
        return json.loads(p.read_text())
    return {"completed": 0, "results": [], "seed_base": 42, "symbol": symbol, "task": task}


def save_checkpoint(task: str, symbol: str, state: dict) -> None:
    checkpoint_path(task, symbol).write_text(json.dumps(state))


def run_batch(task: str, prices: np.ndarray, start: int, count: int, seed_base: int) -> list[float]:
    results = []
    rets = np.diff(prices) / prices[:-1]
    n = len(rets)
    block = 20
    for i in range(count):
        seed = seed_base + start + i
        rng = np.random.default_rng(seed)
        if task == "bootstrap":
            idx = []
            while len(idx) < n:
                s = rng.integers(0, max(1, n - block))
                end = min(s + block, n)
                idx.extend(range(s, end))
                if end == n:
                    break
            idx = idx[:n]
            boot_rets = rets[idx]
            boot_prices = prices[0] * np.cumprod(np.concatenate([[1], 1 + boot_rets]))
        else:
            shuffled = rng.permutation(rets)
            boot_prices = prices[0] * np.cumprod(np.concatenate([[1], 1 + shuffled]))
        sig = sma_signal(boot_prices)
        m = compute_metrics_v3(boot_prices, sig, scenario="reinvest")
        results.append(float(m.compound_return))
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", choices=["bootstrap", "montecarlo"], required=True)
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--n", type=int, default=10000)
    parser.add_argument("--batch", type=int, default=100)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    state = load_checkpoint(args.task, args.symbol)
    if args.resume and state["completed"] > 0:
        print(f"Retomando {args.task}/{args.symbol}: {state['completed']}/{args.n}")

    rows = fetch(args.symbol)
    prices = np.array([float(r[4]) for r in rows])
    data_hash = hashlib.sha256(json.dumps(rows).encode()).hexdigest()[:16]
    state["data_hash"] = data_hash

    while state["completed"] < args.n:
        remaining = args.n - state["completed"]
        batch_size = min(args.batch, remaining)
        batch_results = run_batch(args.task, prices, state["completed"], batch_size, state["seed_base"])
        state["results"].extend(batch_results)
        state["completed"] += batch_size
        save_checkpoint(args.task, args.symbol, state)
        pct = state["completed"] / args.n * 100
        print(f"{args.task}/{args.symbol}: {state['completed']}/{args.n} ({pct:.1f}%)")

    arr = np.array(state["results"])
    print(f"\nFinal {args.task}/{args.symbol}: mean={arr.mean()*100:.1f}% p5={np.percentile(arr,5)*100:.1f}% p95={np.percentile(arr,95)*100:.1f}%")
    print(f"Checkpoint: {checkpoint_path(args.task, args.symbol)}")


if __name__ == "__main__":
    main()
