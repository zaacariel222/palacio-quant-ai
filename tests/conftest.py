from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path

import pytest

from palacio.risk.engine import RiskEngine
from palacio.risk.limits import load_limits
from palacio.schemas import Action, Decision, Evidence, Kind, Quote
from palacio.simulation.broker import SimulatedBroker

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 1, 15, 12, tzinfo=timezone.utc)


def quote(price="100", vol="2", at=NOW, symbol="BTCUSDT"):
    return {symbol: Quote(symbol=symbol, price=D(price), volatility_pct=None if vol is None else D(vol),
                          observed_at=at, source="teste")}


def order(action=Action.BUY, qty="5", price="100", symbol="BTCUSDT", now=NOW):
    ev = Evidence(statement="x", source="teste", observed_at=now, kind=Kind.FACT)
    return Decision(action=action, symbol=symbol, quantity=D(qty), price=D(price), rationale="teste",
                    evidence=(ev,), created_at=now, valid_until=now + timedelta(seconds=60))


@pytest.fixture
def engine():
    return RiskEngine(load_limits(ROOT / "config/risk_limits.yaml"))


@pytest.fixture
def broker(engine):
    return SimulatedBroker(engine, D("10000"))
