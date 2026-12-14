"""Fase 11 — estratégias causais: pos[t] usa só fech[0..t]. Parâmetros congelados por nome."""
from __future__ import annotations

import numpy as np


def _media(x: np.ndarray, n: int) -> np.ndarray:
    c = np.cumsum(np.concatenate([[0.0], x]))
    m = np.full(len(x), np.nan)
    m[n - 1:] = (c[n:] - c[:-n]) / n
    return m


def caixa(f):
    return np.zeros(len(f))


def comprar_manter(f):
    return np.ones(len(f))


def sma(rapida: int, lenta: int):
    def sinal(f):
        a, b = _media(f, rapida), _media(f, lenta)
        return np.where(np.isnan(b), 0.0, (a > b).astype(float))
    sinal.__name__ = f"sma_{rapida}_{lenta}"
    return sinal


def adaptativa(janela: int = 20, vol_max: float = 0.02, tendencia_min: float = 0.001):
    """Seletor do Grok (adaptive.py): comprado só com tendência positiva e volatilidade contida; senão caixa."""
    def sinal(f):
        r = np.concatenate([[np.nan], f[1:] / f[:-1] - 1.0])        # r[t] conhecido no fechamento t
        m = _media(np.nan_to_num(r), janela)
        m2 = _media(np.nan_to_num(r) ** 2, janela)
        sd = np.sqrt(np.maximum(m2 - m ** 2, 0) * janela / (janela - 1))
        ok = np.arange(len(f)) >= janela
        return np.where(ok & (sd <= vol_max) & (m > tendencia_min), 1.0, 0.0)
    sinal.__name__ = f"adaptativa_{janela}_{vol_max}_{tendencia_min}"
    return sinal


# Conjunto fixo avaliado (cada um conta nas comparações múltiplas).
CANDIDATAS = {
    "caixa": caixa,
    "comprar_manter": comprar_manter,
    "sma_20_50": sma(20, 50),
    "sma_10_30": sma(10, 30),
    "sma_50_200": sma(50, 200),
    "adaptativa_grok": adaptativa(),
}
