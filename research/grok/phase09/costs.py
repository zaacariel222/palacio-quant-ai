"""Custos padronizados com o motor oficial (claude/correcoes-beta-064).

Simulador (broker.py):
- fee_pct = 0.10% por lado
- slippage_pct = 0.05% por lado

Backtest (engine.py):
- fee_pct = 0.10%
- slippage_pct = 0.05%
- spread_pct = 0.02% (metade por lado = 0.01%)

Cenários comparáveis:
- simulator: fee + slippage (sem spread explícito)
- backtest: fee + slippage + spread/2
- adverse: 2x backtest (stress)
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CostScenario:
    name: str
    fee_pct: float      # por lado
    slippage_pct: float # por lado
    spread_half_pct: float  # metade do spread, por lado

    @property
    def per_side(self) -> float:
        return self.fee_pct + self.slippage_pct + self.spread_half_pct


SIMULATOR = CostScenario("simulator", fee_pct=0.0010, slippage_pct=0.0005, spread_half_pct=0.0)
BACKTEST = CostScenario("backtest", fee_pct=0.0010, slippage_pct=0.0005, spread_half_pct=0.0001)
ADVERSE = CostScenario("adverse", fee_pct=0.0020, slippage_pct=0.0010, spread_half_pct=0.0002)

SCENARIOS = {"simulator": SIMULATOR, "backtest": BACKTEST, "adverse": ADVERSE}
