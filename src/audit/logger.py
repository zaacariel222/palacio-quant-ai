"""Registro de auditoria append-only (JSONL) de reuniões, decisões e ordens."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from core.schemas import MeetingRecord


class AuditLogger:
    def __init__(self, path: str | Path = "data/audit.jsonl") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.meetings: list[MeetingRecord] = []

    def record_meeting(self, meeting: MeetingRecord) -> None:
        self.meetings.append(meeting)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"kind": "meeting", "data": meeting.model_dump(mode="json")}, ensure_ascii=False) + "\n")

    def get_meeting(self, meeting_id: str) -> Optional[MeetingRecord]:
        for m in self.meetings:
            if m.meeting_id == meeting_id:
                return m
        return None

    def daily_summary(self) -> dict:
        decisions: dict[str, int] = {}
        errors = 0
        for m in self.meetings:
            if m.final_decision:
                decisions[m.final_decision.decision.value] = decisions.get(m.final_decision.decision.value, 0) + 1
        return {"meetings": len(self.meetings), "decisions": decisions, "agent_errors": errors}
