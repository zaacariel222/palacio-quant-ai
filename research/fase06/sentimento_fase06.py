"""Fase 06, emenda 1 — índice de medo e ganância (api.alternative.me) como substituto exploratório do PULSE.

Baixa o histórico (1 requisição, gratuita, sem chave), grava com hash e testa H-P1 SOMENTE no desenvolvimento.
"""
from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab  # noqa: E402
import validate as v  # noqa: E402

URL = "https://api.alternative.me/fng/?limit=0&format=json"
DEV = (v.ms("2022-01-01"), v.ms("2026-12-05"))  # 7 dias antes do fim, para o retorno futuro existir


def diff_test(a: np.ndarray, b: np.ndarray, runs=10_000, block=4) -> float:
    """p bilateral da diferença de médias (a − b) por permutação em blocos dos rótulos."""
    obs = a.mean() - b.mean()
    pooled = np.r_[a, b]
    rng = np.random.default_rng(v.SEED + 3)
    n, na = len(pooled), len(a)
    hits = 0
    for _ in range(runs):
        idx = v.block_indices(n, 1, block, rng)[0]
        s = pooled[idx]
        hits += abs(s[:na].mean() - s[na:].mean()) >= abs(obs)
    return float((hits + 1) / (runs + 1))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    path = HERE / "data" / "fear_greed.json"
    if not path.exists():
        with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "pesquisa/1.0"}), timeout=60) as r:
            path.write_bytes(r.read())
    raw = path.read_bytes()
    data = json.loads(raw)["data"]
    fg = {int(d["timestamp"]) * 1000: int(d["value"]) for d in data}
    out = {"fonte": URL, "sha256": hashlib.sha256(raw).hexdigest(), "dias": len(fg),
           "primeiro": min(fg), "ultimo": max(fg), "testes": []}
    ps = []
    for sym in ("BTCUSDT", "ETHUSDT"):
        d = lab.resample(lab.load(sym), "1d")
        close = dict(zip(d.t.tolist(), d.c.tolist()))
        days = [t for t in sorted(fg) if DEV[0] <= t < DEV[1] and t in close and t + 7 * v.DAY in close][::7]
        fwd = np.array([close[t + 7 * v.DAY] / close[t] - 1 for t in days])
        val = np.array([fg[t] for t in days])
        for name, mask in (("medo_extremo<=25", val <= 25), ("ganancia_extrema>=75", val >= 75)):
            p = diff_test(fwd[mask], fwd[~mask]) if mask.sum() >= 5 and (~mask).sum() >= 5 else 1.0
            ps.append(p)
            out["testes"].append({"ativo": sym, "sinal": name, "amostras_sinal": int(mask.sum()), "amostras_resto": int((~mask).sum()),
                                  "retorno_7d_sinal_pct": float(fwd[mask].mean() * 100) if mask.any() else None,
                                  "retorno_7d_resto_pct": float(fwd[~mask].mean() * 100), "p_bilateral": p})
    for t, p in zip(out["testes"], v.holm(ps)):
        t["p_holm"] = p
    (HERE / "results" / "sentimento.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for t in out["testes"]:
        print(t)


if __name__ == "__main__":
    main()
