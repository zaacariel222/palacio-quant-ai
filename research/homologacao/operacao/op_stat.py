"""Estatistica do modulo op_: AUC, bootstrap por blocos (clusters semanais), Holm. So numpy."""
from __future__ import annotations

import numpy as np

SEMANA_S = 7 * 86400


def postos(x: np.ndarray) -> np.ndarray:
    """Postos médios (1..n) com empates."""
    x = np.asarray(x, float)
    n = len(x)
    o = np.argsort(x, kind="mergesort")
    xs = x[o]
    flag = np.concatenate(([True], xs[1:] != xs[:-1]))
    grp = np.cumsum(flag) - 1
    first = np.flatnonzero(flag)
    cont = np.diff(np.concatenate((first, [n])))
    medio = first + (cont - 1) / 2.0 + 1.0
    r = np.empty(n)
    r[o] = medio[grp]
    return r


def auc(score, y) -> float:
    s, y = np.asarray(score, float), np.asarray(y, bool)
    n1, n0 = int(y.sum()), int((~y).sum())
    if n1 == 0 or n0 == 0:
        return float("nan")
    r = postos(s)
    return float((r[y].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def holm(p) -> np.ndarray:
    p = np.asarray(p, float)
    m = len(p)
    o = np.argsort(p)
    aj = np.empty(m)
    run = 0.0
    for k, i in enumerate(o):
        run = max(run, (m - k) * p[i])
        aj[i] = min(1.0, run)
    return aj


def clusters(t_s, t0: int):
    """RÃ³tulo de semana para cada instante (segundos) a partir de t0."""
    return ((np.asarray(t_s) - t0) // SEMANA_S).astype(int)


class BlocoBoot:
    """Reamostra clusters (semanas) inteiros com reposiÃ§Ã£o. idx_lista[b] = Ã­ndices das observaÃ§Ãµes do bloco b."""

    def __init__(self, rot, reps=5000, seed=20261223):
        rot = np.asarray(rot)
        self.blocos = [np.flatnonzero(rot == u) for u in np.unique(rot)]
        self.reps, self.rng = reps, np.random.default_rng(seed)
        nb = len(self.blocos)
        self.sorteios = self.rng.integers(0, nb, size=(reps, nb))

    def amostras(self):
        for s in self.sorteios:
            yield np.concatenate([self.blocos[b] for b in s])

    def estat(self, f):
        return np.array([f(ix) for ix in self.amostras()])


def ic_p(valores, nulo=0.0, alfa=0.05):
    v = np.asarray(valores, float)
    v = v[np.isfinite(v)]
    lo, hi = np.percentile(v, [100 * alfa / 2, 100 * (1 - alfa / 2)])
    n = len(v)
    p = 2 * min((np.sum(v <= nulo) + 1) / (n + 1), (np.sum(v >= nulo) + 1) / (n + 1))
    return float(lo), float(hi), float(min(1.0, p))
