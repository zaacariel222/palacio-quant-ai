"""Executa um ciclo completo de simulação e imprime o resumo da reunião."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from orchestrator.cycle import Orchestrator


def main() -> None:
    symbol = sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT"
    orch = Orchestrator()
    meeting = orch.run_cycle(symbol)
    summary = {
        "meeting_id": meeting.meeting_id,
        "topic": meeting.topic,
        "duration_seconds": meeting.duration_seconds,
        "participants": len(meeting.participants),
        "decision": meeting.final_decision.decision.value if meeting.final_decision else None,
        "rationale": meeting.final_decision.rationale if meeting.final_decision else None,
        "risk_approved": meeting.risk_validation.approved if meeting.risk_validation else None,
        "divergences": meeting.divergences,
        "conclusions": meeting.conclusions,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
