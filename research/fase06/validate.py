"""Fase 06 — validação estatística: bootstrap em blocos, Monte Carlo, Holm, walk-forward e regimes."""
from __future__ import annotations

import math
from datetime import datetime, timezone

import numpy as np

SEED = 20261213
DAY = 86_400_000


def ms(date: str) -> int:
    return int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp() * 1000)


def block_indices(n: int, runs: int, block: int, rng: np.random.Generator) -> np.ndarray:
    """Índices de bootstrap em blocos móveis circulares: matriz runs × n."""
    starts = rng.integers(0, n, size=(runs, math.ceil(n / block)))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(runs, -1)[:, :n]
    return idx % n


def mean_test(x: np.ndarray, runs: int = 10_000, block: int = 7, seed: int = SEED) -> dict:
    """H0: média ≤ 0. p unilateral por bootstrap em blocos da série centrada; IC 95% da média."""
    if len(x) < 2 * block:
        return {"media": float(x.mean()) if len(x) else None, "ic95": None, "p_unilateral": 1.0}
    rng = np.random.default_rng(seed)
    centered = x - x.mean()
    boots, null = [], []
    for done in range(0, runs, 1000):  # em lotes, para caber na memória
        idx = block_indices(len(x), min(1000, runs - done), block, rng)
        boots.append(x[idx].mean(axis=1))
        null.append(centered[idx].mean(axis=1))
    boots, null = np.concatenate(boots), np.concatenate(null)
    return {
        "media": float(x.mean()),
        "ic95": [float(np.quantile(boots, 0.025)), float(np.quantile(boots, 0.975))],
        "p_unilateral": float((np.sum(null >= x.mean()) + 1) / (runs + 1)),
    }


def monte_carlo(x: np.ndarray, scenarios: int = 10_000, horizon: int = 365, block: int = 7, seed: int = SEED) -> dict | None:
    """10.000 cenários de 1 ano por bootstrap em blocos dos retornos diários."""
    if len(x) < 2 * block:
        return None
    rng = np.random.default_rng(seed + 1)
    idx = block_indices(len(x), scenarios, block, rng)[:, :horizon] if len(x) >= horizon else \
        block_indices(horizon, scenarios, block, rng) % len(x)
    paths = np.cumprod(1 + x[idx], axis=1)
    final = paths[:, -1] - 1
    dd = np.max(1 - paths / np.maximum.accumulate(paths, axis=1), axis=1)
    q = lambda a, p: float(np.quantile(a, p) * 100)
    return {"cenarios": scenarios, "horizonte_dias": horizon, "prob_perda": float((final < 0).mean()),
            "retorno_p5": q(final, .05), "retorno_p50": q(final, .5), "retorno_p95": q(final, .95),
            "drawdown_p50": q(dd, .5), "drawdown_p95": q(dd, .95)}


def holm(ps: list[float]) -> list[float]:
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, running = [0.0] * len(ps), 0.0
    for k, i in enumerate(order):
        running = max(running, min(1.0, ps[i] * (len(ps) - k)))
        out[i] = running
    return out


def sharpe(x: np.ndarray) -> float | None:
    sd = x.std(ddof=1) if len(x) > 1 else 0
    return float(x.mean() / sd * math.sqrt(365)) if sd > 0 else None


def walk_forward_windows(start: str, end: str, train_months: int = 24, test_months: int = 6):
    """Janelas (treino_ini, treino_fim, teste_ini, teste_fim) em ms, avançando test_months."""
    def add(d: datetime, m: int) -> datetime:
        y, mo = divmod(d.month - 1 + m, 12)
        return d.replace(year=d.year + y, month=mo + 1)
    s = datetime.fromisoformat(start).replace(tzinfo=timezone.utc)
    e = datetime.fromisoformat(end).replace(tzinfo=timezone.utc)
    out, cur = [], s
    while add(cur, train_months) < e:
        tr_end = add(cur, train_months)
        te_end = min(add(tr_end, test_months), e)
        out.append(tuple(int(x.timestamp() * 1000) for x in (cur, tr_end, tr_end, te_end)))
        cur = add(cur, test_months)
    return out


def regimes(days: np.ndarray, close_by_day: dict[int, float]) -> dict[int, str]:
    """Rótulo por dia: tendência (retorno de 90 dias ±10%) e volatilidade (30 dias vs mediana acumulada)."""
    ds = sorted(close_by_day)
    c = np.array([close_by_day[d] for d in ds])
    r = np.diff(np.log(c), prepend=np.nan)
    labels, vols = {}, []
    for i, d in enumerate(ds):
        trend = "lateral"
        if i >= 90:
            ch = c[i] / c[i - 90] - 1
            trend = "alta" if ch > 0.10 else "baixa" if ch < -0.10 else "lateral"
        vol = np.nanstd(r[max(1, i - 29): i + 1]) if i >= 30 else np.nan
        vols.append(vol)
        med = np.nanmedian(vols) if i >= 30 else np.nan
        v = "vol_alta" if not np.isnan(vol) and vol > med else "vol_baixa"
        labels[d] = f"{trend}/{v}"
    return {d: labels.get(d, "sem_rotulo") for d in days.tolist()}
