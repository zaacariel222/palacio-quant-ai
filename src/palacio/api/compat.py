"""Rotas sem prefixo, nos formatos da API do Muse (v0.1 e Fase 02), usadas pelo frontend do Lovable."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from palacio.evaluation import WINDOWS, window_report
from palacio.service import Service

# estado do contrato atual -> estado do enum original do Muse
STATES = {"idle": "IDLE", "working": "ANALYZING", "error": "ERROR", "no_data": "WAITING", "disconnected": "OFFLINE"}


class CycleRequest(BaseModel):
    symbol: str = "BTCUSDT"


def meeting_view(m: dict) -> dict:
    reports = m["reports"]
    return {
        "meeting_id": m["id"], "cycle_id": m.get("cycle_id", m["id"]), "topic": f"Ciclo de análise de {m['symbol']}",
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


def add_compat_routes(app, svc: Service, reader, operator, carteira=lambda: None) -> None:
    router = APIRouter(dependencies=[Depends(reader)], tags=["compatibilidade Muse/Lovable"])

    @router.get("/agents")
    def agents():
        return [{"agent_id": s["agent_id"], "name": s["name"], "role": s["role"], "department": s["department"],
                 "state": STATES[s["status"]], "intelligence_type": s["intelligence_type"],
                 "data_status": "pending_integration" if s["status"] in ("no_data", "disconnected") else "real",
                 "model": s["model"]} for s in svc.office.snapshot()]

    @router.get("/meetings")
    def meetings():
        return [{"meeting_id": m["id"], "cycle_id": m.get("cycle_id", m["id"]),
                 "topic": f"Ciclo de análise de {m['symbol']}", "started_at": m["at"],
                 "decision": m["decision"]["action"]}
                for m in reversed(svc.store.events("meeting", 200))]

    @router.get("/meetings/{meeting_id}")
    def meeting(meeting_id: str):
        for m in svc.store.events("meeting"):
            if meeting_id in (m["id"], m.get("cycle_id")):
                return meeting_view(m)
        raise HTTPException(404, "Reunião não encontrada")

    @router.get("/portfolio")
    def portfolio(c=Depends(carteira)):
        w, p = svc.wallet(c), svc.portfolio(c)
        return {"cash": w["cash"], "equity_peak": float(p["peak_equity"]), "daily_pnl": w["daily_pnl"],
                "last_trade_at": p["last_buy_at"],
                "positions": [{k: x[k] for k in ("symbol", "quantity", "entry_price", "current_price")}
                              for x in w["open_positions"]]}

    @router.get("/wallet")
    def wallet(c=Depends(carteira)):
        return svc.wallet(c)

    @router.get("/evaluation/{window}")
    def evaluation(window: str):
        if window not in WINDOWS:
            raise HTTPException(404, f"janela inválida; use {', '.join(WINDOWS)}")
        return window_report(svc.store, svc.cache, window, svc.symbols, svc.interval)

    @router.get("/events")
    def events(limit: int = Query(100, ge=1, le=1000)):
        return svc.store.recent_office_events(limit)

    @router.get("/audit/summary")
    def summary():
        decisions: dict[str, int] = {}
        found = svc.store.events("meeting")
        for m in found:
            action = m["decision"]["action"]
            decisions[action] = decisions.get(action, 0) + 1
        return {"meetings": len(found), "decisions": decisions,
                "agent_errors": len(svc.store.events("agent_error"))}

    # Dispara análise (e, com IA conectada e autorizada, gasto).
    @router.post("/cycles/run", dependencies=[Depends(operator)])
    def run_cycle(request: CycleRequest):
        if request.symbol not in svc.symbols:
            raise HTTPException(404, "símbolo não configurado em PALACIO_SYMBOLS")
        svc.request_cycle()
        for m in svc.store.events("meeting", 50):
            if m["symbol"] == request.symbol:
                return meeting_view(m)
        raise HTTPException(503, svc.store.get("worker_errors", {}).get(request.symbol, "nenhuma reunião disponível"))

    app.include_router(router)
