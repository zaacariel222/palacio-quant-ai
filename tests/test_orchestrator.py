from agents.registry import build_agents, load_agent_configs
from core.memory import InMemoryStore
from audit.logger import AuditLogger
from data.market_store import MarketStore
from orchestrator.cycle import Orchestrator
from simulation.wallet import VirtualWallet


def make_orch(tmp_path, **kwargs):
    return Orchestrator(
        memory=InMemoryStore(),
        audit=AuditLogger(tmp_path / "audit.jsonl"),
        data_source="simulated",
        wallet=VirtualWallet(tmp_path / "wallet.db"),
        market_store=MarketStore(tmp_path / "market.db"),
        **kwargs,
    )


def test_24_agents_configured():
    configs = load_agent_configs()
    assert len(configs) == 24
    ids = {c.agent_id for c in configs}
    assert "22_magnus" in ids and "15_guardian" in ids


def test_agents_have_intelligence_classification():
    configs = load_agent_configs()
    for c in configs:
        assert c.intelligence_type in ("mathematical", "statistical", "llm_interpretation")
        assert c.data_status in ("real", "simulated_pending_integration")


def test_agents_build():
    agents = build_agents(memory=InMemoryStore())
    assert len(agents) == 24


def test_full_cycle_produces_meeting(tmp_path):
    orch = make_orch(tmp_path)
    meeting = orch.run_cycle("BTCUSDT")
    assert meeting.final_decision is not None
    assert meeting.risk_validation is not None
    assert len(meeting.participants) == 24
    assert len(meeting.conclusions) == 24
    assert meeting.duration_seconds is not None
    if meeting.final_decision.decision.value in ("BUY", "SELL", "CLOSE"):
        assert meeting.risk_validation.approved


def test_cycle_emits_office_events(tmp_path):
    orch = make_orch(tmp_path)
    orch.run_cycle("BTCUSDT")
    types = [e.type.value for e in orch.office.history]
    assert "meeting_started" in types
    assert "meeting_completed" in types
    assert "decision_created" in types
    assert types.count("agent_completed") >= 20
    for e in orch.office.history:
        assert e.event_id and e.environment == "simulation"


def test_integrity_gate_blocks_orders(tmp_path):
    orch = make_orch(tmp_path)
    orch.data_source = "binance"  # sem cliente real: integridade deve falhar
    orch.rest = None
    meeting = orch.run_cycle("BTCUSDT")
    assert meeting.final_decision.decision.value == "WAIT"
    assert orch.wallet.summary()["trades"] == 0
    assert any(e.type.value == "system_halted" for e in orch.office.history)
