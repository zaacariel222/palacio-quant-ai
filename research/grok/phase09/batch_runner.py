"""Execução em lotes com checkpoint atômico e validação de hash.

Uso:
    PYTHONPATH=. python batch_runner.py --task bootstrap --symbol BTCUSDT --strategy sma --n 10000
    PYTHONPATH=. python batch_runner.py --task bootstrap --symbol BTCUSDT --strategy sma --resume

Checkpoint: data/checkpoint_{task}_{symbol}_{strategy}_v1.json
Valida SHA-256 antes de retomar. Gravação atômica.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

import numpy as np

from adaptive import adaptive_signal
from metrics_v3 import compute_metrics_v3
from run_all import fetch, sma_signal

DATA = Path(__file__).parent / "data"
DATA.mkdir(exist_ok=True)
VERSION = "v1"


def checkpoint_path(task: str, symbol: str, strategy: str) -> Path:
    return DATA / f"checkpoint_{task}_{symbol}_{strategy}_{VERSION}.json"


def load_checkpoint(task: str, symbol: str, strategy: str) -> dict:
    p = checkpoint_path(task, symbol, strategy)
    if p.exists():
        return json.loads(p.read_text())
    return {"completed": 0, "results": [], "seed_base": 42, "symbol": symbol, "task": task, "strategy": strategy, "version": VERSION}


def save_checkpoint(task: str, symbol: str, strategy: str, state: dict) -> None:
    """Gravação atômica: escreve em temp e renomeia."""
    p = checkpoint_path(task, symbol, strategy)
    fd, tmp = tempfile.mkstemp(dir=DATA, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(state, f)
        os.rename(tmp, p)
    except Exception:
        os.unlink(tmp)
        raise


def get_signal_fn(strategy: str):
    if strategy == "sma":
        return sma_signal
    elif strategy == "adaptive":
        return adaptive_signal
    else:
        raise ValueError(f"estratégia desconhecida: {strategy}")


def run_batch(task: str, prices: np.ndarray, start: int, count: int, seed_base: int, signal_fn) -> list[float]:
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
            idx = idx[:n]
            boot_rets = rets[idx]
            boot_prices = prices[0] * np.cumprod(np.concatenate([[1], 1 + boot_rets]))
        else:
            shuffled = rng.permutation(rets)
            boot_prices = prices[0] * np.cumprod(np.concatenate([[1], 1 + shuffled]))
        sig = signal_fn(boot_prices)
        m = compute_metrics_v3(boot_prices, sig, scenario="reinvest")
        results.append(float(m.compound_return))
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", choices=["bootstrap", "montecarlo"], required=True)
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--strategy", choices=["sma", "adaptive"], default="sma")
    parser.add_argument("--n", type=int, default=10000)
    parser.add_argument("--batch", type=int, default=100)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    state = load_checkpoint(args.task, args.symbol, args.strategy)
    rows = fetch(args.symbol)
    prices = np.array([float(r[4]) for r in rows])
    data_hash = hashlib.sha256(json.dumps(rows).encode()).hexdigest()

    if args.resume and state["completed"] > 0:
        stored_hash = state.get("data_hash")
        if stored_hash and stored_hash != data_hash:
            print(f"ERRO: hash divergente. Armazenado={stored_hash[:16]} Atual={data_hash[:16]}")
            print("Dados alterados. Não retomando para preservar integridade.")
            return
        print(f"Retomando {args.task}/{args.symbol}/{args.strategy}: {state['completed']}/{args.n}")

    state["data_hash"] = data_hash
    signal_fn = get_signal_fn(args.strategy)

    while state["completed"] < args.n:
        remaining = args.n - state["completed"]
        batch_size = min(args.batch, remaining)
        batch_results = run_batch(args.task, prices, state["completed"], batch_size, state["seed_base"], signal_fn)
        state["results"].extend(batch_results)
        state["completed"] += batch_size
        save_checkpoint(args.task, args.symbol, args.strategy, state)
        pct = state["completed"] / args.n * 100
        print(f"{args.task}/{args.symbol}/{args.strategy}: {state['completed']}/{args.n} ({pct:.1f}%)")

    arr = np.array(state["results"])
    print(f"\nFinal: mean={arr.mean()*100:.1f}% p5={np.percentile(arr,5)*100:.1f}% p95={np.percentile(arr,95)*100:.1f}%")
    print(f"Checkpoint: {checkpoint_path(args.task, args.symbol, args.strategy)}")


if __name__ == "__main__":
    main()
