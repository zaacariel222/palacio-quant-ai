"""Combinatorial Purged Cross-Validation (CPCV) — López de Prado.

Gera múltiplos caminhos de backtest out-of-sample a partir de todas as
combinações de grupos de teste, com purge e embargo.

Referência: Advances in Financial Machine Learning, Cap. 12.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Callable, Sequence

import numpy as np
from numpy.typing import NDArray

from palacio.data.binance import Candle
from palacio.backtest.engine import Costs, Strategy, run_backtest
from palacio.backtest.purged_kfold import get_purged_kfold_indices


@dataclass(frozen=True)
class CPCVConfig:
    """Configuração do CPCV."""
    n_groups: int = 6          # N
    n_test_groups: int = 2     # k
    embargo_pct: float = 0.01
    purge_pct: float = 0.0


def n_splits(n_groups: int, n_test_groups: int) -> int:
    """Número de splits = C(N, k)."""
    from math import comb
    return comb(n_groups, n_test_groups)


def n_paths(n_groups: int, n_test_groups: int) -> int:
    """Número de caminhos completos = C(N-1, k-1)."""
    from math import comb
    return comb(n_groups - 1, n_test_groups - 1)


def generate_group_indices(n_samples: int, n_groups: int) -> list[NDArray[np.int64]]:
    """Divide a série em N grupos contíguos."""
    if n_groups < 2:
        raise ValueError("n_groups >= 2")
    group_size = n_samples // n_groups
    groups = []
    for i in range(n_groups):
        start = i * group_size
        end = n_samples if i == n_groups - 1 else (i + 1) * group_size
        groups.append(np.arange(start, end))
    return groups


def generate_cpcv_splits(
    n_samples: int,
    n_groups: int = 6,
    n_test_groups: int = 2,
    embargo_pct: float = 0.01,
    purge_pct: float = 0.0,
) -> list[tuple[NDArray[np.int64], NDArray[np.int64]]]:
    """Gera todos os splits (train_idx, test_idx) do CPCV com purge/embargo.

    Returns:
        Lista de (train_idx, test_idx) para cada combinação.
    """
    if n_test_groups >= n_groups:
        raise ValueError("n_test_groups deve ser < n_groups")

    groups = generate_group_indices(n_samples, n_groups)
    splits: list[tuple[NDArray[np.int64], NDArray[np.int64]]] = []

    for test_group_ids in combinations(range(n_groups), n_test_groups):
        # Monta o índice de teste (união dos grupos de teste)
        test_idx = np.concatenate([groups[g] for g in test_group_ids])
        test_idx.sort()

        # Máscara de treino inicial = tudo menos o teste
        train_mask = np.ones(n_samples, dtype=bool)
        train_mask[test_idx] = False

        # Aplica embargo após cada bloco de teste
        embargo = max(1, int(n_samples * embargo_pct))
        for g in test_group_ids:
            end = groups[g][-1] + 1
            embargo_end = min(n_samples, end + embargo)
            train_mask[end:embargo_end] = False

        # Aplica purge antes de cada bloco de teste (se purge_pct > 0)
        if purge_pct > 0:
            purge = max(1, int(n_samples * purge_pct))
            for g in test_group_ids:
                start = groups[g][0]
                purge_start = max(0, start - purge)
                train_mask[purge_start:start] = False

        train_idx = np.where(train_mask)[0]
        if len(train_idx) > 0 and len(test_idx) > 0:
            splits.append((train_idx, test_idx))

    return splits


def cpcv_backtest(
    candles: Sequence[Candle],
    strategy_factory: Callable[..., Strategy],
    param_grid: list[dict],
    interval: str,
    config: CPCVConfig = CPCVConfig(),
    costs: Costs = Costs(),
    capital: float = 10_000.0,
) -> list[dict]:
    """Executa CPCV no backtest.

    Para cada split:
    1. Seleciona melhores parâmetros no treino (purged).
    2. Avalia no teste.

    Returns:
        Lista de resultados por split.
    """
    n = len(candles)
    splits = generate_cpcv_splits(
        n, config.n_groups, config.n_test_groups,
        config.embargo_pct, config.purge_pct,
    )
    if not splits:
        raise ValueError("Nenhum split CPCV gerado")

    results: list[dict] = []
    for i, (train_idx, test_idx) in enumerate(splits):
        # Treino
        train_candles = [candles[j] for j in train_idx]
        best_params = None
        best_score = float("-inf")
        for params in param_grid:
            try:
                res = run_backtest(
                    train_candles,
                    strategy_factory(**params),
                    interval,
                    capital=capital,
                    costs=costs,
                )
                score = res.metrics.get("return_pct") or float("-inf")
                if score > best_score:
                    best_score = score
                    best_params = params
            except Exception:
                continue

        if best_params is None:
            continue

        # Teste (com warmup)
        test_start = int(test_idx[0])
        warmup = max(0, test_start - 200)
        test_window = candles[warmup: int(test_idx[-1]) + 1]
        start_offset = test_start - warmup

        try:
            test_result = run_backtest(
                test_window,
                strategy_factory(**best_params),
                interval,
                capital=capital,
                costs=costs,
                start=start_offset,
            )
            results.append({
                "split": i,
                "train_size": len(train_idx),
                "test_size": len(test_idx),
                "params": best_params,
                **test_result.metrics,
            })
        except Exception:
            continue

    return results


def summary_cpcv(results: list[dict]) -> dict:
    """Resume a distribuição de resultados do CPCV."""
    if not results:
        return {"n_splits": 0, "mean_return_pct": None}
    returns = [r["return_pct"] for r in results if r.get("return_pct") is not None]
    if not returns:
        return {"n_splits": len(results), "mean_return_pct": None}
    arr = np.array(returns)
    return {
        "n_splits": len(results),
        "mean_return_pct": float(arr.mean()),
        "std_return_pct": float(arr.std(ddof=1)) if len(arr) > 1 else 0.0,
        "median_return_pct": float(np.median(arr)),
        "min_return_pct": float(arr.min()),
        "max_return_pct": float(arr.max()),
        "positive_ratio": float((arr > 0).mean()),
        "n_positive": int((arr > 0).sum()),
    }
