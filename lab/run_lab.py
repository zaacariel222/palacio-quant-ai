"""Executa o laboratório: baixa dados públicos, roda Arena, ablation e
especialistas, e grava relatórios JSON em lab/reports/.

Uso: PYTHONPATH=. python -m lab.run_lab [--backend-dir ~/workspace/palacio-quant-ai]
Ambiente de pesquisa/simulação. Sem dinheiro real, sem credenciais.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .arena import run_arena, walk_forward
from .audit import AGENT_CLASSIFICATION, ablation_report
from .data import download_klines, load_dataset, save_dataset
from .specialists import Argus, Cost, Darwin, Judge, Regime, Sherlock, Tempest, Validator
from .strategies import ALL_STRATEGIES

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend-dir", default=str(Path.home() / "workspace/palacio-quant-ai"))
    parser.add_argument("--out", default="lab/reports")
    args = parser.parse_args()
    backend = Path(args.backend_dir)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data_dir = Path("lab/data_cache")
    data_dir.mkdir(parents=True, exist_ok=True)

    frames = {}
    arena_all: dict[str, list] = {}
    ablation_all: dict[str, list] = {}
    for symbol in SYMBOLS:
        cache = data_dir / f"{symbol}_1h.json"
        if cache.exists():
            ds = load_dataset(cache)
        else:
            ds = download_klines(symbol, "1h", 1000)
            save_dataset(ds, cache)
        train, holdout = ds.split(0.25)
        frames[symbol] = ds.frame
        arena_all[symbol] = run_arena(ALL_STRATEGIES, train, holdout, symbol)
        for row, strat in zip(sorted(arena_all[symbol], key=lambda r: r["strategy"]),
                              sorted(ALL_STRATEGIES, key=lambda s: s.name)):
            row["walk_forward"] = walk_forward(strat, ds.frame, symbol)
        ablation_all[symbol] = ablation_report(ds.frame, symbol)
        print(f"{symbol}: {len(ds.frame)} candles, arena e ablation concluídos")

    audit_path = backend / "data/audit.jsonl"
    decisions = []
    if audit_path.exists():
        import re
        for line in audit_path.read_text(encoding="utf-8").splitlines():
            m = re.search(r'"decision"\s*:\s*"([A-Z_]+)"', line)
            if m:
                decisions.append(m.group(1))
    history_db = backend / "data/agent_history.db"

    btc_rows = arena_all["BTCUSDT"]
    reports = {
        "argus": Argus().audit(frames).__dict__,
        "regime_btc": Regime().classify(frames["BTCUSDT"]).__dict__,
        "tempest_btc": Tempest().stress(frames["BTCUSDT"]).__dict__,
        "darwin_btc": Darwin().evaluate_generations(btc_rows).__dict__,
        "validator_btc": Validator().validate(btc_rows).__dict__,
        "cost_btc": Cost().analyze(btc_rows).__dict__,
    }
    if history_db.exists():
        reports["sherlock"] = Sherlock().investigate(history_db, decisions).__dict__
        reports["judge"] = Judge().judge(history_db).__dict__

    (out / "arena.json").write_text(json.dumps(arena_all, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "ablation.json").write_text(json.dumps(ablation_all, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "specialists.json").write_text(json.dumps(reports, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    (out / "agent_classification.json").write_text(
        json.dumps(AGENT_CLASSIFICATION, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Relatórios gravados em", out)


if __name__ == "__main__":
    main()
