"""Estatística da decomposição causal: bootstrap em blocos de 7 dias, nulos Monte Carlo e sinal-permutação por blocos. Determinístico (semente)."""
import numpy as np

H = 3_600_000
BLOCO_MS = 7 * 24 * H
MIN_BLOCOS = 8


def blocos(t_ms):
    b = np.asarray(t_ms) // BLOCO_MS
    _, inv = np.unique(b, return_inverse=True)
    return inv


def ic_media(x, t_ms, rng, B=4000):
    """IC95% da média por bootstrap em blocos de 7 dias (reamostra blocos inteiros)."""
    x = np.asarray(x, float)
    g = blocos(t_ms)
    k = g.max() + 1
    if len(x) < 2 or k < MIN_BLOCOS:
        return [float("nan"), float("nan")]                  # blocos demais escassos: bootstrap não é confiável
    s, c = np.bincount(g, x, k), np.bincount(g, None, k).astype(float)
    idx = rng.integers(0, k, (B, k))
    m = s[idx].sum(1) / c[idx].sum(1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def ic_dif_pareada(a, b, t_ms, rng, B=4000):
    return ic_media(np.asarray(a, float) - np.asarray(b, float), t_ms, rng, B)


def p_sinal_permutacao(x, t_ms, rng, B=4000):
    """H0: média = 0. Inverte o sinal de blocos inteiros (bilateral)."""
    x = np.asarray(x, float)
    g = blocos(t_ms)
    k = g.max() + 1
    s = np.bincount(g, x, k)
    obs = abs(s.sum())
    sg = rng.choice([-1.0, 1.0], (B, k))
    sim = np.abs((sg * s).sum(1))
    return float((np.sum(sim >= obs) + 1) / (B + 1))


def entrada_vs_nulo(abertura_por_ativo, entradas, horizonte, lo, hi, rng, B=5000):
    """entradas = [(ativo, i_ent, t_ms)]. Retorno bruto a `horizonte` h; nulo = mesmas contagens por ativo, índices uniformes em [lo, hi) com i+h válido.
    Devolve média observada, média esperada do nulo (exata), IC95% da diferença (bloco) e p unilaterais."""
    fwd, obs_r, obs_t, cont = {}, [], [], {}
    for a, ab in abertura_por_ativo.items():
        n = len(ab)
        f = np.full(n, np.nan)
        f[: n - horizonte] = ab[horizonte:] / ab[: n - horizonte] - 1
        m = np.zeros(n, bool)
        m[lo:hi] = True
        m &= ~np.isnan(f)
        fwd[a] = (f, np.flatnonzero(m))
    for a, i, t in entradas:
        if lo <= i < hi and not np.isnan(fwd[a][0][i]):
            obs_r.append(fwd[a][0][i]); obs_t.append(t); cont[a] = cont.get(a, 0) + 1
    if len(obs_r) < 5:
        return None
    obs = float(np.mean(obs_r))
    esperado = sum(cont[a] * float(fwd[a][0][fwd[a][1]].mean()) for a in cont) / len(obs_r)
    sim = np.zeros(B)
    for a, k in cont.items():
        f, cand = fwd[a]
        sim += f[rng.choice(cand, (B, k))].sum(1)
    sim /= len(obs_r)
    ic = ic_media(obs_r, obs_t, rng)
    return {"n": len(obs_r), "media_pct": round(100 * obs, 4), "nulo_esperado_pct": round(100 * esperado, 4), "dif_pp": round(100 * (obs - esperado), 4),
            "ic95_dif_pp": [round(100 * (ic[0] - esperado), 4), round(100 * (ic[1] - esperado), 4)],
            "p_melhor_que_acaso": round(float((np.sum(sim >= obs) + 1) / (B + 1)), 4), "p_pior_que_acaso": round(float((np.sum(sim <= obs) + 1) / (B + 1)), 4)}
