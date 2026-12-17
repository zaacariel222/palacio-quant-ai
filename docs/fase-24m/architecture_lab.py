"""Laboratório de competição entre arquiteturas.

Compara cinco arquiteturas sob condições idênticas.
Não inventa vencedores. Registra INCONCLUSIVO quando dados insuficientes.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import numpy as np


class Architecture(Enum):
    A_MINIMAL = "A_TREND_VOLUME_SENTINEL"
    B_CORE6 = "B_CORE_6_MODULES"
    C_FULL24 = "C_FULL_24_AGENTS"
    D_MEGABRAIN = "D_MEGA_BRAIN"
    E_SIMPLE = "E_SIMPLE_DETERMINISTIC"


@dataclass
class ArchitectureResult:
    name: str
    return_net: float | None
    drawdown: float | None
    sharpe: float | None
    trades: int | None
    costs: float | None
    status: str  # EVALUATED, INCONCLUSIVO, EQUIVALENT
    notes: str


def evaluate_architecture(
    signals: np.ndarray,
    returns: np.ndarray,
    cost_per_trade: float = 0.0016,
    name: str = "unknown",
) -> ArchitectureResult:
    """Avalia uma arquitetura com dados fornecidos.

    Retorna INCONCLUSIVO se dados insuficientes.
    """
    if len(signals) < 10 or len(returns) < 10:
        return ArchitectureResult(
            name=name,
            return_net=None,
            drawdown=None,
            sharpe=None,
            trades=None,
            costs=None,
            status="INCONCLUSIVO",
            notes="Dados insuficientes (< 10 observações)",
        )

    n = min(len(signals), len(returns))
    sig = signals[:n]
    ret = returns[:n]

    # Alinhamento causal
    pos = np.zeros(n)
    pos[1:] = sig[:-1]

    pnl = pos * ret
    changes = np.abs(np.diff(pos, prepend=0))
    costs = changes * cost_per_trade
    net = pnl - costs

    total_return = float(np.sum(net))
    equity = np.cumsum(net)
    peak = np.maximum.accumulate(equity)
    dd = float(np.min(equity - peak)) if len(equity) else 0.0

    std = net.std()
    sharpe = float(net.mean() / std * np.sqrt(365)) if std > 0 else 0.0

    return ArchitectureResult(
        name=name,
        return_net=total_return,
        drawdown=dd,
        sharpe=sharpe,
        trades=int(changes.sum()),
        costs=float(costs.sum()),
        status="EVALUATED",
        notes="",
    )


def compare_architectures(
    results: list[ArchitectureResult],
) -> dict:
    """Compara arquiteturas. Não inventa vencedor.

    Retorna TODAS REPROVADAS se nenhuma tiver retorno positivo.
    Retorna INCONCLUSIVO se dados insuficientes.
    """
    evaluated = [r for r in results if r.status == "EVALUATED"]
    inconclusive = [r for r in results if r.status == "INCONCLUSIVO"]

    if not evaluated:
        return {
            "winner": None,
            "status": "INCONCLUSIVO",
            "reason": "Nenhuma arquitetura com dados suficientes",
            "results": results,
        }

    positive = [r for r in evaluated if r.return_net and r.return_net > 0]

    if not positive:
        return {
            "winner": None,
            "status": "TODAS REPROVADAS",
            "reason": "Nenhuma arquitetura com retorno líquido positivo",
            "results": results,
        }

    # Não declara vencedor sem validação fora da amostra
    return {
        "winner": None,
        "status": "REQUER VALIDAÇÃO FORA DA AMOSTRA",
        "candidates": [r.name for r in positive],
        "results": results,
    }


def check_equivalence(
    results: list[ArchitectureResult],
    tolerance: float = 0.001,
) -> list[tuple[str, str]]:
    """Identifica arquiteturas funcionalmente equivalentes."""
    equivalents = []
    evaluated = [r for r in results if r.status == "EVALUATED" and r.return_net is not None]

    for i, a in enumerate(evaluated):
        for b in evaluated[i + 1 :]:
            if abs(a.return_net - b.return_net) < tolerance:
                equivalents.append((a.name, b.name))

    return equivalents
