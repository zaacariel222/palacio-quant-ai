"""Persistência, escritor único, eventos do escritório 3D, fluxo em tempo real e fontes públicas."""
import asyncio
import json
import threading
import time

import pytest

from conftest import ROOT, quote
from palacio.data.intelligence import Intelligence, SourceError, classify, parse_rss
from palacio.data.stream import MarketStream, parse_message
from palacio.events import EventType, OfficeEvent, RedisBus
from palacio.schemas import utcnow
from palacio.service import Service
from palacio.store import Store
from test_service_api import env_for, fake, make
from palacio.data.binance import BinanceClient


def test_store_round_trip(target):
    store = Store(target)
    store.remember("ATLAS", "a")
    store.log("e", {"v": "ção"})
    store.log("e", {"v": 2})
    store.put("k", {"x": 1})
    store.put("k", {"x": 2})
    store.add_message("u", "MAGNUS", "user", "oi", "usuario")
    store.close()
    store = Store(target)
    assert store.recall("ATLAS") == ["a"] and store.recall("ORACLE") == []
    assert store.events("e") == [{"v": 2}, {"v": "ção"}] and store.events("e", 1) == [{"v": 2}]
    assert store.get("k") == {"x": 2} and store.verify_audit()
    assert store.conversation("u", "MAGNUS")[0]["content"] == "oi" and store.conversation("outro", "MAGNUS") == []
    store.db.execute("UPDATE audit SET payload='{}' WHERE id=1")
    assert not store.verify_audit()


def test_transaction_rolls_back_everything(target):
    store = Store(target)
    with pytest.raises(RuntimeError):
        with store.db.transaction():
            store.put("a", 1)
            store.log("x", {})
            raise RuntimeError
    assert store.get("a") is None and store.events("x") == []


def test_parallel_writers_keep_the_audit_chain(target):
    stores = [Store(target), Store(target)]
    threads = [threading.Thread(target=lambda s=s: [s.log("p", {"i": i}) for i in range(15)]) for s in stores]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(stores[0].events("p")) == 30 and stores[0].verify_audit()


def test_only_one_service_operates_the_wallet(tmp_path, target):
    first, second = make(tmp_path, url=target), make(tmp_path, url=target)
    with first.writer() as mine:
        assert mine and second.run_once() == []
        with second.writer() as other:
            assert not other
        assert len(first.run_once()) == 1
    with second.writer() as mine:          # liberada: o segundo assume com o estado atual
        assert mine and second.run_once() == []


def test_lease_expires_when_the_owner_dies(tmp_path, target):
    first, second = make(tmp_path, url=target), make(tmp_path, url=target)
    assert first.lease.acquire()[0] and not second.lease.acquire()[0]
    first.store.db.execute("UPDATE leases SET expires_at=?", (time.time() - 1,))
    assert second.lease.acquire() == (True, True) and not first.lease.held()


def test_cycle_emits_the_contract_events_live(tmp_path, target):
    service = make(tmp_path, url=target)
    service.run_once()
    events = service.store.office_events()
    types = [e["type"] for e in events]
    assert types[0] == "meeting_started" and types[-1] == "meeting_completed"
    assert {"market_updated", "agent_started", "agent_analyzing", "agent_completed", "decision_created",
            "portfolio_updated"} <= set(types)
    finished = {e["agent_name"] for e in events if e["type"] in ("agent_completed", "agent_error")}
    assert len(finished) == 24 and len({e["cycle_id"] for e in events}) == 1
    assert [e["seq"] for e in events] == sorted({e["seq"] for e in events})
    for e in events:
        OfficeEvent.model_validate({k: v for k, v in e.items() if k != "seq"})
        assert e["environment"] == "simulation"
    # quem não tem IA não finge trabalhar
    magnus = [e for e in events if e["agent_name"] == "MAGNUS" and e["type"].startswith("agent_")]
    assert [e["type"] for e in magnus] == ["agent_completed"] and magnus[0]["status"] == "blocked"
    agents = service.office.snapshot()
    assert len(agents) == 24 and {a["department"] for a in agents} and not any(a["in_meeting"] for a in agents)
    atlas, boss = agents[0], agents[21]
    assert atlas["status"] == "idle" and atlas["last_analysis"] and atlas["report"] and atlas["model"] is None
    assert boss["status"] == "disconnected" and boss["uses_ai"] and not boss["ai_connected"]


def test_crash_in_the_middle_frees_the_agents(tmp_path):
    service = make(tmp_path)
    service.office.agent_started("ATLAS", "c1", "analisando", "test")
    assert service.office.snapshot()[0]["in_meeting"]
    restarted = make(tmp_path)
    with restarted.writer():
        atlas = restarted.office.snapshot()[0]
    assert atlas["status"] == "error" and not atlas["in_meeting"]
    assert restarted.store.office_events()[-1]["status"] == "error"


def test_stop_loss_between_cycles_emits_risk_and_order_events(tmp_path):
    price = ["100"]

    def transport(url, timeout):
        return (200, {}, f'{{"price": "{price[0]}"}}'.encode()) if "ticker/price" in url else fake(url, timeout)
    service = make(tmp_path, transport)
    from conftest import order
    now = utcnow()
    assert service.broker.execute(order(now=now), quote(at=now), now)[1]
    price[0] = "90"
    assert service.protect()[0][0] == "stop_loss"
    types = [e["type"] for e in service.store.office_events()]
    assert types == ["risk_approved", "simulation_order_created", "risk_approved", "simulation_order_closed",
                     "portfolio_updated"]
    wallet = service.wallet()
    assert wallet["realized_pnl"] < 0 and wallet["trades"] == 2 and not wallet["open_positions"]
    assert wallet["equity"] == pytest.approx(10000 + wallet["realized_pnl"])


def test_protection_reports_when_there_is_no_price(tmp_path):
    down = [False]

    def transport(url, timeout):
        if down[0]:
            raise OSError("sem rede")
        return fake(url, timeout)
    service = make(tmp_path, transport)
    from conftest import order
    now = utcnow()
    service.broker.execute(order(now=now), quote(at=now), now)
    down[0] = True
    assert service.protect() == [] and service.protect() == []
    halted = [e for e in service.store.office_events() if e["type"] == "system_halted"]
    assert len(halted) == 1 and service.broker.portfolio.positions


def test_wrong_local_clock_stops_quotes(tmp_path):
    service = make(tmp_path)
    service.clock_skew = 30.0
    assert service.run_once() == [] and "relógio" in service.errors["BTCUSDT"]


def test_emergency_stop_with_liquidation(tmp_path):
    service = make(tmp_path)
    from conftest import order
    now = utcnow()
    service.broker.execute(order(now=now), quote(at=now), now)
    service.emergency_stop("teste", liquidate=True)
    assert service.protect()[0][0] == "liquidacao" and service.portfolio()["halted"]
    assert "system_halted" in [e["type"] for e in service.store.office_events()]


def test_worker_loop_beats_and_releases_the_wallet(tmp_path):
    service = make(tmp_path)
    thread = threading.Thread(target=service.run_forever)
    thread.start()
    end = time.time() + 20
    while time.time() < end and not {"worker", "monitor"} <= set(service.store.services()):
        time.sleep(0.1)
    other = make(tmp_path)
    assert other.run_once() == []
    other.request_cycle(timeout=15)       # pedido atendido pelo trabalhador
    assert other.store.get("cycle_request") is None
    service.stop()
    thread.join(timeout=25)
    assert not thread.is_alive() and other.lease.acquire()[0]
    assert other.services()["worker"]["status"] == "ok"


# ---- catálogo e tempo real ----
def test_catalogue_has_exactly_the_14_events():
    assert sorted(EventType) == sorted("""agent_started agent_analyzing agent_completed agent_error meeting_started
        meeting_completed decision_created risk_approved risk_rejected simulation_order_created
        simulation_order_closed portfolio_updated market_updated system_halted""".split())


def test_published_contract_is_up_to_date():
    from palacio.contracts import build
    published = json.loads((ROOT / "docs/contracts/office.schema.json").read_text("utf-8"))
    assert published == build(), "rode: python -m palacio.contracts"


def ticker(price="100", at=None, symbol="BTCUSDT"):
    return json.dumps({"data": {"e": "24hrMiniTicker", "E": at or int(time.time() * 1000), "s": symbol, "c": price}})


def test_stream_messages():
    assert parse_message(ticker())["price"] == "100"
    for bad in ("x", "[]", ticker("NaN"), ticker("-1"), '{"data":{"e":"outro"}}', '{"data":null}'):
        assert parse_message(bad) is None
    closed = []
    stream = MarketStream(["BTCUSDT"], "1h", closed.append)
    kline = lambda x: json.dumps({"data": {"e": "kline", "s": "BTCUSDT", "k": {"i": "1h", "x": x, "t": 1}}})
    stream.handle(kline(False))
    stream.handle(kline(True))
    assert closed == ["BTCUSDT"]


def test_stream_reconnects_and_ignores_old_prices():
    class Socket:
        def __init__(self, messages): self.messages = messages
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def __aiter__(self):
            for m in self.messages:
                yield m
    seen = []

    def connect(url):
        seen.append(url)
        if len(seen) == 1:
            raise OSError("recusada")
        return Socket([ticker("101"), ticker("5", at=1, symbol="ETHUSDT")])

    async def sleep(delay):
        if len(seen) == 2:
            assert not stream.connected            # encerramento limpo também conta como queda
            stream.stop()
    stream = MarketStream(["BTCUSDT"], "1h", lambda s: None, connect=connect, sleep=sleep)
    asyncio.run(stream.run())
    assert stream.reconnects == 2
    assert stream.tick("BTCUSDT") is None          # desconectado: preço não serve
    stream.connected = True
    assert stream.tick("BTCUSDT")[0] == "101" and stream.tick("ETHUSDT") is None


# ---- fontes públicas ----
RSS = b"""<rss><channel><item><title>Fed holds rates</title><link>https://x.com/a</link>
<pubDate>%s</pubDate></item><item><title>sem data</title><link>https://x.com/b</link></item></channel></rss>"""


def test_news_is_parsed_dated_and_dtd_refused():
    from email.utils import format_datetime
    body = RSS % format_datetime(utcnow()).encode()
    assert [i["category"] for i in parse_rss(body, "x")] == ["macro"]
    with pytest.raises(SourceError):
        parse_rss(b'<!DOCTYPE a [<!ENTITY b "c">]>' + body, "x")
    assert classify("A second method") == "geral"          # "sec" e "eth" dentro de palavras não contam


def test_sources_fail_without_inventing_and_are_not_hammered():
    calls = []

    def down(url):
        calls.append(url)
        raise OSError("fora")
    source = Intelligence(down)
    assert source.news() == [] and source.social() == [] and source.macro() is None and source.onchain() is None
    count = len(calls)
    source.news(), source.macro()
    assert len(calls) == count and source.errors


def test_agents_use_public_sources_without_ai(tmp_path):
    from email.utils import format_datetime

    def get(url):
        if "fng" in url:
            return json.dumps({"data": [{"value": "20", "value_classification": "Extreme Fear",
                                         "timestamp": str(int(time.time()))}]}).encode()
        if "blockchain" in url:
            return b'{"n_tx": 5, "total_btc_sent": 100000000, "hash_rate": 1}'
        if "coindesk" in url:
            return RSS % format_datetime(utcnow()).encode()
        raise OSError("fora")
    service = Service(env_for(tmp_path), BinanceClient(fake, sleep=lambda s: None), Intelligence(get))
    reports = {r["agent"]: r for r in service.run_once()[0]["reports"]}
    assert reports["ORACLE"]["mode"] == reports["PULSE"]["mode"] == "regras"
    assert reports["LEVIATHAN"]["status"] == "ok" and reports["MACRO"]["status"] == "sem_dados"
    origins = {e["agent_name"]: e["data_origin"] for e in service.store.office_events() if e["type"] == "agent_completed"}
    assert origins["ORACLE"] == "public_source" and origins["GUARDIAN"] == "internal"


def test_redis_wakes_another_process(redis_url):
    sender, receiver = RedisBus(redis_url), RedisBus(redis_url)
    receiver.start()
    end = time.time() + 10
    while time.time() < end and not receiver.version:
        sender.notify(1)
        time.sleep(0.1)
    assert receiver.version and receiver.ping()
    receiver.stop()


def test_dead_redis_never_breaks_the_system(tmp_path):
    pytest.importorskip("redis")
    service = Service({**env_for(tmp_path), "REDIS_URL": "redis://127.0.0.1:1/0"},
                      BinanceClient(fake, sleep=lambda s: None))
    assert len(service.run_once()) == 1 and service.store.office_events()
    assert service.services()["redis"]["status"] == "error" and service.health()["status"] == "degraded"
