"""Hierarquia, memória coletiva e recuperação de falhas."""
from decimal import Decimal as D

from conftest import NOW
from palacio.orchestrator.pipeline import HIERARCHY
from palacio.store import SHARED_MEMORY, Store
from test_pipeline import ENV, answer, build, context
from test_service_api import fake, make


def test_council_only_receives_reports_from_its_chain(engine):
    seen = []
    def post(url, headers, body, timeout):
        seen.append(body["messages"][0]["content"])
        return answer("WAIT")
    store = Store()
    pipeline, broker, _ = build(engine, store, post, env=ENV)
    meeting = pipeline.run(context(broker))
    supervisor, _, _, magnus = seen
    assert '"agent": "ATLAS"' in supervisor and '"agent": "ATLAS"' not in magnus
    assert '"agent": "STRATEGIST"' in magnus
    assert {"from": "STRATEGIST", "to": "MAGNUS"} in meeting["messages"]
    assert not [m for m in meeting["messages"] if m["from"] == "MAGNUS" and m["to"] in HIERARCHY]
    assert "WAIT" in store.recall(SHARED_MEMORY)[0]


def test_unexpected_ai_exception_does_not_break_the_cycle(engine):
    def broken(*args):
        raise RuntimeError("conexão interrompida no meio da resposta")
    pipeline, broker, _ = build(engine, Store(), broken, env=ENV)
    meeting = pipeline.run(context(broker))
    assert meeting["decision"]["action"] == "WAIT" and len(meeting["reports"]) == 24


def test_crash_during_cycle_does_not_trade_the_same_candle_later(tmp_path):
    service = make(tmp_path)
    def crash(ctx):
        raise RuntimeError("queda")
    service._orchestrate = crash
    service.run_once()
    assert "BTCUSDT" in service.errors and service.store.events("cycle_error")
    restarted = make(tmp_path)
    assert restarted.run_once() == [] and not restarted.broker.fills


def test_service_recovers_after_outage_and_marks_between_candles(tmp_path):
    online = [False]
    price = ["100"]
    def flaky(url, timeout):
        if not online[0]:
            raise OSError("sem rede")
        if "ticker/price" in url:
            return 200, {}, f'{{"price": "{price[0]}"}}'.encode()
        return fake(url, timeout)
    service = make(tmp_path, flaky)
    assert service.run_once() == [] and service.errors
    online[0] = True
    assert len(service.run_once()) == 1 and not service.errors
    service.broker.portfolio.positions = {"BTCUSDT": D("1")}
    service.broker.portfolio.avg_cost = {"BTCUSDT": D("100")}
    price[0] = "20000"
    service.run_once()  # mesmo candle: não reanalisa, mas reavalia o patrimônio
    assert service.broker.portfolio.peak_equity > D("20000")
