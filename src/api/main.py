"""API FastAPI da PALÁCIO QUANT AI — ponte para o frontend (Lovable/React).

Endpoints:
  GET  /health
  GET  /agents                 (inclui tipo de inteligência e status de dados)
  POST /cycles/run             {symbol}
  GET  /meetings · GET /meetings/{id}
  GET  /wallet                 carteira virtual de 10.000 USDT
  GET  /evaluation/{window}    1h | 24h | 7d | 30d
  GET  /events                 histórico da central de eventos
  WS   /ws/events              eventos do escritório 3D em tempo real
  GET  /audit/summary
"""
from __future__ import annotations

import asyncio

from fastapi import FastAPI, HTTPException, WebSocket
from pydantic import BaseModel

from data.market_data import candles_to_frame
from evaluation.reports import WINDOWS, window_report
from orchestrator.cycle import Orchestrator


class CycleRequest(BaseModel):
    symbol: str = "BTCUSDT"


def create_app(orchestrator: Orchestrator | None = None) -> FastAPI:
    app = FastAPI(title="PALÁCIO QUANT AI", version="0.2.0")
    orch = orchestrator or Orchestrator(data_source="binance")
    app.state.orchestrator = orch

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok", "environment": "simulation", "agents": len(orch.agents),
            "data_source": orch.data_source, "integrity": orch.last_integrity,
        }

    @app.get("/agents")
    def agents() -> list[dict]:
        return [
            {"agent_id": a.config.agent_id, "name": a.config.name, "role": a.config.role,
             "department": a.config.department.value, "state": a.state.value,
             "intelligence_type": a.config.intelligence_type, "data_status": a.config.data_status,
             "model": a.config.model}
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

    @app.get("/wallet")
    def wallet() -> dict:
        prices = {}
        for symbol, tick in orch.store.latest_tick.items():
            if tick.get("bid") and tick.get("ask"):
                prices[symbol] = (tick["bid"] + tick["ask"]) / 2
        summary = orch.wallet.summary(prices)
        summary["by_asset"] = orch.wallet.performance_by("symbol")
        summary["by_strategy"] = orch.wallet.performance_by("strategy")
        return summary

    @app.get("/evaluation/{window}")
    def evaluation(window: str, symbol: str = "BTCUSDT") -> dict:
        if window not in WINDOWS:
            raise HTTPException(status_code=400, detail=f"Janela inválida; use {list(WINDOWS)}")
        snap = orch.store.load_snapshot(symbol, "1h")
        frame = candles_to_frame(snap) if snap else None
        return window_report(orch.wallet, window, frame=frame, meetings=orch.audit.meetings)

    @app.get("/events")
    def events(limit: int = 100) -> list[dict]:
        return [e.model_dump(mode="json") for e in orch.office.history[-limit:]]

    @app.get("/agents/scorecard")
    def scorecard() -> dict:
        return {
            "agents": orch.history.scorecard(),
            "correlations": orch.history.signal_correlations(),
            "ablation": orch.history.ablation_replay(),
            "suggestions": orch.history.suggestions(),
        }

    @app.get("/system/status")
    def system_status() -> dict:
        import json
        from pathlib import Path

        path = Path("data/service_status.json")
        status = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"running": False}
        status["wallet_reconciliation"] = orch.wallet.reconcile()
        status["emergency_stop"] = orch.emergency_stopped()
        return status

    @app.get("/audit/summary")
    def audit_summary() -> dict:
        return orch.audit.daily_summary()

    @app.websocket("/ws/events")
    async def ws_events(ws: WebSocket) -> None:
        await ws.accept()
        sent = 0
        try:
            while True:
                history = orch.office.history
                while sent < len(history):
                    await ws.send_json(history[sent].model_dump(mode="json"))
                    sent += 1
                await asyncio.sleep(0.5)
        except Exception:
            return

    return app


app = None


def get_app() -> FastAPI:
    global app
    if app is None:
        app = create_app()
    return app
