"""Gestão de risco: saídas automáticas, duplicidade, aprovação independente e recuperação."""
from datetime import timedelta
from decimal import Decimal as D

import pytest

from conftest import NOW, order, quote
from palacio.risk.engine import RiskEngine
from palacio.schemas import Action, RiskResult
from palacio.simulation.broker import LeaseLost, SimulatedBroker
from palacio.store import Store


def opened(engine, store=None, **kw):
    broker = SimulatedBroker(engine, D("10000"), store=store or Store(), **kw)
    assert broker.execute(order(), quote(), NOW)[1]
    return broker


def later(seconds):
    return NOW + timedelta(seconds=seconds)


def prices(price, seconds=10, **kw):
    return quote(price, at=later(seconds), vol=None, **kw), later(seconds)


@pytest.mark.parametrize("price,kind", [("96", "stop_loss"), ("107", "take_profit")])
def test_automatic_exit_closes_the_whole_position(engine, price, kind):
    broker = opened(engine)
    assert broker.protect(*prices("101")) == []          # dentro da faixa: nada acontece
    (done, result, fill), = broker.protect(*prices(price))
    assert done == kind and result.approved and fill.quantity == 5 and fill.origin == kind
    assert not broker.portfolio.positions and not broker.portfolio.protection
    assert (fill.realized_pnl < 0) == (kind == "stop_loss")
    assert broker.protect(*prices(price)) == []           # não vende duas vezes
    assert broker.reconcile() is None


def test_gap_fills_at_the_available_price_not_at_the_stop(engine):
    broker = opened(engine)
    (_, _, fill), = broker.protect(*prices("80"))
    assert fill.price < D("80")


def test_stop_works_while_halted_and_without_volatility(engine):
    broker = opened(engine)
    broker._store.put("halt", True)
    assert broker.protect(*prices("90"))[0][2]


def test_stale_quote_never_triggers_an_exit(engine):
    broker = opened(engine)
    old = quote("50", at=later(10))
    (_, result, fill), = broker.protect(old, later(100))
    assert fill is None and "desatualizada" in result.reasons[0] and broker.portfolio.positions
    assert broker.protect(quote("50", at=later(101)), later(101))[0][2]   # recusada antes, executa agora


def test_one_asset_without_quote_does_not_block_the_stop_of_another(engine):
    broker = opened(engine)
    eth = order(symbol="ETHUSDT", qty="2")
    assert broker.execute(eth, {**quote(), **quote(symbol="ETHUSDT")}, NOW)[1]
    quotes, now = prices("90")
    assert broker.protect(quotes, now)[0][2].symbol == "BTCUSDT"
    assert list(broker.portfolio.positions) == ["ETHUSDT"]


def test_liquidation_closes_everything_and_turns_itself_off(engine):
    broker = opened(engine)
    broker._store.put("liquidate", True)
    (kind, _, fill), = broker.protect(*prices("100"))
    assert kind == "liquidacao" and fill and broker._store.get("liquidate") is False


def test_same_candle_cannot_be_bought_twice_even_with_another_id(engine):
    store = Store()
    broker = SimulatedBroker(engine, D("10000"), store=store)
    first = order(qty="1").model_copy(update={"dedupe_key": "BTCUSDT:1h:123:BUY"})
    assert broker.execute(first, quote(), NOW)[1]
    again = order(qty="1", now=later(400)).model_copy(update={"dedupe_key": "BTCUSDT:1h:123:BUY"})
    for candidate in (broker, SimulatedBroker(RiskEngine(engine.limits), D("10000"), store=store)):
        result, fill = candidate.execute(again, quote(at=later(400)), later(400))
        assert fill is None and result.reasons == ("ordem duplicada",)


def test_projected_exposure_includes_fees(engine):
    """10% exatos em valor passam de 10% do patrimônio depois das taxas."""
    broker = SimulatedBroker(engine, D("10000"))
    result, _ = broker.execute(order(qty="10"), quote(), NOW)
    assert "exposição por ativo" in result.reasons[0]
    assert broker.execute(order(qty="9.98"), quote(), NOW)[1]


class CorruptEngine(RiskEngine):
    """Motor defeituoso que aprova tudo."""
    forged = {}

    def check(self, decision, portfolio, quotes, now, cost_pct=D(0)):
        return RiskResult(**{"decision_id": decision.id, "approved": True, "checked_at": now,
                             "fingerprint": decision.fingerprint(), **self.forged})


@pytest.mark.parametrize("forged,decision,quotes,reason", [
    ({}, order(qty="50"), quote(), "por ativo acima"),
    ({}, order(symbol="XRPUSDT"), quote(symbol="XRPUSDT"), "não autorizado"),
    ({}, order(), quote(at=NOW - timedelta(seconds=90)), "desatualizada"),
    ({"decision_id": "outra"}, order(), quote(), "não pertence"),
    ({"fingerprint": "x"}, order(), quote(), "mudou depois"),
    ({"checked_at": NOW - timedelta(minutes=5)}, order(), quote(), "vencida"),
])
def test_independent_check_stops_a_bad_or_forged_approval(engine, forged, decision, quotes, reason):
    bad = CorruptEngine(engine.limits)
    bad.forged = forged
    broker = SimulatedBroker(bad, D("10000"))
    result, fill = broker.execute(decision, quotes, NOW)
    assert fill is None and not result.approved and reason in " ".join(result.reasons)
    assert broker.portfolio.cash == D("10000") and not broker.fills


def test_three_real_losses_block_new_buys(engine):
    broker = SimulatedBroker(engine, D("10000"))
    now = NOW
    for _ in range(3):
        assert broker.execute(order(qty="1", now=now), quote(at=now), now)[1]
        now += timedelta(seconds=400)
        assert broker.protect(quote("96", at=now), now)[0][0] == "stop_loss"
    result, _ = broker.execute(order(qty="1", now=now), quote(at=now), now)
    assert "perdas consecutivas" in " ".join(result.reasons)


def test_failure_while_saving_leaves_memory_and_database_unchanged(engine):
    store, broken = Store(), [False]

    def on_order(*args):
        if broken[0]:
            raise OSError("disco cheio")
    broker = opened(engine, store, on_order=on_order)
    before = broker.snapshot()
    broken[0] = True
    with pytest.raises(OSError):
        broker.protect(*prices("90"))
    assert broker.portfolio.positions == before.positions and len(store.fills()) == 1
    broken[0] = False
    assert broker.protect(*prices("90"))[0][2] and broker.reconcile() is None


def test_process_without_the_lease_cannot_write(engine):
    owner = [True]
    broker = opened(engine, guard=lambda: owner[0])
    owner[0] = False
    with pytest.raises(LeaseLost):
        broker.execute(order(Action.CLOSE, now=later(5)), quote(at=later(5)), later(5))
    assert len(broker.fills) == 1


def test_protection_survives_restart_and_tampering_halts(engine, tmp_path):
    store = Store(tmp_path / "p.db")
    levels = opened(engine, store).portfolio.protection
    again = SimulatedBroker(RiskEngine(engine.limits), D("10000"), store=store)
    assert again.portfolio.protection == levels and not store.get("halt", False)
    saved = store.get("broker")
    saved["portfolio"]["cash"] = "999999"
    store.put("broker", saved)
    tampered = SimulatedBroker(RiskEngine(engine.limits), D("10000"), store=store)
    assert store.get("halt") is True and store.events("reconciliation_failed")
    assert "sistema em HALT" in tampered.execute(order(now=later(400), qty="1", symbol="ETHUSDT"), {
        **quote(at=later(400)), **quote(symbol="ETHUSDT", at=later(400))}, later(400))[0].reasons


def test_wallet_from_version_03_is_imported(engine):
    store = Store()
    store.put("broker", {"executed": ["d1"], "portfolio": {
        "cash": "9499.2497", "positions": {"BTCUSDT": "5"}, "avg_cost": {"BTCUSDT": "100.15"}, "peak_equity": "10000",
        "day_start_equity": "10000", "day": "2026-01-15", "consecutive_losses": 0, "last_loss_at": None,
        "last_buy_at": {"BTCUSDT": NOW.isoformat()}},
        "fills": [{"decision_id": "d1", "symbol": "BTCUSDT", "side": "BUY", "quantity": "5", "price": "100.05",
                   "fee": "0.50030"}]})
    broker = SimulatedBroker(engine, D("10000"), store=store)
    assert not store.get("halt", False) and broker.portfolio.protection["BTCUSDT"]["stop"] < 100
    assert store.is_duplicate("d1", None) and broker.protect(*prices("90"))[0][2]
