"""Purged K-Fold Cross-Validation (López de Prado).

Remove amostras que se sobrepõem no tempo (purge) e aplica embargo
para evitar leakage de informação entre treino e teste em séries temporais financeiras.

Referência: Advances in Financial Machine Learning, Cap. 7.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterator, Sequence

import numpy as np
from numpy.typing import NDArray

from palacio.data.binance import Candle
from palacio.backtest.engine import Costs, Result, Strategy, run_backtest


@dataclass(frozen=True)
class PurgedFold:
    """Um fold com índices de treino e teste após purge e embargo."""
    train_idx: NDArray[np.int64]
    test_idx: NDArray[np.int64]
    fold: int


def get_purged_kfold_indices(
    n_samples: int,
    n_splits: int = 5,
    embargo_pct: float = 0.01,
    purge_pct: float = 0.0,
) -> list[PurgedFold]:
    """Gera índices de Purged K-Fold.

    Args:
        n_samples: Número total de observações (candles).
        n_splits: Número de folds.
        embargo_pct: Percentual de embargo após o teste (evita leakage imediato).
        purge_pct: Percentual de purge (remoção de amostras sobrepostas).
                   0.0 = apenas embargo; >0 remove mais amostras no treino.

    Returns:
        Lista de PurgedFold.
    """
    if n_splits < 2:
        raise ValueError("n_splits deve ser >= 2")
    if not 0 <= embargo_pct < 1:
        raise ValueError("embargo_pct deve estar em [0, 1)")
    if not 0 <= purge_pct < 1:
        raise ValueError("purge_pct deve estar em [0, 1)")

    indices = np.arange(n_samples)
    fold_size = n_samples // n_splits
    embargo = max(1, int(n_samples * embargo_pct))
    purge = max(0, int(n_samples * purge_pct))

    folds: list[PurgedFold] = []
    for k in range(n_splits):
        test_start = k * fold_size
        test_end = (k + 1) * fold_size if k < n_splits - 1 else n_samples
        test_idx = indices[test_start:test_end]

        # Treino = tudo menos o teste, com purge e embargo
        train_mask = np.ones(n_samples, dtype=bool)
        # Remove o período de teste
        train_mask[test_start:test_end] = False
        # Embargo após o teste
        embargo_end = min(n_samples, test_end + embargo)
        train_mask[test_end:embargo_end] = False
        # Purge antes do teste (opcional, para labels que dependem de futuro)
        if purge > 0:
            purge_start = max(0, test_start - purge)
            train_mask[purge_start:test_start] = False

        train_idx = indices[train_mask]
        if len(train_idx) == 0 or len(test_idx) == 0:
            continue
        folds.append(PurgedFold(train_idx=train_idx, test_idx=test_idx, fold=k))

    return folds


def purged_kfold_backtest(
    candles: Sequence[Candle],
    strategy_factory: Callable[..., Strategy],
    param_grid: list[dict],
    interval: str,
    n_splits: int = 5,
    embargo_pct: float = 0.01,
    purge_pct: float = 0.0,
    costs: Costs = Costs(),
    capital: float = 10_000.0,
) -> list[dict]:
    """Executa Purged K-Fold no backtest.

    Para cada fold:
    1. Seleciona melhores parâmetros no treino (sem leakage).
    2. Avalia no teste.

    Args:
        candles: Sequência completa de candles.
        strategy_factory: Função que recebe **params e retorna Strategy.
        param_grid: Lista de dicionários de parâmetros a testar.
        interval: Intervalo dos candles (ex: "1h").
        n_splits: Número de folds.
        embargo_pct: Percentual de embargo.
        purge_pct: Percentual de purge.
        costs: Custos de transação.
        capital: Capital inicial.

    Returns:
        Lista de resultados por fold (params escolhidos + métricas do teste).
    """
    if not param_grid:
        raise ValueError("param_grid não pode ser vazio")
    n = len(candles)
    folds = get_purged_kfold_indices(n, n_splits, embargo_pct, purge_pct)
    if not folds:
        raise ValueError("Nenhum fold válido gerado")

    results: list[dict] = []
    for fold in folds:
        # Treino: seleciona melhor parâmetro
        train_candles = [candles[i] for i in fold.train_idx]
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

        # Teste: avalia com os parâmetros escolhidos
        test_start_global = int(fold.test_idx[0])
        warmup = max(0, test_start_global - 200)
        test_window = candles[warmup: int(fold.test_idx[-1]) + 1]
        start_offset = test_start_global - warmup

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
                "fold": fold.fold,
                "train_size": len(fold.train_idx),
                "test_size": len(fold.test_idx),
                "params": best_params,
                **test_result.metrics,
            })
        except Exception:
            continue

    return results


def summary_purged_kfold(results: list[dict]) -> dict:
    """Resume métricas agregadas dos folds."""
    if not results:
        return {"n_folds": 0, "mean_return_pct": None, "std_return_pct": None}
    returns = [r["return_pct"] for r in results if r.get("return_pct") is not None]
    if not returns:
        return {"n_folds": len(results), "mean_return_pct": None, "std_return_pct": None}
    arr = np.array(returns)
    return {
        "n_folds": len(results),
        "mean_return_pct": float(arr.mean()),
        "std_return_pct": float(arr.std(ddof=1)) if len(arr) > 1 else 0.0,
        "min_return_pct": float(arr.min()),
        "max_return_pct": float(arr.max()),
        "positive_folds": int((arr > 0).sum()),
    }


def embargo_sensitivity(
    candles: Sequence[Candle],
    strategy_factory: Callable[..., Strategy],
    param_grid: list[dict],
    interval: str,
    embargo_values: list[float] | None = None,
    n_splits: int = 5,
    purge_pct: float = 0.0,
    costs: Costs = Costs(),
    capital: float = 10_000.0,
) -> dict[float, dict]:
    """Analisa o impacto de diferentes valores de embargo.

    Returns:
        Dicionário {embargo_pct: summary}.
    """
    if embargo_values is None:
        embargo_values = [0.0, 0.005, 0.01, 0.02, 0.05]

    out: dict[float, dict] = {}
    for e in embargo_values:
        try:
            results = purged_kfold_backtest(
                candles=candles,
                strategy_factory=strategy_factory,
                param_grid=param_grid,
                interval=interval,
                n_splits=n_splits,
                embargo_pct=e,
                purge_pct=purge_pct,
                costs=costs,
                capital=capital,
            )
            out[e] = summary_purged_kfold(results)
        except Exception as exc:
            out[e] = {"error": str(exc)}
    return out
