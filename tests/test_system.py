from datetime import timedelta
from decimal import Decimal as D

import pytest

from conftest import NOW, ROOT
from palacio.agents.registry import load_agents
from palacio.orchestrator.cycle import Candle, run_cycle
from palacio.quant.indicators import atr, ema, rsi, sma
from palacio.store import Store


def test_24_agents_with_limited_permissions():
    agents = load_agents(ROOT / "config")
    assert sorted(a.number for a in agents.values()) == list(range(1, 25))
    assert [n for n, a in agents.items() if "simulated_broker" in a.tools] == ["EXECUTOR"]
    assert all("Regras universais" in a.system_prompt for a in agents.values())
    with pytest.raises(PermissionError):
        agents["ORACLE"].require("simulated_broker")


def test_indicators():
    assert sma([1, 2, 3, 4], 2) == 3.5
    assert ema([1, 2, 3], 2) == pytest.approx(2.5)
    assert rsi(list(range(20))) == 100
    assert rsi([5] * 20) == 50
    assert atr([11] * 20, [9] * 20, [10] * 20) == 2
    assert sma([1], 2) is None


def test_memory_is_isolated_and_audit_detects_tampering(tmp_path):
    store = Store(tmp_path / "p.db")
    store.remember("ATLAS", "a")
    assert store.recall("ORACLE") == []
    store.log("e", {"v": 1})
    store.log("e", {"v": 2})
    store.close()
    store = Store(tmp_path / "p.db")
    assert store.recall("ATLAS") == ["a"] and store.verify_audit()
    store.db.execute("UPDATE audit SET payload='{}' WHERE id=1")
    assert not store.verify_audit()


def test_cycle_waits_without_history_and_lists_only_real_participants(broker):
    candles = [Candle(high=101, low=99, close=100, volume=1)] * 5
    store = Store()
    meeting = run_cycle("BTCUSDT", candles, NOW, "teste", broker, store, NOW)
    assert meeting.decision.action == "WAIT" and not broker.fills
    assert [r.agent for r in meeting.reports] == ["ATLAS", "TREND", "CHALLENGER"]
    assert store.verify_audit()


def test_cycle_buys_on_uptrend_then_marks_equity_without_orders(broker):
    candles = [Candle(high=100 + i * .1 + 1, low=100 + i * .1 - 1, close=100 + i * .1, volume=10)
               for i in range(120)]
    store = Store()
    meeting = run_cycle("BTCUSDT", candles, NOW, "teste", broker, store, NOW)
    assert meeting.decision.action == "BUY" and meeting.filled
    tomorrow = NOW + timedelta(days=1)
    run_cycle("BTCUSDT", candles, tomorrow, "teste", broker, store, tomorrow)
    assert broker.portfolio.day == tomorrow.date()
    assert broker.portfolio.day_start_equity != D("10000")
