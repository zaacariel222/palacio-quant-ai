"""Adaptador arena v1 -> v2 — Quant Research Lab, Fase 05.2 (W3).

Importa as estratégias da Fase 05 (``quant-arena/strategies.py``) por
caminho, sem copiar o código delas e sem editar ``quant-arena/``,
e roda os sinais no motor v2 (``engine_v2.ArenaV2``) com o ``CostModel``
unificado. Também oferece ``run_v1`` para reproduzir os números da
Fase 05 com o motor original, permitindo comparar v1 vs. v2 lado a lado.

Uso:
    from adapter import run_strategy_v2, STRATEGY_NAMES
    res = run_strategy_v2("trend_following", prices, volumes=volumes)
"""

from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_LAB = os.path.dirname(_HERE)
_ARENA_DIR = os.path.join(_LAB, "..", "quant-arena")
_ARENA_DIR = os.path.normpath(_ARENA_DIR)
for _p in (_HERE, _ARENA_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cost_model import CostModel  # noqa: E402
from engine_v2 import ArenaV2  # noqa: E402

import strategies as strategies_v1  # noqa: E402
from arena import Arena as ArenaV1  # noqa: E402

STRATEGY_NAMES = list(strategies_v1.STRATEGIES.keys())


def signals_for(name: str, prices: list[float],
                volumes: list[float] | None = None) -> list[int]:
    """Sinais da estratégia da Fase 05 para a série ``prices``."""
    if name not in strategies_v1.STRATEGIES:
        raise ValueError(f"estratégia desconhecida: {name}")
    if name == "volume":
        return strategies_v1.volume_strategy(prices, volumes)
    return strategies_v1.STRATEGIES[name](prices)


def run_strategy_v2(name: str, prices: list[float],
                    volumes: list[float] | None = None,
                    cost_model: CostModel | None = None,
                    initial_capital: float = 10_000.0) -> dict:
    """Roda a estratégia da Fase 05 no motor v2 com custos unificados."""
    signals = signals_for(name, prices, volumes)
    res = ArenaV2(prices, cost_model=cost_model or CostModel(),
                  initial_capital=initial_capital,
                  volumes=volumes).run(signals)
    res["strategy"] = name
    res["signals"] = signals
    return res


def run_strategy_v1(name: str, prices: list[float],
                    volumes: list[float] | None = None,
                    fee_rate: float = 0.001, slippage_rate: float = 0.0005,
                    initial_capital: float = 10_000.0) -> dict:
    """Roda a estratégia da Fase 05 no motor original (v1), para comparação."""
    signals = signals_for(name, prices, volumes)
    res = ArenaV1(prices, fee_rate=fee_rate, slippage_rate=slippage_rate,
                  initial_capital=initial_capital).run(signals)
    res["strategy"] = name
    res["signals"] = signals
    return res


def compare_v1_v2(name: str, prices: list[float],
                  volumes: list[float] | None = None) -> dict:
    """Compara v1 (taxa+slippage) com v2 no modo ``arena_v1`` (mesmos
    custos): as equities finais devem coincidir (teste em test_costs.py).
    """
    v1 = run_strategy_v1(name, prices, volumes)
    v2 = run_strategy_v2(name, prices, volumes,
                         cost_model=CostModel.arena_v1())
    return {
        "strategy": name,
        "v1_final_equity": v1["equity"][-1],
        "v2_final_equity": v2["equity"][-1],
        "diff": v2["equity"][-1] - v1["equity"][-1],
        "v1_n_trades": len(v1["trades"]),
        "v2_n_trades": len(v2["trades"]),
    }
