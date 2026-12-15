"""Fase 12 — novas famílias de estratégias, causais (pos[t] usa só fech[0..t]).

Módulo SEPARADO de estrategias.py de propósito: a versão do código dos 320 000 checkpoints da Fase 11
(registro.versao_codigo) não inclui este arquivo, então nada antigo é refeito. As especificações novas levam
`versao_familias` (hash deste arquivo) na chave: mudar uma regra aqui refaz só as famílias novas.

Pré-declarado (antes de ver qualquer resultado): duas famílias com Holm próprio.
  A. novas ideias: momentum, reversão à média, rompimento, filtro de regime, dimensionamento por volatilidade.
  B. robustez da SMA 10/30 (candidata em ETH e SOL): vizinhas 8/24, 12/36 e 10/40. Se só 10/30 funcionar
     e as vizinhas não, o resultado é tratado como provável sobreajuste.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from estrategias import _media, sma

VERSAO = hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]


def _vol(f: np.ndarray, n: int) -> np.ndarray:
    r = np.concatenate([[0.0], f[1:] / f[:-1] - 1.0])
    m, m2 = _media(r, n), _media(r * r, n)
    return np.sqrt(np.maximum(m2 - m * m, 0) * n / (n - 1))


def momentum(janela: int = 90):
    def sinal(f):
        pos = np.zeros(len(f))
        pos[janela:] = (f[janela:] / f[:-janela] - 1 > 0).astype(float)
        return pos
    sinal.__name__ = f"momentum_{janela}"
    return sinal


def reversao(janela: int = 20, entrada: float = -1.5):
    """Compra quando o preço está `entrada` desvios abaixo da média de 20; sai ao voltar à média."""
    def sinal(f):
        m = _media(f, janela)
        m2 = _media(f * f, janela)
        dp = np.sqrt(np.maximum(m2 - m * m, 0))
        z = np.where(dp > 0, (f - m) / np.where(dp > 0, dp, 1), 0.0)
        pos, dentro = np.zeros(len(f)), False
        for t in range(janela, len(f)):
            if not dentro and z[t] <= entrada:
                dentro = True
            elif dentro and z[t] >= 0:
                dentro = False
            pos[t] = 1.0 if dentro else 0.0
        return pos
    sinal.__name__ = f"reversao_{janela}_{entrada}"
    return sinal


def rompimento(entrada: int = 20, saida: int = 10):
    """Donchian: compra ao fechar acima da máxima das 20 anteriores; sai abaixo da mínima das 10 anteriores."""
    def sinal(f):
        pos, dentro = np.zeros(len(f)), False
        for t in range(entrada, len(f)):
            if not dentro and f[t] > f[t - entrada:t].max():
                dentro = True
            elif dentro and f[t] < f[t - saida:t].min():
                dentro = False
            pos[t] = 1.0 if dentro else 0.0
        return pos
    sinal.__name__ = f"rompimento_{entrada}_{saida}"
    return sinal


def regime(lenta: int = 200, vol_max: float = 0.04):
    """Filtro de regime: comprado só acima da média de 200 dias e com volatilidade diária de 20 dias contida."""
    def sinal(f):
        m, v = _media(f, lenta), _vol(f, 20)
        return np.where(np.isnan(m) | np.isnan(v), 0.0, ((f > m) & (v <= vol_max)).astype(float))
    sinal.__name__ = f"regime_{lenta}_{vol_max}"
    return sinal


def vol_alvo(base, alvo: float = 0.02, janela: int = 20):
    """Dimensionamento: o sinal base vezes min(1, alvo / volatilidade realizada). Nunca alavanca."""
    def sinal(f):
        v = _vol(f, janela)
        tamanho = np.where(np.isnan(v) | (v <= 0), 0.0, np.minimum(1.0, alvo / np.where(v > 0, v, 1)))
        return base(f) * np.round(tamanho, 2)          # arredonda: evita trocas minúsculas a cada dia
    sinal.__name__ = f"{base.__name__}_volalvo_{alvo}"
    return sinal


FAMILIA_A = {
    "momentum_90": momentum(90),
    "reversao_20": reversao(20, -1.5),
    "rompimento_20_10": rompimento(20, 10),
    "regime_200": regime(200, 0.04),
    "sma_10_30_volalvo": vol_alvo(sma(10, 30), 0.02),
}
FAMILIA_B = {"sma_8_24": sma(8, 24), "sma_12_36": sma(12, 36), "sma_10_40": sma(10, 40)}
FAMILIAS = {**FAMILIA_A, **FAMILIA_B}
