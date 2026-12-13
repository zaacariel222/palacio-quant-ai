"""WebSockets do escritório 3D e das reuniões.

Primeira mensagem do cliente: o token (texto puro) ou {"token": "...", "after": <seq>}. O token nunca
vai na URL, onde ficaria em logs. Com `after`, a conexão continua de onde parou, sem perder eventos.
"""
import asyncio
import json
import time

from fastapi import WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool

from palacio.auth import AuthError
from palacio.schemas import utcnow

HEARTBEAT = 15.0
RECHECK = 30.0
MAX_REPLAY = 1000


def add_live_routes(app, svc, auth, origins: list[str]) -> None:
    async def enter(socket: WebSocket):
        """Aceita e autentica. Devolve (token, after) ou None se já encerrou."""
        await socket.accept()
        origin = socket.headers.get("origin")
        own = f"//{socket.headers.get('host', '')}"
        if origin and origins and origin not in origins and not origin.endswith(own):
            return await refuse(socket, AuthError(403, "origin_not_allowed", "origem não autorizada"))
        token, after = "", None
        try:
            if auth.configured:
                raw = (await asyncio.wait_for(socket.receive_text(), 10)).strip()
                if raw.startswith("{"):
                    data = json.loads(raw)
                    token, after = str(data.get("token", "")), data.get("after")
                    after = after if isinstance(after, int) and after >= 0 else None
                else:
                    token = raw
            await run_in_threadpool(auth.authenticate, token)
            return token, after
        except AuthError as exc:
            return await refuse(socket, exc)
        except (asyncio.TimeoutError, ValueError):
            return await refuse(socket, AuthError(401, "missing_token", "envie o token na primeira mensagem"))

    async def refuse(socket: WebSocket, exc: AuthError) -> None:
        await socket.send_json({"type": "error", "code": exc.code, "message": exc.message})
        await socket.close(code=1008)

    async def pump(socket: WebSocket, token: str, step, heartbeat) -> None:
        """Envia o que houver de novo, confere a sessão periodicamente e mantém a conexão viva."""
        beat = checked = time.monotonic()
        polled, version = 0.0, None
        gone = asyncio.create_task(wait_close(socket))
        try:
            while not gone.done():
                now = time.monotonic()
                if version != svc.bus.version or now - polled >= 1.0:  # aviso imediato ou consulta de segurança
                    version, polled = svc.bus.version, now
                    for message in await run_in_threadpool(step):
                        await socket.send_json(message)
                        beat = time.monotonic()
                if now - checked > RECHECK:
                    checked = now
                    try:
                        await run_in_threadpool(auth.authenticate, token)
                    except AuthError as exc:
                        if exc.status != 503:
                            return await refuse(socket, exc)
                if now - beat > HEARTBEAT:
                    beat = now
                    await socket.send_json(await run_in_threadpool(heartbeat))
                await asyncio.wait({gone}, timeout=0.1)
        except (WebSocketDisconnect, RuntimeError):
            return
        finally:
            gone.cancel()

    async def wait_close(socket: WebSocket) -> None:
        try:
            while (await socket.receive())["type"] != "websocket.disconnect":
                pass
        except RuntimeError:
            pass

    @app.websocket("/ws/events")
    async def office(socket: WebSocket):
        try:
            entered = await enter(socket)
        except WebSocketDisconnect:
            return
        if not entered:
            return
        token, after = entered
        last = await run_in_threadpool(svc.store.last_seq)
        cursor = last if after is None or after > last else max(after, last - MAX_REPLAY)
        agents = await run_in_threadpool(svc.office.snapshot)

        def step():
            nonlocal cursor
            found = svc.store.office_events(cursor)
            if found:
                cursor = found[-1]["seq"]
            return found
        try:
            await socket.send_json({"type": "connected", "at": utcnow().isoformat(), "seq": cursor,
                                    "environment": "simulation", "agents": agents})
        except (WebSocketDisconnect, RuntimeError):
            return
        await pump(socket, token, step, lambda: {
            "type": "heartbeat", "at": utcnow().isoformat(), "seq": cursor, "status": svc.health(verify=False)["status"]})

    @app.websocket("/ws")
    async def meetings(socket: WebSocket):
        """Atas completas das reuniões (formato anterior, mantido)."""
        try:
            entered = await enter(socket)
        except WebSocketDisconnect:
            return
        if not entered:
            return
        sent = {m["id"] for m in (await run_in_threadpool(svc.store.events, "meeting", 20))[1:]}

        def step():
            new = [m for m in reversed(svc.store.events("meeting", 20)) if m["id"] not in sent]
            sent.update(m["id"] for m in new)
            return [{"type": "meeting", "data": m} for m in new]
        await pump(socket, entered[0], step, lambda: {
            "type": "heartbeat", "data": svc.health(verify=False)["status"]})
