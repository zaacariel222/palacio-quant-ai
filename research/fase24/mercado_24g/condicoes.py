"""Fase 24-G — módulo EXPERIMENTAL de condições de mercado (pesquisa; não ligado à operação oficial).

Todas as medidas são causais: o valor na barra i usa só dados até o fechamento de i.
Entrada: matrizes [barras × ativos] de fechamento `c` e volume em USDT `v` (NaN onde o ativo não negocia).

Condições de mercado (nível do universo, uma por barra):
- alta / baixa / lateral: índice de pesos iguais contra sua média de 120 barras (~20 dias) e amplitude
  (fração dos ativos acima da própria média de 120 barras);
- volatilidade_extrema: volatilidade de 30 barras do índice acima do percentil 90 dos 2190 anteriores (~1 ano);
- liquidez_insuficiente: mediana do volume de 20 barras abaixo do percentil 20 do ano anterior;
- correlacao_excessiva: correlação média entre os 30 ativos mais líquidos (60 barras) acima de 0,70;
- mudanca_de_regime: a amplitude cruzou 0,5 nas últimas 18 barras (~3 dias);
- risco_sistemico: queda do índice de 25% ou mais desde o pico de 540 barras (~90 dias) com correlação > 0,60.

Por ativo (matriz):
- liquidez_baixa: volume médio de 20 barras abaixo de um limite em USDT;
- pico_de_volume: volume da barra acima de 3× a mediana das 120 barras anteriores.
"""
from __future__ import annotations

import numpy as np

JANELA_TEND, JANELA_VOL, ANO, TRIM = 120, 30, 2190, 540


def _media_movel(x: np.ndarray, n: int) -> np.ndarray:
    """Média simples causal, NaN até haver n valores válidos consecutivos na janela."""
    x = np.asarray(x, float)
    unid = x.ndim == 1
    if unid:
        x = x[:, None]
    cs = np.cumsum(np.nan_to_num(x), axis=0); cnt = np.cumsum(~np.isnan(x), axis=0)
    s = cs.copy(); s[n:] -= cs[:-n]; k = cnt.copy(); k[n:] -= cnt[:-n]
    out = np.where(k == n, s / n, np.nan)
    return out[:, 0] if unid else out


def _percentil_causal(x: np.ndarray, janela: int, q: float, passo: int = 6) -> np.ndarray:
    """Percentil das `janela` barras ANTERIORES (exclui i), recalculado a cada `passo` barras (mantido entre elas)."""
    out = np.full(len(x), np.nan); atual = np.nan
    for i in range(len(x)):
        if i % passo == 0 and i >= janela // 4:
            w = x[max(0, i - janela):i]; w = w[np.isfinite(w)]
            atual = float(np.quantile(w, q)) if len(w) >= 20 else np.nan
        out[i] = atual
    return out


def indice_pesos_iguais(c: np.ndarray) -> np.ndarray:
    r = c[1:] / c[:-1] - 1
    rm = np.array([np.nanmean(x) if np.isfinite(x).any() else 0.0 for x in r])
    return np.concatenate([[1.0], np.cumprod(1 + rm)])


def amplitude(c: np.ndarray, n: int = JANELA_TEND) -> np.ndarray:
    m = _media_movel(c, n)
    acima = np.where(np.isfinite(m) & np.isfinite(c), (c > m).astype(float), np.nan)
    return np.array([np.nanmean(x) if np.isfinite(x).any() else np.nan for x in acima])


def correlacao_media(c: np.ndarray, v: np.ndarray, n: int = 60, k: int = 30, passo: int = 6) -> np.ndarray:
    T = len(c)
    r = np.vstack([np.full((1, c.shape[1]), np.nan), c[1:] / c[:-1] - 1])
    v20 = _media_movel(v, 20)
    out = np.full(T, np.nan); atual = np.nan
    for i in range(T):
        if i % passo == 0 and i >= n:
            w = r[i - n + 1:i + 1]
            ok = np.isfinite(w).all(axis=0) & np.isfinite(v20[i])
            idx = np.where(ok)[0]
            if len(idx) >= 5:
                idx = idx[np.argsort(-v20[i, idx])[:k]]
                m = np.corrcoef(w[:, idx].T)
                atual = float((m.sum() - len(idx)) / (len(idx) * (len(idx) - 1)))
        out[i] = atual
    return out


def condicoes(c: np.ndarray, v: np.ndarray) -> dict[str, np.ndarray]:
    ind = indice_pesos_iguais(c)
    m_ind = _media_movel(ind, JANELA_TEND)
    amp = amplitude(c)
    r_ind = np.concatenate([[0.0], ind[1:] / ind[:-1] - 1])
    vol = np.sqrt(np.maximum(_media_movel(r_ind ** 2, JANELA_VOL) - _media_movel(r_ind, JANELA_VOL) ** 2, 0))
    p90_vol = _percentil_causal(vol, ANO, 0.9)
    v20 = _media_movel(v, 20)
    liq_med = np.array([np.nanmedian(x) if np.isfinite(x).any() else np.nan for x in v20])
    p20_liq = _percentil_causal(liq_med, ANO, 0.2)
    corr = correlacao_media(c, v)
    pico = np.array([ind[max(0, i - TRIM + 1):i + 1].max() for i in range(len(ind))])
    queda = ind / pico - 1
    cruzou = np.zeros(len(c), bool)
    lado = amp >= 0.5
    for i in range(1, len(c)):
        cruzou[i] = np.isfinite(amp[i]) and np.isfinite(amp[i - 1]) and lado[i] != lado[i - 1]
    mudou = np.array([cruzou[max(0, i - 17):i + 1].any() for i in range(len(c))])
    alta = (ind > m_ind) & (amp > 0.6)
    baixa = (ind < m_ind) & (amp < 0.4)
    return {
        "indice": ind, "amplitude": amp, "volatilidade": vol, "correlacao": corr, "queda_do_pico": queda,
        "alta": alta, "baixa": baixa, "lateral": ~alta & ~baixa & np.isfinite(m_ind) & np.isfinite(amp),
        "volatilidade_extrema": np.nan_to_num(vol > p90_vol, nan=0).astype(bool),
        "liquidez_insuficiente": np.nan_to_num(liq_med < p20_liq, nan=0).astype(bool),
        "correlacao_excessiva": np.nan_to_num(corr > 0.70, nan=0).astype(bool),
        "mudanca_de_regime": mudou,
        "risco_sistemico": (queda <= -0.25) & np.nan_to_num(corr > 0.60, nan=0).astype(bool),
    }


def liquidez_baixa(v: np.ndarray, limite_usdt: float) -> np.ndarray:
    return ~(_media_movel(v, 20) >= limite_usdt)


def pico_de_volume(v: np.ndarray, mult: float = 3.0, n: int = 120, passo: int = 1) -> np.ndarray:
    """Volume da barra i acima de mult × mediana das n barras ANTERIORES (exclui i)."""
    T, K = v.shape
    out = np.zeros((T, K), bool)
    for i in range(n, T, passo):
        med = np.nanmedian(v[i - n:i], axis=0)
        out[i] = np.nan_to_num(v[i] > mult * med, nan=0).astype(bool)
    return out
