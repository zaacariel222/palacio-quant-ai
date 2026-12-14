"""Probability of Backtest Overfitting (PBO) via CSCV.

Bailey, Borwein, López de Prado & Zhu (2016).
Não confundir com CPCV.

CSCV: divide a matriz T×N em S blocos (S par) e forma todas as
combinações de S/2 blocos como in-sample; o restante é out-of-sample.
PBO = fração de splits em que o vencedor IS fica abaixo da mediana OOS.
"""
from __future__ import annotations

from itertools import combinations
from math import comb, log
from typing import Callable

import numpy as np
from numpy.typing import NDArray


def sharpe_column(returns: NDArray[np.floating]) -> NDArray[np.floating]:
    """Sharpe por coluna (período)."""
    mean = returns.mean(axis=0)
    std = returns.std(axis=0, ddof=1)
    out = np.full_like(mean, -np.inf)
    mask = std > 0
    out[mask] = mean[mask] / std[mask]
    return out


def probability_of_backtest_overfitting(
    returns: NDArray[np.floating],
    n_blocks: int = 16,
    metric: Callable[[NDArray[np.floating]], NDArray[np.floating]] | None = None,
) -> dict:
    """Estima o PBO via CSCV.

    Args:
        returns: Matriz T × N (linhas = tempo, colunas = estratégias/trials).
        n_blocks: S (deve ser par).
        metric: Função que recebe matriz e devolve vetor de scores (default: Sharpe).

    Returns:
        Dicionário com pbo, n_combinations, logits, etc.
    """
    if n_blocks % 2 != 0 or n_blocks < 2:
        raise ValueError("n_blocks deve ser par e >= 2")
    T, N = returns.shape
    if T < n_blocks or N < 2:
        raise ValueError("matriz insuficiente")

    if metric is None:
        metric = sharpe_column

    block_size = T // n_blocks
    blocks = [returns[i * block_size:(i + 1) * block_size] for i in range(n_blocks)]
    # Último bloco absorve o resto
    if T % n_blocks:
        blocks[-1] = returns[(n_blocks - 1) * block_size:]

    half = n_blocks // 2
    logits: list[float] = []
    is_winners: list[int] = []
    oos_ranks: list[int] = []

    for is_blocks in combinations(range(n_blocks), half):
        is_mask = np.zeros(n_blocks, dtype=bool)
        is_mask[list(is_blocks)] = True
        is_data = np.vstack([blocks[i] for i in range(n_blocks) if is_mask[i]])
        oos_data = np.vstack([blocks[i] for i in range(n_blocks) if not is_mask[i]])

        is_scores = metric(is_data)
        oos_scores = metric(oos_data)

        # Vencedor IS (primeiro em caso de empate)
        winner = int(np.argmax(is_scores))
        is_winners.append(winner)

        # Rank OOS (1 = pior, N = melhor)
        oos_rank = int(np.sum(oos_scores < oos_scores[winner]) + 1)
        oos_ranks.append(oos_rank)

        # Relative rank ω = rank / (N + 1)
        omega = oos_rank / (N + 1.0)
        omega = min(max(omega, 1e-9), 1 - 1e-9)
        logit = log(omega / (1 - omega))
        logits.append(logit)

    logits_arr = np.array(logits)
    pbo = float(np.mean(logits_arr <= 0))

    return {
        "pbo": pbo,
        "n_combinations": len(logits),
        "n_blocks": n_blocks,
        "n_strategies": N,
        "logits": logits_arr.tolist(),
        "mean_logit": float(logits_arr.mean()),
        "median_logit": float(np.median(logits_arr)),
        "is_winners": is_winners,
        "oos_ranks": oos_ranks,
        "note": "PBO alto indica que a seleção IS não generaliza. Não é CPCV.",
    }
