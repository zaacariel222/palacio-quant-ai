"""API FastAPI da PALÁCIO QUANT AI — ponte para o frontend (Lovable/React).

Endpoints:
  GET  /health
  GET  /agents
  POST /cycles/run        {symbol}
  GET  /meetings
  GET  /meetings/{id}
  GET  /portfolio
  GET  /audit/summary
  WS   /ws/events         eventos do barramento em tempo real
"""
from __future__ import annotations

import asyncio

from fastapi import FastAPI, HTTPException, WebSocket
from pydantic import BaseModel

from orchestrator.cycle import Orchestrator


class CycleRequest(BaseModel):
    symbol: str = "BTCUSDT"


def create_app(orchestrator: Orchestrator | None = None) -> FastAPI:
    app = FastAPI(title="PALÁCIO QUANT AI", version="0.1.0")
    orch = orchestrator or Orchestrator()
    app.state.orchestrator = orch

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "environment": "simulation", "agents": len(orch.agents)}

    @app.get("/agents")
    def agents() -> list[dict]:
        return [
            {"agent_id": a.config.agent_id, "name": a.config.name, "role": a.config.role,
             "department": a.config.department.value, "state": a.state.value}
            for a in orch.agents.values()
        ]

    @app.post("/cycles/run")
    def run_cycle(req: CycleRequest) -> dict:
        meeting = orch.run_cycle(req.symbol)
        return meeting.model_dump(mode="json")

    @app.get("/meetings")
    def meetings() -> list[dict]:
        return [
            {"meeting_id": m.meeting_id, "cycle_id": m.cycle_id, "topic": m.topic,
             "started_at": m.started_at.isoformat(),
             "decision": m.final_decision.decision.value if m.final_decision else None}
            for m in orch.audit.meetings
        ]

    @app.get("/meetings/{meeting_id}")
    def meeting(meeting_id: str) -> dict:
        found = orch.audit.get_meeting(meeting_id)
        if not found:
            raise HTTPException(status_code=404, detail="Reunião não encontrada")
        return found.model_dump(mode="json")

    @app.get("/portfolio")
    def portfolio() -> dict:
        return orch.exchange.snapshot().model_dump(mode="json")

    @app.get("/audit/summary")
    def audit_summary() -> dict:
        return orch.audit.daily_summary()

    @app.websocket("/ws/events")
    async def ws_events(ws: WebSocket) -> None:
        await ws.accept()
        sent = 0
        try:
            while True:
                history = orch.events.history
                while sent < len(history):
                    await ws.send_json(history[sent])
                    sent += 1
                await asyncio.sleep(0.5)
        except Exception:
            return

    return app


app = None  # criado sob demanda por uvicorn via factory


def get_app() -> FastAPI:
    global app
    if app is None:
        app = create_app()
    return app
