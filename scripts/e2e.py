"""Teste de conjunto com a Binance real: API e trabalhador em processos separados, WebSocket e queda forçada.

Uso: python scripts/e2e.py     (usa DATABASE_URL e REDIS_URL se definidos; senão, SQLite temporário)
"""
import asyncio
import collections
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.request

import websockets

PORT = int(os.environ.get("E2E_PORT", "8765"))
TOKEN = secrets.token_urlsafe(24)
ENV = {**os.environ, "PALACIO_API_TOKEN": TOKEN, "PALACIO_WORKER": "0", "PALACIO_STREAM": "1",
       "PALACIO_PUBLIC_SOURCES": "1", "PALACIO_SYMBOLS": "BTCUSDT,ETHUSDT", "PYTHONUTF8": "1",
       "PALACIO_DATA": os.environ.get("PALACIO_DATA") or tempfile.mkdtemp()}


def call(path, method="GET", body=None):
    request = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", method=method,
                                     data=None if body is None else json.dumps(body).encode(),
                                     headers={"authorization": f"Bearer {TOKEN}", "content-type": "application/json"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.loads(response.read())


def until(check, seconds, what):
    end = time.time() + seconds
    while time.time() < end:
        try:
            value = check()
            if value:
                return value
        except OSError:
            pass
        time.sleep(0.5)
    raise SystemExit(f"FALHOU: {what}")


def start(*args):
    return subprocess.Popen([sys.executable, *args], env=ENV, stdout=subprocess.DEVNULL)


async def listen(seen, ready, done):
    async with websockets.connect(f"ws://127.0.0.1:{PORT}/ws/events", max_size=None) as ws:
        await ws.send(TOKEN)
        hello = json.loads(await ws.recv())
        assert hello["type"] == "connected" and len(hello["agents"]) == 24
        ready.set()
        while not done.is_set():
            try:
                seen.append(json.loads(await asyncio.wait_for(ws.recv(), 1)))
            except asyncio.TimeoutError:
                pass


async def main():
    api = start("-m", "uvicorn", "palacio.api.app:create_app", "--factory", "--port", str(PORT), "--log-level", "warning")
    worker = None
    try:
        await asyncio.to_thread(until, lambda: call("/health"), 60, "API não subiu")
        seen, ready, done = [], asyncio.Event(), asyncio.Event()
        listener = asyncio.create_task(listen(seen, ready, done))
        await asyncio.wait_for(ready.wait(), 20)
        worker = start("-m", "palacio", "worker")
        meetings = await asyncio.to_thread(until, lambda: len(m := call("/api/meetings")) >= 2 and m, 180, "sem reuniões")
        await asyncio.sleep(2)
        kinds = collections.Counter(e["type"] for e in seen)
        print("reuniões:", [(m["symbol"], m["decision"]["action"], m["source"]) for m in meetings])
        print("eventos recebidos ao vivo:", dict(kinds))
        print("origens:", dict(collections.Counter(e.get("data_origin") for e in seen)))
        reply = await asyncio.to_thread(call, "/api/agents/22_magnus/chat", "POST",
                                        {"message": "Por que você não realizou operações hoje?"})
        print("conversa:", reply["mode"], "-", reply["reply"]["content"][:300])
        before = await asyncio.to_thread(call, "/api/wallet")

        worker.kill()                      # queda sem despedida
        worker.wait()
        started = time.time()
        worker = start("-m", "palacio", "worker")
        stamp = (await asyncio.to_thread(call, "/api/system/health"))["last_cycle"]
        await asyncio.to_thread(until, lambda: call("/api/system/health")["last_cycle"] != stamp, 90, "não se recuperou")
        after = await asyncio.to_thread(call, "/api/wallet")
        health = await asyncio.to_thread(call, "/api/system/health")
        print(f"recuperado em {time.time() - started:.0f}s; reuniões repetidas:",
              len(await asyncio.to_thread(call, "/api/meetings")) - len(meetings))
        assert after["cash"] == before["cash"] and after["trades"] == before["trades"] and health["audit_ok"]
        assert {e["seq"] for e in seen if "seq" in e} and kinds["agent_completed"] + kinds["agent_error"] >= 48
        print("serviços:", {k: v["status"] for k, v in health["services"].items()}, "| erros:", health["errors"])
        done.set()
        await listener
        print("OK")
    finally:
        for process in (worker, api):
            if process:
                process.kill()


asyncio.run(main())
