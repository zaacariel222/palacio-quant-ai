from decimal import Decimal
from pathlib import Path

import yaml
from pydantic import Field

from palacio.schemas import Frozen


class RiskLimits(Frozen):
    allowed_symbols: frozenset[str] = Field(min_length=1)
    max_position_pct: Decimal = Field(gt=0, le=100)
    max_total_exposure_pct: Decimal = Field(gt=0, le=100)
    max_open_positions: int = Field(gt=0)
    max_daily_loss_pct: Decimal = Field(gt=0, le=100)
    max_drawdown_pct: Decimal = Field(gt=0, le=100)
    max_consecutive_losses: int = Field(gt=0)
    cooldown_minutes: int = Field(ge=0)
    min_seconds_between_buys: int = Field(ge=0)
    max_volatility_pct: Decimal = Field(gt=0)
    max_data_age_seconds: int = Field(gt=0)
    max_price_deviation_pct: Decimal = Field(ge=0)
    stop_loss_pct: Decimal = Field(gt=0, lt=100)
    take_profit_pct: Decimal = Field(gt=0)


def load_limits(path: str | Path) -> RiskLimits:
    return RiskLimits.model_validate(yaml.safe_load(Path(path).read_text("utf-8")))
