"""API para o frontend (Lovable). OpenAPI em /docs. Nenhum endpoint opera dinheiro real."""
import asyncio
import hmac
import os
import threading
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from palacio.api.compat import add_compat_routes
from palacio.data.binance import INTERVAL_MS, SYMBOLS
from palacio.quant.indicators import atr, ema, rsi, sma
from palacio.research import GRIDS, evaluate
from palacio.service import Service
from palacio.store import SHARED_MEMORY


class BacktestRequest(BaseModel):
    symbol: str = "BTCUSDT"
    interval: str = "1h"
    strategy: str = "sma_cross"


def create_app(service: Service | None = None, token: str | None = None,
               start_worker: bool | None = None) -> FastAPI:
    svc = service or Service()
    token = os.environ.get("PALACIO_API_TOKEN", "") if token is None else token
    if start_worker is None:
        start_worker = os.environ.get("PALACIO_WORKER", "1") == "1"

    @asynccontextmanager
    async def lifespan(app):
        if start_worker:
            threading.Thread(target=svc.run_forever, daemon=True).start()
        yield
        svc.stop()

    app = FastAPI(title="PALÁCIO QUANT AI", version="0.3.0", lifespan=lifespan,
                  description="Somente simulação. Nenhuma ordem real é enviada.")
    origins = [o for o in os.environ.get("PALACIO_CORS_ORIGINS", "").split(",") if o]
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"],
                       allow_headers=["authorization", "content-type"])

    def valid(value: str) -> bool:
        return hmac.compare_digest(value.encode(), token.encode())

    def reader(authorization: str = Header("")):
        if token and not valid(authorization.removeprefix("Bearer ")):
            raise HTTPException(401, "token inválido")

    def owner(authorization: str = Header("")):
        if not token:
            raise HTTPException(503, "defina PALACIO_API_TOKEN para habilitar comandos")
        reader(authorization)

    api = APIRouter(prefix="/api", dependencies=[Depends(reader)])

    def meetings_list(limit):
        return svc.store.events("meeting", limit)

    def agent_view(a, last):
        report = last.get(a.codename, {})
        uses_ai = a.codename in ("ORACLE", "PULSE", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")
        return {"number": a.number, "codename": a.codename, "department": a.department,
                "role": a.role, "tools": sorted(a.tools), "uses_ai": uses_ai,
                "ai_connected": uses_ai and svc.gateway.connected(a.codename),
                "last_status": report.get("status"), "last_mode": report.get("mode"),
                "last_summary": report.get("summary")}

    def last_reports():
        found = meetings_list(1)
        return {r["agent"]: r for r in found[0]["reports"]} if found else {}

    def known(symbol, interval):
        if symbol not in SYMBOLS or interval not in INTERVAL_MS:
            raise HTTPException(404, "símbolo ou intervalo não suportado")

    @app.get("/health")
    def health():
        state = svc.health(verify=False)
        return {k: state[k] for k in ("status", "mode", "real_money")}

    @api.get("/system/health")
    def system_health():
        return svc.health()

    @api.get("/agents")
    def agents():
        last = last_reports()
        return [agent_view(a, last) for a in sorted(svc.agents.values(), key=lambda a: a.number)]

    @api.get("/agents/{codename}")
    def agent(codename: str):
        found = svc.agents.get(codename.upper())
        if not found:
            raise HTTPException(404, "agente não encontrado")
        return agent_view(found, last_reports())

    @api.get("/portfolio")
    def portfolio():
        return svc.portfolio()

    @api.get("/market/{symbol}")
    def market(symbol: str, interval: str = "1h", limit: int = Query(200, ge=1, le=1000)):
        known(symbol, interval)
        return {"symbol": symbol, "interval": interval,
                "candles": [c.model_dump() for c in svc.cache.load(symbol, interval, limit)]}

    @api.get("/indicators/{symbol}")
    def indicators(symbol: str, interval: str = "1h"):
        known(symbol, interval)
        candles = svc.cache.load(symbol, interval, 500)
        closes = [c.close for c in candles]
        return {"symbol": symbol, "interval": interval,
                "as_of_open_time": candles[-1].open_time if candles else None,
                "sma20": sma(closes, 20), "sma50": sma(closes, 50), "ema20": ema(closes, 20),
                "rsi14": rsi(closes), "atr14": atr([c.high for c in candles],
                                                   [c.low for c in candles], closes)}

    @api.get("/history")
    def history():
        return [f.model_dump(mode="json") for f in svc.broker.fills]

    @api.get("/decisions")
    def decisions(limit: int = Query(50, ge=1, le=500)):
        return [{**m["decision"], "risk_approved": m["risk_approved"],
                 "risk_reasons": m["risk_reasons"]} for m in meetings_list(limit)]

    @api.get("/meetings")
    def meetings(limit: int = Query(20, ge=1, le=200)):
        return meetings_list(limit)

    @api.get("/strategies")
    def strategies():
        return [{"name": name, "parameter_grid": grid} for name, grid in GRIDS.items()]

    @api.post("/simulations/backtest")
    def backtest(request: BacktestRequest):
        known(request.symbol, request.interval)
        candles = svc.cache.load(request.symbol, request.interval, 10_000)
        try:
            result = evaluate(candles, request.interval, request.strategy)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        svc.store.log("simulation", {"symbol": request.symbol, **result})
        return result

    @api.get("/simulations")
    def simulations(limit: int = Query(20, ge=1, le=100)):
        return svc.store.events("simulation", limit)

    @api.get("/performance")
    def performance(limit: int = Query(500, ge=1, le=5000)):
        return list(reversed(svc.store.events("equity", limit)))

    @api.get("/risk")
    def risk():
        return {"limits": svc.limits.model_dump(mode="json"),
                "halted": svc.store.get("halt", False)}

    @api.post("/risk/emergency-stop", dependencies=[Depends(owner)])
    def emergency_stop():
        """Bloqueia novas compras. A retomada só é possível pela CLI no servidor."""
        svc.emergency_stop()
        return {"halted": True}

    @api.get("/audit")
    def audit(event: str = "meeting", limit: int = Query(50, ge=1, le=500)):
        return {"chain_ok": svc.store.verify_audit(), "events": svc.store.events(event, limit)}

    @api.get("/memory/{agent}")
    def memory(agent: str, limit: int = Query(20, ge=1, le=200)):
        name = SHARED_MEMORY if agent.lower() == "coletiva" else agent.upper()
        if name != SHARED_MEMORY and name not in svc.agents:
            raise HTTPException(404, "agente não encontrado")
        return {"agent": agent, "entries": svc.store.recall(name, limit)}

    @api.get("/costs")
    def costs():
        return {**svc.gateway.usage(), "limits": svc.gateway.limits}

    app.include_router(api)
    add_compat_routes(app, svc, reader, owner, valid, token)

    @app.websocket("/ws")
    async def live(socket: WebSocket):
        await socket.accept()
        try:
            if token:  # token vai na primeira mensagem, nunca na URL
                first = await asyncio.wait_for(socket.receive_text(), 10)
                if not valid(first):
                    await socket.close(code=1008)
                    return
            sent = {m["id"] for m in meetings_list(20)[1:]}  # ao conectar, envia só a última
            while True:
                new = [m for m in reversed(meetings_list(20)) if m["id"] not in sent]
                if new:
                    for m in new:
                        sent.add(m["id"])
                        await socket.send_json({"type": "meeting", "data": m})
                else:
                    await socket.send_json({"type": "heartbeat", "data": svc.health(verify=False)["status"]})
                await asyncio.sleep(5)
        except (WebSocketDisconnect, asyncio.TimeoutError, RuntimeError):
            return

    return app
