"""Fase 11 — simulação com alinhamento temporal explícito.

Convenção (igual à sombra SMA 20/50 oficial): a posição p[t] é decidida no FECHAMENTO do dia t usando só
fechamentos 0..t e é mantida durante o retorno do dia t+1. Retorno líquido do dia t+1:
    g[t+1] = p[t] * r[t+1] - |p[t] - p[t-1]| * custo_lado
Custos (por lado, iguais aos do motor oficial): taxa 0,10% + derrapagem 0,05% = 0,15%. Adverso: o dobro.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

CUSTO_OFICIAL = 0.0010 + 0.0005
CUSTO_ADVERSO = 2 * CUSTO_OFICIAL
DIAS_ANO = 365


def retornos_liquidos(fech: np.ndarray, pos: np.ndarray, custo: float = CUSTO_OFICIAL) -> np.ndarray:
    fech, pos = np.asarray(fech, float), np.asarray(pos, float)
    assert len(fech) == len(pos)
    r = fech[1:] / fech[:-1] - 1.0
    troca = np.abs(np.diff(np.concatenate([[0.0], pos])))[:-1]     # troca feita no fechamento t
    return pos[:-1] * r - troca * custo


@dataclass
class Metricas:
    retorno_total: float
    cagr: float
    volatilidade: float
    sharpe: float
    drawdown_max: float
    exposicao: float
    trocas: int
    dias: int

    def dict(self):
        return asdict(self)


def metricas(g: np.ndarray, pos: np.ndarray | None = None) -> Metricas:
    g = np.asarray(g, float)
    curva = np.cumprod(1.0 + g)
    total = float(curva[-1] - 1.0) if len(g) else 0.0
    anos = len(g) / DIAS_ANO
    cagr = float((1 + total) ** (1 / anos) - 1) if anos > 0 and total > -1 else -1.0
    sd = float(g.std(ddof=1)) if len(g) > 1 else 0.0
    sharpe = float(g.mean() / sd * np.sqrt(DIAS_ANO)) if sd > 0 else 0.0
    pico = np.maximum.accumulate(np.concatenate([[1.0], curva]))
    dd = float((np.concatenate([[1.0], curva]) / pico - 1).min())
    exp = float(np.mean(pos[:-1] != 0)) if pos is not None else float("nan")
    trocas = int(np.count_nonzero(np.diff(np.concatenate([[0.0], pos])))) if pos is not None else 0
    return Metricas(total, cagr, sd * np.sqrt(DIAS_ANO), sharpe, dd, exp, trocas, len(g))
