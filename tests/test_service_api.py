import json
import time
from urllib.parse import parse_qs, urlparse

import pytest

from conftest import ROOT
from palacio.data.binance import BinanceClient
from palacio.service import Service

H = 3_600_000


def fake(url, timeout):
    parsed = urlparse(url)
    q = {k: v[0] for k, v in parse_qs(parsed.query).items()}
    if parsed.path.endswith("time"):
        return 200, {}, json.dumps({"serverTime": int(time.time() * 1000)}).encode()
    if parsed.path.endswith("price"):
        return 200, {}, b'{"price": "100"}'
    first = (int(q["startTime"]) + H - 1) // H * H
    rows = [[t, "100", "101", "99", "100", "50"]
            for t in range(first, int(q["endTime"]) + 1, H)][: int(q["limit"])]
    return 200, {}, json.dumps(rows).encode()


def env_for(tmp_path, url=None):
    return {"PALACIO_CONFIG": str(ROOT / "config"), "PALACIO_DATA": str(tmp_path), "PALACIO_SYMBOLS": "BTCUSDT",
            "DATABASE_URL": url if url and "://" in str(url) else ""}


def make(tmp_path, transport=fake, url=None):
    return Service(env_for(tmp_path, url), BinanceClient(transport, sleep=lambda s: None))


def test_service_analyses_each_candle_once_even_after_restart(tmp_path):
    service = make(tmp_path)
    assert len(service.run_once()) == 1 and not service.errors
    if time.time() * 1000 % H > H - 2000:  # evita a virada da hora
        pytest.skip("virada de candle")
    assert service.run_once() == []
    assert make(tmp_path).run_once() == []


def test_service_survives_exchange_outage(tmp_path):
    def down(url, timeout):
        raise OSError("sem rede")
    service = make(tmp_path, down)
    assert service.run_once() == []
    assert service.health()["status"] == "degraded" and "BTCUSDT" in service.errors


def test_emergency_stop_is_persisted(tmp_path):
    make(tmp_path).emergency_stop()
    service = make(tmp_path)
    service.broker.sync_halt()
    assert service.broker.halted
    service.resume()
    service.broker.sync_halt()
    assert not service.broker.halted


def test_api(tmp_path):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from palacio.api.app import create_app

    service = make(tmp_path)
    service.run_once()
    client = TestClient(create_app(service, token="segredo", start_worker=False))
    auth = {"authorization": "Bearer segredo"}
    assert client.get("/health").json()["real_money"] is False
    assert client.get("/api/portfolio").status_code == 401
    for path in ("system/health", "agents", "agents/magnus", "portfolio", "market/BTCUSDT",
                 "indicators/BTCUSDT", "history", "decisions", "meetings", "strategies",
                 "simulations", "performance", "risk", "audit", "costs", "memory/magnus",
                 "memory/coletiva"):
        assert client.get(f"/api/{path}", headers=auth).status_code == 200, path
    assert len(client.get("/api/agents", headers=auth).json()) == 24
    assert client.post("/api/simulations/backtest", json={}, headers=auth).status_code == 422
    with client.websocket_connect("/ws") as ws:
        ws.send_text("segredo")
        assert ws.receive_json()["type"] == "meeting"
    assert client.post("/api/risk/emergency-stop", headers=auth).json()["halted"] is True
    assert "/api/meetings" in client.get("/openapi.json").json()["paths"]
    # formatos herdados da API v0.1.0
    assert client.get("/agents", headers=auth).json()[0]["agent_id"] == "01_atlas"
    found = client.get("/meetings", headers=auth).json()
    assert client.get(f"/meetings/{found[0]['meeting_id']}", headers=auth).json()["participants"]
    assert set(client.get("/portfolio", headers=auth).json()) >= {"cash", "positions", "equity_peak"}
    assert client.get("/audit/summary", headers=auth).json()["meetings"] == 1
    assert client.post("/cycles/run", json={}).status_code == 401
    assert client.post("/cycles/run", json={}, headers=auth).json()["final_decision"]
    with client.websocket_connect("/ws/events") as ws:
        ws.send_text("segredo")
        assert ws.receive_json()["type"] == "connected"
    open_client = TestClient(create_app(service, token="", start_worker=False))
    assert open_client.post("/api/risk/emergency-stop").status_code == 503


def test_langgraph_matches_pipeline(tmp_path):
    pytest.importorskip("langgraph")
    from palacio.orchestrator.graph import build_graph

    service = make(tmp_path)
    captured = []
    assert service.orchestrator == "langgraph"  # o serviço usa o grafo quando instalado
    service._orchestrate = lambda ctx: captured.append(ctx) or {"decision": {"action": "WAIT"}}
    service.run_once()
    meeting = build_graph(service.pipeline).invoke(service.pipeline.initial(captured[0]))["meeting"]
    assert len(meeting["reports"]) == 24 and meeting["decision"]["action"] == "WAIT"
