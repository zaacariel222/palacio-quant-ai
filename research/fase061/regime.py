"""Fase 06.1 — motor de regimes de mercado (causal: o rótulo do dia t usa só dados até o fechamento de t).

Classificações por dia (candles diários):
- tendencia: alta / baixa / lateral (retorno de 90 dias acima de +10%, abaixo de −10%, ou entre);
- volatilidade: alta / baixa (volatilidade de 30 dias vs mediana expandida até t);
- liquidez_reduzida: volume em USDT do dia < 50% da mediana dos 90 dias anteriores;
- choque: |retorno do dia| > 4 desvios da volatilidade dos 60 dias anteriores;
- mudanca_de_regime: o rótulo tendência/volatilidade de t difere do de t−1;
- hmm_estado: estado mais provável de um HMM gaussiano de 2 estados (filtro progressivo, sem suavização
  para trás), com parâmetros estimados só na janela de treino informada.
"""
from __future__ import annotations

import math

import numpy as np


def _rolling(x: np.ndarray, n: int, fn) -> np.ndarray:
    out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        w = x[i - n + 1: i + 1]
        if not np.isnan(w).any():
            out[i] = fn(w)
    return out


def classify(c: np.ndarray, qv: np.ndarray) -> dict[str, np.ndarray]:
    r = np.r_[np.nan, np.diff(np.log(c))]
    ret90 = np.r_[np.full(90, np.nan), c[90:] / c[:-90] - 1]
    trend = np.where(np.isnan(ret90), "sem_historico", np.where(ret90 > 0.10, "alta", np.where(ret90 < -0.10, "baixa", "lateral")))
    vol30 = _rolling(r, 30, lambda w: w.std(ddof=1))
    med = np.full(len(c), np.nan)
    seen: list[float] = []
    for i, v in enumerate(vol30):  # mediana expandida: só o passado e o presente
        if not np.isnan(v):
            seen.append(v)
            med[i] = float(np.median(seen))
    vol = np.where(np.isnan(vol30), "sem_historico", np.where(vol30 > med, "alta", "baixa"))
    prev_med_vol = np.r_[np.nan, _rolling(qv, 90, np.median)[:-1]]
    illiquid = np.nan_to_num(qv < 0.5 * prev_med_vol).astype(bool)
    prev_sd = np.r_[np.nan, _rolling(r, 60, lambda w: w.std(ddof=1))[:-1]]
    shock = np.nan_to_num(np.abs(r) > 4 * prev_sd).astype(bool)
    label = np.char.add(np.char.add(trend.astype(str), "/"), vol.astype(str))
    change = np.r_[False, label[1:] != label[:-1]]
    return {"tendencia": trend, "volatilidade": vol, "rotulo": label, "liquidez_reduzida": illiquid,
            "choque": shock, "mudanca_de_regime": change}


# ---------------------------------------------------------------- HMM gaussiano de 2 estados (numpy)
def hmm_fit(x: np.ndarray, iters: int = 60, seed: int = 0) -> dict:
    """Baum-Welch para 2 estados gaussianos sobre retornos diários do TREINO."""
    x = x[~np.isnan(x)]
    mu = np.array([np.quantile(x, 0.25), np.quantile(x, 0.75)])
    sd = np.array([x.std(), x.std()])
    A = np.array([[0.95, 0.05], [0.05, 0.95]])
    pi = np.array([0.5, 0.5])
    for _ in range(iters):
        B = np.exp(-0.5 * ((x[:, None] - mu) / sd) ** 2) / (sd * math.sqrt(2 * math.pi)) + 1e-300
        n = len(x)
        alpha, c = np.zeros((n, 2)), np.zeros(n)
        alpha[0] = pi * B[0]; c[0] = alpha[0].sum(); alpha[0] /= c[0]
        for t in range(1, n):
            alpha[t] = (alpha[t - 1] @ A) * B[t]; c[t] = alpha[t].sum(); alpha[t] /= c[t]
        beta = np.ones((n, 2))
        for t in range(n - 2, -1, -1):
            beta[t] = (A @ (B[t + 1] * beta[t + 1])) / c[t + 1]
        g = alpha * beta
        g /= g.sum(axis=1, keepdims=True)
        xi = (alpha[:-1, :, None] * A[None] * (B[1:] * beta[1:])[:, None, :]) / c[1:, None, None]
        A = xi.sum(0) / xi.sum(0).sum(1, keepdims=True)
        pi = g[0]
        mu = (g * x[:, None]).sum(0) / g.sum(0)
        sd = np.sqrt((g * (x[:, None] - mu) ** 2).sum(0) / g.sum(0)) + 1e-8
    order = np.argsort(mu)  # estado 1 = média maior ("favorável")
    return {"mu": mu[order], "sd": sd[order], "A": A[np.ix_(order, order)], "pi": pi[order]}


def hmm_filter(x: np.ndarray, p: dict) -> np.ndarray:
    """Probabilidade filtrada (só passado) do estado favorável em cada t."""
    out = np.full(len(x), np.nan)
    a = p["pi"].copy()
    for t, v in enumerate(x):
        if np.isnan(v):
            continue
        a = a @ p["A"]
        b = np.exp(-0.5 * ((v - p["mu"]) / p["sd"]) ** 2) / p["sd"]
        a = a * b
        a /= a.sum()
        out[t] = a[1]
    return out
