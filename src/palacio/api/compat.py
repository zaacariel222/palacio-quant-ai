"""Formatos da API v0.1.0 (implementação do Muse), mantidos para frontends já construídos sobre ela."""
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from palacio.service import Service

DEPARTMENTS = {
    "mercado": "01_inteligencia_de_mercado", "tecnica": "02_analise_tecnica",
    "quant": "03_inteligencia_quantitativa", "risco": "04_protecao_patrimonial",
    "executivo": "05_conselho_executivo", "execucao": "06_execucao_e_auditoria",
}


class CycleRequest(BaseModel):
    symbol: str = "BTCUSDT"


def meeting_view(m: dict) -> dict:
    reports = m["reports"]
    return {
        "meeting_id": m["id"], "cycle_id": m["id"], "topic": f"Ciclo de análise de {m['symbol']}",
        "participants": [r["agent"] for r in reports], "started_at": m["at"],
        "data_reviewed": [f"candles {m['interval']} de {m['symbol']} ({m['source']})"],
        "conclusions": [r["summary"] for r in reports],
        "divergences": [o for r in reports for o in r["objections"]],
        "evidences": [e for r in reports for e in r["evidence"]][:20],
        "final_decision": {**m["decision"], "decision_id": m["decision"]["id"],
                           "decision": m["decision"]["action"]},
        "risk_validation": None if m["risk_approved"] is None else {
            "approved": m["risk_approved"], "reasons": m["risk_reasons"]},
        "compute_cost_usd": m["ai_cost_usd"],
    }


def add_compat_routes(app, svc: Service, reader, owner, valid, token: str) -> None:
    router = APIRouter(dependencies=[Depends(reader)], tags=["compatibilidade v0.1"])

    def find(meeting_id):
        for m in svc.store.events("meeting"):
            if m["id"] == meeting_id:
                return meeting_view(m)
        raise HTTPException(404, "Reunião não encontrada")

    @router.get("/agents")
    def agents():
        return [{"agent_id": f"{a.number:02d}_{a.codename.lower()}", "name": a.codename,
                 "role": a.role, "department": DEPARTMENTS[a.department], "state": "IDLE"}
                for a in sorted(svc.agents.values(), key=lambda a: a.number)]

    @router.get("/meetings")
    def meetings():
        return [{"meeting_id": m["id"], "cycle_id": m["id"],
                 "topic": f"Ciclo de análise de {m['symbol']}", "started_at": m["at"],
                 "decision": m["decision"]["action"]}
                for m in reversed(svc.store.events("meeting", 200))]

    @router.get("/meetings/{meeting_id}")
    def meeting(meeting_id: str):
        return find(meeting_id)

    @router.get("/portfolio")
    def portfolio():
        p, marks = svc.portfolio(), svc.store.get("marks", {})
        positions = [{"symbol": s, "quantity": float(q), "entry_price": float(p["avg_cost"][s]),
                      "current_price": float(marks.get(s, p["avg_cost"][s]))}
                     for s, q in p["positions"].items()]
        equity = float(p["cash"]) + sum(x["quantity"] * x["current_price"] for x in positions)
        start = float(p["day_start_equity"])
        return {"cash": float(p["cash"]), "positions": positions, "equity_peak": float(p["peak_equity"]),
                "daily_pnl": equity - start if start else 0.0, "last_trade_at": p["last_buy_at"]}

    @router.get("/audit/summary")
    def summary():
        decisions: dict[str, int] = {}
        found = svc.store.events("meeting")
        for m in found:
            action = m["decision"]["action"]
            decisions[action] = decisions.get(action, 0) + 1
        return {"meetings": len(found), "decisions": decisions,
                "agent_errors": len(svc.store.events("agent_error"))}

    # Exige token: dispara análise (e, com IA conectada, gasto).
    @router.post("/cycles/run", dependencies=[Depends(owner)])
    def run_cycle(request: CycleRequest):
        if request.symbol not in svc.symbols:
            raise HTTPException(404, "símbolo não configurado em PALACIO_SYMBOLS")
        svc.run_once()
        for m in svc.store.events("meeting", 50):
            if m["symbol"] == request.symbol:
                return meeting_view(m)
        raise HTTPException(503, svc.errors.get(request.symbol, "nenhuma reunião disponível"))

    app.include_router(router)

    @app.websocket("/ws/events")
    async def events(socket: WebSocket):
        import asyncio
        await socket.accept()
        try:
            if token and not valid(await asyncio.wait_for(socket.receive_text(), 10)):
                await socket.close(code=1008)
                return
            sent = {m["id"] for m in svc.store.events("meeting", 20)[1:]}
            while True:
                for m in reversed(svc.store.events("meeting", 20)):
                    if m["id"] in sent:
                        continue
                    sent.add(m["id"])
                    for r in m["reports"]:
                        await socket.send_json({"type": "agent.report", "at": m["at"], "payload": {
                            "agent": r["agent"], "cycle": m["id"], "status": r["status"]}})
                    await socket.send_json({"type": "cycle.finished", "at": m["at"], "payload": {
                        "cycle": m["id"], "decision": m["decision"]["action"]}})
                await asyncio.sleep(1)
        except (WebSocketDisconnect, asyncio.TimeoutError, RuntimeError):
            return
