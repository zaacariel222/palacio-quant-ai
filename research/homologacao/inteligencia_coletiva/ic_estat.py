"""M10: primitivas estatísticas independentes (numpy + math; sem scipy): McNemar (assintótico, com correção, exato), ICs (Wilson, Clopper-Pearson,
diferença pareada de Newcombe), phi, tetracórica aproximada, autovalores, participation ratio e tamanho efetivo, Cochran Q, Holm."""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np

ND = NormalDist()


# ---------- distribuições ----------
def qui2_sf_1gl(x: float) -> float:
    """P(X > x), X ~ qui-quadrado(1) = 2 (1 - Phi(sqrt x))."""
    return 2 * (1 - ND.cdf(math.sqrt(max(x, 0.0))))


def _gamma_inc_q(a: float, x: float) -> float:
    """Q(a,x) = Gamma(a,x)/Gamma(a) (série/fração contínua, Numerical Recipes)."""
    if x <= 0:
        return 1.0
    if x < a + 1:
        ap, s, d = a, 1.0 / a, 1.0 / a
        for _ in range(500):
            ap += 1; d *= x / ap; s += d
            if abs(d) < abs(s) * 1e-15:
                break
        return 1 - s * math.exp(-x + a * math.log(x) - math.lgamma(a))
    b = x + 1 - a; c = 1e300; d = 1 / b; h = d
    for i in range(1, 500):
        an = -i * (i - a); b += 2
        d = an * d + b; d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c; c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d; de = d * c; h *= de
        if abs(de - 1) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def qui2_sf(x: float, gl: int) -> float:
    return _gamma_inc_q(gl / 2, x / 2)


def binom_cdf(k: int, n: int, p: float) -> float:
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    return float(sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + (i * math.log(p) if i else 0) + ((n - i) * math.log1p(-p) if n - i else 0)) for i in range(k + 1)))


# ---------- McNemar ----------
def mcnemar(b: int, c: int) -> dict:
    """b = só B acerta, c = só A acerta. Retorna p-valores bilaterais: exato (binomial condicional), assintótico e com correção de continuidade."""
    N = b + c
    if N == 0:
        return {"b": b, "c": c, "N": 0, "p_exato": 1.0, "p_assint": 1.0, "p_assint_cc": 1.0, "chi2": 0.0, "chi2_cc": 0.0}
    chi = (b - c) ** 2 / N
    chicc = (abs(b - c) - 1) ** 2 / N if abs(b - c) > 0 else 0.0
    m = min(b, c)
    p_ex = min(1.0, 2 * binom_cdf(m, N, 0.5))
    return {"b": b, "c": c, "N": N, "p_exato": p_ex, "p_assint": qui2_sf_1gl(chi), "p_assint_cc": qui2_sf_1gl(chicc), "chi2": chi, "chi2_cc": chicc}


# ---------- intervalos ----------
def wilson(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    z = ND.inv_cdf(1 - (1 - conf) / 2); p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def clopper_pearson(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """IC exato: limites por bisseção na cauda binomial."""
    a = (1 - conf) / 2
    def busca(f, lo=0.0, hi=1.0):
        for _ in range(80):
            mid = (lo + hi) / 2
            if f(mid):
                hi = mid
            else:
                lo = mid
        return (lo + hi) / 2
    inf = 0.0 if k == 0 else busca(lambda p: 1 - binom_cdf(k - 1, n, p) >= a)          # P(X>=k) cresce com p
    sup = 1.0 if k == n else busca(lambda p: binom_cdf(k, n, p) <= a)                     # P(X<=k) decresce com p
    return (inf, sup)


def diferenca_pareada_newcombe(n11: int, n10: int, n01: int, n00: int, conf: float = 0.95) -> tuple[float, float, float]:
    """IC de Newcombe (1998, método 10) para p_B - p_A em amostras pareadas. n11 = ambas acertam, n10 = só A acerta, n01 = só B acerta, n00 = nenhuma.
    Retorna (diferença, inferior, superior)."""
    n = n11 + n10 + n01 + n00
    pA = (n11 + n10) / n; pB = (n11 + n01) / n
    l1, u1 = wilson(n11 + n01, n, conf); l2, u2 = wilson(n11 + n10, n, conf)
    den = (n11 + n10) * (n01 + n00) * (n11 + n01) * (n10 + n00)
    ph = (n11 * n00 - n10 * n01) / math.sqrt(den) if den > 0 else 0.0
    d = pB - pA
    lo = d - math.sqrt(max(0.0, (pB - l1) ** 2 + (u2 - pA) ** 2 - 2 * ph * (pB - l1) * (u2 - pA)))
    hi = d + math.sqrt(max(0.0, (u1 - pB) ** 2 + (pA - l2) ** 2 - 2 * ph * (u1 - pB) * (pA - l2)))
    return (d, lo, hi)


def ic_diferenca_pareada_bootstrap(x: np.ndarray, y: np.ndarray, n_boot: int = 10000, semente: int = 1, conf: float = 0.95) -> tuple[float, float, float]:
    """IC percentil por bootstrap de itens para mean(y) - mean(x) (pareado)."""
    rng = np.random.default_rng(semente)
    d = np.asarray(y, float) - np.asarray(x, float)
    n = len(d)
    idx = rng.integers(0, n, size=(n_boot, n))
    m = d[idx].mean(axis=1)
    a = (1 - conf) / 2
    return (float(d.mean()), float(np.quantile(m, a)), float(np.quantile(m, 1 - a)))


# ---------- dependência ----------
def phi(x: np.ndarray, y: np.ndarray) -> float:
    """Coeficiente phi (= correlação de Pearson entre binários); NaN se uma variável é constante."""
    x = np.asarray(x, float); y = np.asarray(y, float)
    sx, sy = x.std(), y.std()
    if sx == 0 or sy == 0:
        return float("nan")
    return float(((x - x.mean()) * (y - y.mean())).mean() / (sx * sy))


def tetracorica(x: np.ndarray, y: np.ndarray) -> float:
    """Aproximação de Digby (1983): rho ≈ (OR^(3/4) - 1)/(OR^(3/4) + 1), com 0,5 somado a cada célula (evita OR infinito). Pressupõe normal bivariada latente."""
    x = np.asarray(x, int); y = np.asarray(y, int)
    a = ((x == 1) & (y == 1)).sum() + .5; b = ((x == 1) & (y == 0)).sum() + .5
    c = ((x == 0) & (y == 1)).sum() + .5; d = ((x == 0) & (y == 0)).sum() + .5
    orr = (a * d) / (b * c)
    t = orr ** 0.75
    return float((t - 1) / (t + 1))


def matriz_correlacao(X: np.ndarray) -> np.ndarray:
    """Correlação de Pearson entre colunas (itens nas linhas); colunas constantes ficam 0 fora da diagonal."""
    X = np.asarray(X, float)
    k = X.shape[1]
    R = np.eye(k)
    for i in range(k):
        for j in range(i + 1, k):
            v = phi(X[:, i], X[:, j]); v = 0.0 if math.isnan(v) else v
            R[i, j] = R[j, i] = v
    return R


def autovalores(R: np.ndarray) -> np.ndarray:
    return np.sort(np.linalg.eigvalsh(R))[::-1]


def participation_ratio(lam: np.ndarray) -> float:
    """(Σλ)² / Σλ². Mede quantas direções (componentes) concentram a variância: DIVERSIDADE ESPECTRAL."""
    lam = np.clip(np.asarray(lam, float), 0, None)
    return float(lam.sum() ** 2 / (lam ** 2).sum())


def rank_efetivo_shannon(lam: np.ndarray) -> float:
    """exp(H(p)), p = λ/Σλ (Roy & Vetterli 2007)."""
    lam = np.clip(np.asarray(lam, float), 0, None)
    p = lam / lam.sum(); p = p[p > 0]
    return float(math.exp(-(p * np.log(p)).sum()))


def n_eff_media(N: int, rho_medio: float) -> float:
    """N / (1 + (N-1) rho): número de opiniões independentes que dariam a mesma variância à MÉDIA (correlação uniforme)."""
    return N / (1 + (N - 1) * rho_medio)


def n_eff_media_matriz(R: np.ndarray) -> float:
    """Generalização sem supor correlação uniforme: N² / (1ᵀ R 1) (variância da média de variáveis de variância 1)."""
    k = R.shape[0]
    return float(k * k / R.sum())


def cochran_q(X: np.ndarray) -> tuple[float, float]:
    """Q de Cochran para k tratamentos binários em n blocos; p por qui-quadrado (k-1 gl)."""
    X = np.asarray(X, float); n, k = X.shape
    T = X.sum(0); L = X.sum(1)
    den = k * L.sum() - (L ** 2).sum()
    if den == 0:
        return 0.0, 1.0
    q = (k - 1) * (k * (T ** 2).sum() - L.sum() ** 2) / den
    return float(q), float(qui2_sf(q, k - 1))


def holm(ps: list[float]) -> list[float]:
    """p ajustados por Holm (controle de FWER)."""
    m = len(ps); ordem = sorted(range(m), key=lambda i: ps[i]); aj = [0.0] * m; mx = 0.0
    for r, i in enumerate(ordem):
        mx = max(mx, min(1.0, (m - r) * ps[i])); aj[i] = mx
    return aj


def benjamini_hochberg(ps: list[float]) -> list[float]:
    m = len(ps); ordem = sorted(range(m), key=lambda i: ps[i], reverse=True); aj = [0.0] * m; mn = 1.0
    for r, i in enumerate(ordem):
        rank = m - r
        mn = min(mn, ps[i] * m / rank); aj[i] = min(1.0, mn)
    return aj
