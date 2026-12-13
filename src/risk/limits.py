"""Carregamento e validação dos limites de risco (somente leitura pelos agentes)."""
from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class PortfolioLimits(BaseModel):
    max_drawdown_pct: float = Field(default=10.0, gt=0)
    max_daily_loss_pct: float = Field(default=3.0, gt=0)
    max_open_positions: int = Field(default=5, ge=0)
    max_total_exposure_pct: float = Field(default=60.0, gt=0, le=100)
    max_position_pct_per_asset: float = Field(default=15.0, gt=0, le=100)
    min_minutes_between_trades_same_symbol: int = Field(default=30, ge=0)


class AssetLimits(BaseModel):
    max_volatility_pct: float = Field(default=8.0, gt=0)


class CircuitBreakerLimits(BaseModel):
    max_consecutive_losses: int = Field(default=4, ge=1)
    max_window_loss_pct: float = Field(default=5.0, gt=0)
    window_hours: int = Field(default=24, ge=1)
    cooldown_minutes: int = Field(default=240, ge=0)


class ExecutionLimits(BaseModel):
    environment: str = "simulation"
    allow_market_orders: bool = False
    default_order_type: str = "limit"


class RiskLimits(BaseModel):
    version: str = "1.0.0"
    portfolio: PortfolioLimits = Field(default_factory=PortfolioLimits)
    asset: AssetLimits = Field(default_factory=AssetLimits)
    circuit_breaker: CircuitBreakerLimits = Field(default_factory=CircuitBreakerLimits)
    execution: ExecutionLimits = Field(default_factory=ExecutionLimits)


def load_limits(path: str | Path = "config/risk_limits.yaml") -> RiskLimits:
    p = Path(path)
    if not p.exists():
        return RiskLimits()
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return RiskLimits.model_validate(data)
