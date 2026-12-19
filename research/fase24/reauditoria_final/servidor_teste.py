"""API local isolada para a reauditoria: dados temporários, tokens/JWKS de teste, cotação falsa, sem rede externa.

Uso: PYTHONPATH="<raiz>/src;<finseg>/tests" python servidor_teste.py <dados> <porta>
Rotas /_t/* só existem neste servidor de teste.
"""
import asyncio
import os
import sys
from pathlib import Path

os.environ["PALACIO_CORS_ORIGINS"] = "http://localhost:3000"

import uvicorn
from fastapi import Request
from fastapi.responses import Response

from palacio.api.app import create_app
from palacio.auth import Auth
from palacio.schemas import utcnow
from conftest import order, quote
from test_access import URL, jwks, token
from test_service_api import make

dados, porta = Path(sys.argv[1]), int(sys.argv[2])
svc = make(dados)
preco = ["100"]
svc._quote = lambda symbol, candles=None: quote(preco[0], at=utcnow(), symbol=symbol)[symbol]
app = create_app(svc, token="segredo", start_worker=False,
                 auth=Auth(svc.store, {"SUPABASE_URL": URL, "PALACIO_ACESSO_CLIENTES": "aberto"}, "segredo", jwks))
modo = {}


@app.middleware("http")
async def falhas(request: Request, call_next):
    p = request.url.path
    if p == "/api/risk" and modo.get("risk"):
        return Response(modo["risk"], 200, media_type="text/html")
    r = await call_next(request)
    if p == "/api/risk/emergency-stop" and modo.get("parada") == "pendura":
        await asyncio.sleep(60)  # grava a parada e nunca responde (o teste mata o processo)
    return r


def t(cmd: str, sub: str = "u1", role: str = "operador", aal: str = "aal2", v: str = ""):
    if cmd == "token":
        return {"token": token(role, aal=aal, sub=sub, session="s-" + sub + role + aal)}
    if cmd == "modo":
        k, _, val = v.partition(":")
        modo[k] = val
    if cmd == "comprar":
        with svc.writer():
            svc.broker.execute(order(qty="1", now=utcnow()), quote("100", at=utcnow()), utcnow())
            conta = svc.contas.de("u1")
            conta.broker.execute(order(qty="1", now=utcnow()), quote("100", at=utcnow()), utcnow())
    if cmd == "carteira_parar":
        svc.contas.de(sub).store.put("halt", True)
    if cmd == "ilegivel":
        (svc.contas.pasta / ("0" * 32 + ".db")).write_bytes(b"isto nao e um banco sqlite" * 100)
    if cmd == "preco":
        preco[0] = v
    if cmd == "protect":
        with svc.writer():
            svc.protect()
    conta = svc.contas.de("u1")
    return {"halt": bool(svc.store.get("halt", False)), "liquidate": bool(svc.store.get("liquidate", False)),
            "sistema": {k: str(q) for k, q in svc.broker.snapshot().positions.items()},
            "conta": {k: str(q) for k, q in conta.broker.snapshot().positions.items()},
            "protecao": {k: {a: str(b) for a, b in q.items()} for k, q in svc.broker.snapshot().protection.items()},
            "paradas_registradas": svc.store.db.execute("SELECT COUNT(*) FROM audit WHERE event='emergency_stop'")[0][0]}


app.add_api_route("/_t/{cmd}", t, methods=["GET"])
# rotas de teste antes de qualquer rota "pega-tudo"
app.router.routes.insert(0, app.router.routes.pop())
uvicorn.run(app, host="127.0.0.1", port=porta, log_level="warning")
