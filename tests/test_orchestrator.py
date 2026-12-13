from agents.registry import build_agents, load_agent_configs
from core.memory import InMemoryStore
from audit.logger import AuditLogger
from orchestrator.cycle import Orchestrator


def test_24_agents_configured():
    configs = load_agent_configs()
    assert len(configs) == 24
    ids = {c.agent_id for c in configs}
    assert "22_magnus" in ids and "15_guardian" in ids


def test_agents_build():
    agents = build_agents(memory=InMemoryStore())
    assert len(agents) == 24


def test_full_cycle_produces_meeting(tmp_path):
    orch = Orchestrator(memory=InMemoryStore(), audit=AuditLogger(tmp_path / "audit.jsonl"))
    meeting = orch.run_cycle("BTCUSDT")
    assert meeting.final_decision is not None
    assert meeting.risk_validation is not None
    assert len(meeting.participants) == 24
    assert len(meeting.conclusions) == 24
    assert meeting.duration_seconds is not None
    # Decisão executável só existe com risco aprovado.
    if meeting.final_decision.decision.value in ("BUY", "SELL", "CLOSE"):
        assert meeting.risk_validation.approved
