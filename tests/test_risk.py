from datetime import timedelta
from decimal import Decimal as D

import pytest
from pydantic import ValidationError

from conftest import NOW, order, quote
from palacio.schemas import Action, Decision


def test_approves_order_within_limits(broker):
    result, fill = broker.execute(order(), quote(), NOW)
    assert result.approved and fill.price > D("100")  # slippage contra o comprador
    assert broker.portfolio.cash < D("9500")


@pytest.mark.parametrize("decision,quotes,reason", [
    (order(qty="11"), quote(), "exposição por ativo"),
    (order(symbol="XRPUSDT"), quote(symbol="XRPUSDT"), "não autorizado"),
    (order(), {}, "sem cotação"),
    (order(), quote(at=NOW - timedelta(seconds=61)), "desatualizada"),
    (order(), quote(vol="9"), "volatilidade acima"),
    (order(), quote(vol=None), "volatilidade desconhecida"),
    (order(price="90"), quote(), "distante"),
])
def test_blocks(broker, decision, quotes, reason):
    result, fill = broker.execute(decision, quotes, NOW)
    assert fill is None and reason in " ".join(result.reasons)


def test_expired_decision(broker):
    later = NOW + timedelta(seconds=61)
    result, _ = broker.execute(order(), quote(at=later), later)
    assert result.reasons == ("decisão expirada",)


def test_duplicate_is_not_executed_twice(broker):
    decision = order()
    broker.execute(decision, quote(), NOW)
    result, fill = broker.execute(decision, quote(), NOW)
    assert fill is None and result.reasons == ("ordem duplicada",)
    assert len(broker.fills) == 1


def test_no_short_selling(broker):
    result, _ = broker.execute(order(Action.SELL), quote(), NOW)
    assert not result.approved


def test_halt_blocks_buys_but_allows_close(broker):
    broker.execute(order(), quote(), NOW)
    broker.execute(Decision(action=Action.HALT, rationale="falha", valid_until=NOW), {}, NOW)
    later = NOW + timedelta(seconds=600)
    q = quote(at=later)
    buy, _ = broker.execute(order(now=later, qty="1"), q, later)
    close, fill = broker.execute(order(Action.CLOSE, now=later), q, later)
    assert "sistema em HALT" in buy.reasons
    assert close.approved and fill and not broker.portfolio.positions


@pytest.mark.parametrize("field,value,reason", [
    ("day_start_equity", D("10400"), "perda diária"),
    ("peak_equity", D("11200"), "drawdown"),
])
def test_loss_limits(broker, field, value, reason):
    broker.portfolio.day = NOW.date()
    setattr(broker.portfolio, field, value)
    result, _ = broker.execute(order(), quote(), NOW)
    assert reason in " ".join(result.reasons)


def test_consecutive_losses_cooldown(broker):
    p = broker.portfolio
    p.consecutive_losses, p.last_loss_at = 3, NOW
    assert "circuit breaker" in " ".join(broker.execute(order(), quote(), NOW)[0].reasons)
    later = NOW + timedelta(minutes=241)
    assert broker.execute(order(now=later), quote(at=later), later)[0].approved


def test_order_without_evidence_is_invalid():
    with pytest.raises(ValidationError):
        Decision(action=Action.BUY, symbol="BTCUSDT", quantity=D(1), price=D(1),
                 rationale="x", valid_until=NOW)


@pytest.mark.parametrize("bad", ["NaN", "Infinity", "-1"])
def test_rejects_invalid_numbers(bad):
    with pytest.raises(ValidationError):
        order(qty=bad)


def test_limits_are_immutable(engine):
    with pytest.raises(ValidationError):
        engine.limits.max_drawdown_pct = D(99)
