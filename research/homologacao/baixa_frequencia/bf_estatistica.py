"""Métricas e inferência pré-registradas: bootstrap estacionário (bloco médio 20, 5.000 reamostragens, semente 20261221), Holm,
Sharpe deflacionado (Bailey & López de Prado), profit factor, drawdown, sequências. Sem scipy."""
import math
from statistics import NormalDist

import numpy as np

SEMENTE = 20261221
BLOCO = 20
B = 5000
ANUAL = 365
EULER = 0.5772156649015329
_N = NormalDist()


def indices_bootstrap(n: int, b: int = B, bloco: int = BLOCO, seed: int = SEMENTE):
    """Bootstrap estacionário (Politis-Romano): cada passo recomeça em posição uniforme com prob. 1/bloco; senão segue o índice seguinte (circular)."""
    rng = np.random.default_rng(seed)
    idx = np.empty((b, n), dtype=np.int32)
    idx[:, 0] = rng.integers(0, n, b)
    p = 1.0 / bloco
    for j in range(1, n):
        novo = rng.random(b) < p
        idx[:, j] = np.where(novo, rng.integers(0, n, b), (idx[:, j - 1] + 1) % n)
    return idx


def sharpe(r):
    r = np.asarray(r, float)
    s = r.std(ddof=1)
    return float(r.mean() / s * math.sqrt(ANUAL)) if s > 0 else 0.0


def sortino(r):
    r = np.asarray(r, float)
    dd = math.sqrt(float(np.mean(np.minimum(r, 0.0) ** 2)))
    return float(r.mean() / dd * math.sqrt(ANUAL)) if dd > 0 else 0.0


def max_drawdown(eq):
    eq = np.asarray(eq, float)
    return float((eq / np.maximum.accumulate(eq) - 1).min())


def profit_factor(ops):
    g = sum(o["liquido"] for o in ops if o["liquido"] > 0)
    p = -sum(o["liquido"] for o in ops if o["liquido"] < 0)
    return float(g / p) if p > 0 else (math.inf if g > 0 else 0.0)


def pior_sequencia_perdas(ops):
    pior = atual = 0
    for o in sorted(ops, key=lambda x: x.get("i_sai", 0)) if all("i_sai" in o for o in ops) else ops:
        atual = atual + 1 if o["liquido"] < 0 else 0
        pior = max(pior, atual)
    return pior


def holm(p):
    p = np.asarray(p, float)
    m = len(p)
    ordem = np.argsort(p, kind="stable")
    aj = np.empty(m)
    corr = 0.0
    for r, i in enumerate(ordem):
        corr = max(corr, min(1.0, (m - r) * p[i]))
        aj[i] = corr
    return [float(x) for x in aj]


def _chunks(idx, tamanho=500):
    for i in range(0, idx.shape[0], tamanho):
        yield idx[i:i + tamanho]


def boot_media(x, idx):
    x = np.asarray(x, float)
    return np.concatenate([x[c].mean(axis=1) for c in _chunks(idx)])


def boot_sharpe(r, idx):
    r = np.asarray(r, float)
    out = []
    for c in _chunks(idx):
        a = r[c]
        s = a.std(axis=1, ddof=1)
        out.append(np.where(s > 0, a.mean(axis=1) / np.where(s > 0, s, 1) * math.sqrt(ANUAL), 0.0))
    return np.concatenate(out)


def resumo_ic(boot, observado):
    """IC95% percentil + p unilateral (H0: diferença <= 0) = (1 + #{boot <= 0}) / (B + 1)."""
    return {"observado": float(observado), "ic95": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
            "p_unilateral": float((1 + (boot <= 0).sum()) / (len(boot) + 1))}


def sharpe_deflacionado(r, n_testes: int) -> float:
    """DSR (Bailey & López de Prado 2014) com Sharpe diário; variância do Sharpe entre os N testes = 1/(T-1) (premissa nula iid, declarada);
    SR0 = sqrt(V) * ((1-g) Z^-1(1-1/N) + g Z^-1(1-1/(N e)))."""
    r = np.asarray(r, float)
    t = len(r)
    sd = r.std(ddof=1)
    if sd == 0:
        return 0.0
    sr = r.mean() / sd
    z = (r - r.mean()) / sd
    g3, g4 = float((z ** 3).mean()), float((z ** 4).mean())
    v = 1.0 / (t - 1)
    sr0 = math.sqrt(v) * ((1 - EULER) * _N.inv_cdf(1 - 1 / n_testes) + EULER * _N.inv_cdf(1 - 1 / (n_testes * math.e)))
    den = math.sqrt(max(1e-12, 1 - g3 * sr + (g4 - 1) / 4 * sr * sr))
    return float(_N.cdf((sr - sr0) * math.sqrt(t - 1) / den))
