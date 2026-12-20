import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path
from uuid import uuid4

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


@pytest.fixture(params=["sqlite", "postgres"])
def target(request, tmp_path):
    """O mesmo teste nos dois bancos; PostgreSQL só com PALACIO_TEST_DATABASE_URL (o CI define)."""
    if request.param == "sqlite":
        yield str(tmp_path / "alvo.db")
        return
    url = os.environ.get("PALACIO_TEST_DATABASE_URL")
    if not url:
        pytest.skip("PALACIO_TEST_DATABASE_URL ausente")
    import psycopg
    schema = f"t_{uuid4().hex}"
    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute(f"CREATE SCHEMA {schema}")
        yield f"{url}?options=-csearch_path%3D{schema}"
        admin.execute(f"DROP SCHEMA {schema} CASCADE")


@pytest.fixture
def redis_url():
    url = os.environ.get("PALACIO_TEST_REDIS_URL")
    if not url:
        pytest.skip("PALACIO_TEST_REDIS_URL ausente")
    return url


@pytest.fixture
def comportamento_anterior(monkeypatch):
    """Liga o que ficou desativado (liberar reenvio; manter à venda posição incerta) para continuar REPRODUZINDO o
    comportamento anterior. O padrão é testado em `test_bloqueadores.py`."""
    from palacio.exchange.contas_testnet import ContaTestnet
    monkeypatch.setattr(ContaTestnet, "liberacao_manual", True)
