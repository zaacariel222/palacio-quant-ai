"""Execução em lotes com checkpoint persistente.

Uso:
    PYTHONPATH=. python batch_runner.py --task bootstrap --n 10000 --batch 100
    PYTHONPATH=. python batch_runner.py --task montecarlo --n 10000 --batch 100
    PYTHONPATH=. python batch_runner.py --resume

Checkpoint em data/checkpoint_{task}.json.
Retoma automaticamente de onde parou.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from metrics_v3 import compute_metrics_v3
from run_all import fetch, sma_signal

DATA = Path(__file__).parent / "data"
DATA.mkdir(exist_ok=True)


def checkpoint_path(task: str) -> Path:
    return DATA / f"checkpoint_{task}.json"


def load_checkpoint(task: str) -> dict:
    p = checkpoint_path(task)
    if p.exists():
        return json.loads(p.read_text())
    return {"completed": 0, "results": [], "seed_base": 42}


def save_checkpoint(task: str, state: dict) -> None:
    checkpoint_path(task).write_text(json.dumps(state))


def run_batch(task: str, prices: np.ndarray, start: int, count: int, seed_base: int) -> list[float]:
    results = []
    rets = np.diff(prices) / prices[:-1]
    n = len(rets)
    for i in range(count):
        seed = seed_base + start + i
        rng = np.random.default_rng(seed)
        if task == "bootstrap":
            block = 20
            idx = []
            while len(idx) < n:
                s = rng.integers(0, max(1, n - block))
                idx.extend(range(s, min(s + block, n)))
            idx = idx[:n]
            boot_rets = rets[idx]
            boot_prices = prices[0] * np.cumprod(np.concatenate([[1], 1 + boot_rets]))
        else:  # montecarlo
            shuffled = rng.permutation(rets)
            boot_prices = prices[0] * np.cumprod(np.concatenate([[1], 1 + shuffled]))
        sig = sma_signal(boot_prices)
        m = compute_metrics_v3(boot_prices, sig, scenario="reinvest")
        results.append(m.compound_return)
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", choices=["bootstrap", "montecarlo"], required=True)
    parser.add_argument("--n", type=int, default=10000)
    parser.add_argument("--batch", type=int, default=100)
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    state = load_checkpoint(args.task)
    if args.resume:
        print(f"Retomando {args.task}: {state['completed']}/{args.n}")

    rows = fetch(args.symbol)
    prices = np.array([float(r[4]) for r in rows])

    while state["completed"] < args.n:
        remaining = args.n - state["completed"]
        batch_size = min(args.batch, remaining)
        batch_results = run_batch(args.task, prices, state["completed"], batch_size, state["seed_base"])
        state["results"].extend(batch_results)
        state["completed"] += batch_size
        save_checkpoint(args.task, state)
        pct = state["completed"] / args.n * 100
        print(f"{args.task}: {state['completed']}/{args.n} ({pct:.1f}%)")

    arr = np.array(state["results"])
    print(f"\nFinal {args.task}: mean={arr.mean()*100:.1f}% p5={np.percentile(arr,5)*100:.1f}% p95={np.percentile(arr,95)*100:.1f}%")
    print(f"Checkpoint: {checkpoint_path(args.task)}")


if __name__ == "__main__":
    main()
