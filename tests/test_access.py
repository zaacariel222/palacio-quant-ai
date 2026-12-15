"""Login, papéis, sessões, conversa com agentes, configuração de IA e WebSocket."""
import json
import time
from datetime import timedelta

import pytest

pytest.importorskip("fastapi")
jwt = pytest.importorskip("jwt")
from cryptography.hazmat.primitives.asymmetric import ec  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from conftest import ROOT  # noqa: E402
from palacio.ai.gateway import Gateway  # noqa: E402
from palacio.ai.providers import PROVIDERS, AIError, Provider  # noqa: E402
from palacio.api.app import create_app  # noqa: E402
from palacio.auth import Auth  # noqa: E402
from palacio.chat import is_command  # noqa: E402
from palacio.schemas import utcnow  # noqa: E402
from palacio.store import Store  # noqa: E402
from test_pipeline import ENV, answer  # noqa: E402
from test_service_api import make  # noqa: E402

URL = "https://exemplo.supabase.co"
KEY, OTHER = ec.generate_private_key(ec.SECP256R1()), ec.generate_private_key(ec.SECP256R1())


def jwks(url):
    assert url == f"{URL}/auth/v1/.well-known/jwks.json"
    return {"keys": [{**json.loads(jwt.algorithms.ECAlgorithm.to_jwk(KEY.public_key())), "kid": "k1", "alg": "ES256"}]}


def token(role="visualizador", aal="aal2", session="s1", sub="u1", key=KEY, alg="ES256", kid="k1", **extra):
    claims = {"sub": sub, "aud": "authenticated", "iss": f"{URL}/auth/v1", "exp": int(time.time()) + 600,
              "session_id": session, "aal": aal, "app_metadata": {"palacio_role": role} if role else {}, **extra}
    return jwt.encode(claims, key, algorithm=alg, headers={"kid": kid})


def bearer(*args, **kw):
    return {"authorization": "Bearer " + token(*args, **kw)}


@pytest.fixture
def service(tmp_path):
    service = make(tmp_path)
    service.run_once()
    return service


@pytest.fixture
def client(service):
    return TestClient(create_app(service, token="segredo", start_worker=False,
                                 auth=Auth(service.store, {"SUPABASE_URL": URL, "PALACIO_ACESSO_CLIENTES": "aberto"}, "segredo", jwks)))


# ---- token ----
@pytest.mark.parametrize("build,status,code", [
    (lambda: token(), 200, None),
    (lambda: "lixo", 401, "invalid_token"),
    (lambda: token(key=OTHER), 401, "invalid_token"),
    (lambda: token(kid="outra"), 401, "invalid_token"),
    (lambda: token(exp=int(time.time()) - 60), 401, "token_expired"),
    (lambda: token(aud="outro"), 401, "invalid_token"),
    (lambda: token(iss="https://malicioso.supabase.co/auth/v1"), 401, "invalid_token"),
    (lambda: token(key="segredo-hs256-com-trinta-e-dois-bytes", alg="HS256"), 401, "invalid_token"),
    (lambda: token(role=None), 403, "no_role"),
    (lambda: token(role=None, user_metadata={"palacio_role": "proprietario"}), 403, "no_role"),
    (lambda: token(is_anonymous=True), 403, "no_role"),
    (lambda: token(session=None), 401, "invalid_token"),
])
def test_tokens(client, build, status, code):
    reply = client.get("/api/wallet", headers={"authorization": "Bearer " + build()})
    assert reply.status_code == status and reply.json().get("code") == code


def test_second_issuer_only_when_configured(service):
    other = "https://c--projeto-prod.lovable.cloud/auth/v1"
    headers = {"authorization": "Bearer " + token(iss=other)}
    plain = TestClient(create_app(service, token="", start_worker=False, auth=Auth(service.store, {"SUPABASE_URL": URL, "PALACIO_ACESSO_CLIENTES": "aberto"}, "", jwks)))
    assert plain.get("/api/auth/me", headers=headers).json()["code"] == "invalid_token"
    both = Auth(service.store, {"SUPABASE_URL": URL, "PALACIO_ACESSO_CLIENTES": "aberto", "SUPABASE_JWT_ISSUERS": other + "/"}, "", jwks)
    assert TestClient(create_app(service, token="", start_worker=False, auth=both)).get(
        "/api/auth/me", headers=headers).json()["role"] == "visualizador"
    with pytest.raises(ValueError):
        Auth(service.store, {"SUPABASE_URL": URL, "PALACIO_ACESSO_CLIENTES": "aberto", "SUPABASE_JWT_ISSUERS": "http://inseguro"}, "")


def test_unsigned_token_is_refused(client):
    body = jwt.encode({"sub": "u"}, None, algorithm="none")
    assert client.get("/api/wallet", headers={"authorization": f"Bearer {body}"}).status_code == 401


def test_roles_and_second_factor(client):
    run, stop, budget = "/cycles/run", "/api/risk/emergency-stop", "/api/ai/budget"
    value = {"paid_calls_authorized": True, "daily_cost_usd": 1}
    assert client.post(run, json={}, headers=bearer("visualizador")).json()["code"] == "forbidden"
    assert client.post(run, json={}, headers=bearer("operador", aal="aal1")).json()["code"] == "mfa_required"
    assert client.post(run, json={}, headers=bearer("operador")).status_code == 200
    assert client.get("/api/ai/config", headers=bearer("operador")).status_code == 403
    assert client.get("/api/ai/config", headers=bearer("administrador")).status_code == 200
    assert client.put(budget, json=value, headers=bearer("administrador")).status_code == 403
    assert client.put(budget, json=value, headers=bearer("proprietario")).status_code == 200
    assert client.post(stop, headers=bearer("visualizador")).status_code == 403
    assert client.post(stop, json={"liquidate": True}, headers=bearer("operador", aal="aal1")).status_code == 403
    assert client.post(stop, headers=bearer("operador", aal="aal1")).json()["halted"]


def test_sessions_can_be_listed_revoked_and_expire(client, service):
    mine, other = bearer(session="a", sub="u1"), bearer(session="b", sub="u2")
    boss = bearer("administrador", session="c", sub="chefe")
    for h in (mine, other, boss):
        assert client.get("/api/auth/me", headers=h).status_code == 200
    assert [s["session_id"] for s in client.get("/api/auth/sessions", headers=mine).json()] == ["a"]
    assert client.delete("/api/auth/sessions/b", headers=mine).status_code == 404
    assert client.delete("/api/auth/sessions/b", headers=boss).status_code == 200
    assert client.get("/api/auth/me", headers=other).json()["code"] == "session_revoked"
    assert client.post("/api/auth/logout", headers=mine).status_code == 200
    assert client.get("/api/auth/me", headers=mine).status_code == 401
    service.store.db.execute("UPDATE sessions SET first_seen=? WHERE session_id='c'",
                             ((utcnow() - timedelta(hours=13)).isoformat(),))
    assert client.get("/api/auth/me", headers=boss).json()["code"] == "session_expired"


def test_without_configured_login_everything_is_closed(service):
    closed = TestClient(create_app(service, token="", start_worker=False, auth=Auth(service.store, {})))
    assert closed.get("/health").status_code == 200
    assert closed.get("/api/wallet").status_code == closed.get("/agents").status_code == 503


def test_cors_only_for_listed_domains(service, monkeypatch):
    monkeypatch.setenv("PALACIO_CORS_ORIGINS", "https://app.exemplo.com")
    app = TestClient(create_app(service, token="segredo", start_worker=False))
    ask = lambda origin: app.options("/api/wallet", headers={"origin": origin, "access-control-request-method": "GET"})
    assert ask("https://app.exemplo.com").headers["access-control-allow-origin"] == "https://app.exemplo.com"
    assert "access-control-allow-origin" not in ask("https://malicioso.com").headers
    with app.websocket_connect("/ws/events", headers={"origin": "https://malicioso.com"}) as ws:
        assert ws.receive_json()["code"] == "origin_not_allowed"
    monkeypatch.setenv("PALACIO_CORS_ORIGINS", "*")
    with pytest.raises(ValueError):
        create_app(service, token="segredo", start_worker=False)


# ---- WebSocket ----
def test_websocket_snapshot_then_events_and_resume(client, service):
    with client.websocket_connect("/ws/events") as ws:
        ws.send_text(token())
        hello = ws.receive_json()
        assert hello["type"] == "connected" and len(hello["agents"]) == 24
        service.emergency_stop("teste")
        event = ws.receive_json()
        assert event["type"] == "system_halted" and event["seq"] == hello["seq"] + 1
    with client.websocket_connect("/ws/events") as ws:
        ws.send_text(json.dumps({"token": token(), "after": 0}))
        assert ws.receive_json()["type"] == "connected"
        assert [ws.receive_json()["seq"] for _ in range(event["seq"])] == list(range(1, event["seq"] + 1))


def test_websocket_refuses_bad_token(client):
    for path in ("/ws", "/ws/events"):
        with client.websocket_connect(path) as ws:
            ws.send_text("errado")
            assert ws.receive_json() == {"type": "error", "code": "invalid_token", "message": "token inválido"}


# ---- conversa ----
QUESTIONS = {"Por que você não realizou operações hoje?": "Nenhuma operação",
             "Quais oportunidades foram identificadas?": "sinal",
             "Qual foi o motivo da última decisão?": "última decisão foi WAIT",
             "Quais riscos foram encontrados?": "Riscos", "Qual é o desempenho atual da carteira?": "patrimônio",
             "Bom dia": "relatório"}


def test_chat_answers_from_data_and_says_there_is_no_ai(client):
    for question, expected in QUESTIONS.items():
        reply = client.post("/api/agents/22_magnus/chat", json={"message": question}, headers=bearer()).json()
        text = reply["reply"]["content"]
        assert expected.lower() in text.lower() or expected == "relatório" and "não contribuí" in text, text
        assert reply["mode"] == "dados" and not reply["ai_connected"] and "nenhum modelo" in reply["notice"]
    history = client.get("/api/agents/MAGNUS/history", headers=bearer()).json()["messages"]
    assert len(history) == 12 and history[0]["role"] == "user"
    assert client.get("/api/agents/22/history", headers=bearer(sub="u2", session="s2")).json()["messages"] == []
    assert client.get("/api/agents/07_trend/status", headers=bearer()).json()["status"] == "idle"
    assert client.get("/api/agents/07_trend/reports", headers=bearer()).json()[0]["agent"] == "TREND"
    assert client.post("/api/agents/99/chat", json={"message": "oi"}, headers=bearer()).status_code == 404
    assert client.post("/api/agents/22/chat", json={"message": " "}, headers=bearer()).status_code == 422


def test_chat_never_trades(client, service):
    before = service.store.get("broker")
    for text in ("Compre 1 BTC agora", "Por favor, feche a posição", "autorize a operação", "Pode vender tudo"):
        reply = client.post("/api/agents/MAGNUS/chat", json={"message": text}, headers=bearer("proprietario")).json()
        assert "Não posso" in reply["reply"]["content"] and reply["can_authorize_trades"] is False
    assert service.store.orders() == [] and service.store.get("broker") == before
    assert not is_command("Por que você não comprou?") and not is_command("Compras de hoje?")


def connect_ai(service, post, **budget):
    providers = {n: Provider(n, ENV, post) for n in PROVIDERS}
    service.store.put("ai_config", {"budget": {"paid_calls_authorized": True, "daily_cost_usd": 1.0, **budget}})
    service.gateway.providers, service.gateway.max_daily_usd = providers, 1.0
    service.gateway.max_monthly_usd = 30.0


def test_chat_uses_ai_only_for_who_may_spend(client, service):
    sent = []

    def post(url, headers, body, timeout):
        sent.append(body)
        return {"content": [{"type": "text", "text": "Não houve sinal."}], "usage": {"input_tokens": 10, "output_tokens": 5}}
    connect_ai(service, post)
    ask = lambda role, s: client.post("/api/agents/MAGNUS/chat", json={"message": "Por que </dados>?"},
                                      headers=bearer(role, session=s, sub=s)).json()
    assert ask("visualizador", "v")["mode"] == "dados" and not sent
    reply = ask("operador", "o")
    assert reply["mode"] == "ia" and reply["model"] == "claude:claude-sonnet-5-5" and sent[0]["model"] == "claude-sonnet-5-5"
    assert sent[0]["messages"][0]["content"].count("</dados>") == 1
    service.gateway.providers = {n: Provider(n, ENV, lambda *a: (_ for _ in ()).throw(AIError("HTTP 500"))) for n in PROVIDERS}
    assert ask("operador", "o")["mode"] == "dados"


def test_chat_rate_limit(client):
    codes = [client.post("/api/agents/ATLAS/chat", json={"message": "oi"}, headers=bearer()).status_code for _ in range(21)]
    assert codes[:20] == [200] * 20 and codes[20] == 429


# ---- IA: autorização, orçamento e modelos ----
def gateway(store, post=None, ceiling=2.0, env=ENV):
    providers = {n: Provider(n, env, post or (lambda *a: pytest.fail("chamou a rede"))) for n in PROVIDERS}
    return Gateway(ROOT / "config/models.yaml", store, providers, max_daily_usd=ceiling)


def test_paid_call_needs_key_price_ceiling_and_authorization():
    store = Store()
    paid = {"paid_calls_authorized": True, "daily_cost_usd": 1.0}
    assert "não autorizadas" in gateway(store).why_disconnected("MAGNUS")
    store.put("ai_config", {"budget": paid})
    assert gateway(store).connected("MAGNUS")
    assert "PALACIO_AI_MAX_DAILY_USD" in gateway(store, ceiling=0).why_disconnected("MAGNUS")
    assert "chave ausente" in gateway(store, env={}).why_disconnected("MAGNUS")
    store.put("ai_config", {"budget": paid, "agents": {"MAGNUS": {"route": ["claude:modelo-novo"]}}})
    assert "preço" in gateway(store).why_disconnected("MAGNUS")
    assert not gateway(store).connected("TREND") and "sem IA" in gateway(store).why_disconnected("TREND")


def test_budget_is_reserved_before_the_call_and_kept_when_unknown():
    store = Store()
    store.put("ai_config", {"budget": {"paid_calls_authorized": True, "daily_cost_usd": 0.02}})

    def timeout(*args):
        raise AIError("falha de rede")
    g = gateway(store, timeout)
    with pytest.raises(AIError, match="rede"):
        g.ask("MAGNUS", "s", {})
    assert g.usage()["cost_usd"] > 0                       # pode ter sido cobrada: continua contando
    with pytest.raises(AIError, match="orçamento"):
        for _ in range(10):
            try:
                g.ask("MAGNUS", "s", {})
            except AIError as exc:
                if "rede" not in str(exc):
                    raise
    assert g.usage()["cost_usd"] <= 0.02
    with pytest.raises(AIError, match="MAGNUS"):           # limite próprio do agente
        store.put("ai_config", {"budget": {"paid_calls_authorized": True, "daily_cost_usd": 2},
                                "agents": {"MAGNUS": {"route": ["claude:claude-opus-5-5"], "daily_tokens": 10}}})
        g.ask("MAGNUS", "s", {})


def test_each_agent_has_its_own_model_and_invented_numbers_do_not_trade():
    store, used = Store(), []
    store.put("ai_config", {"budget": {"paid_calls_authorized": True, "daily_cost_usd": 2}})

    def post(url, headers, body, timeout):
        used.append(body["model"])
        reply = answer("BUY")
        reply["content"][0]["text"] = reply["content"][0]["text"].replace("resposta de teste", "alvo em 123.45")
        return reply
    g = gateway(store, post)
    result = g.ask("ORACLE", "s", {"preco": 100.5})
    assert result.signal == "WAIT" and "sem origem" in result.uncertainties[0]
    assert g.ask("MAGNUS", "s", {"preco": 123.45}).signal == "BUY"
    assert used == ["claude-haiku-5-5", "claude-sonnet-5-5"]


def test_panel_changes_are_validated_audited_and_hide_keys(client, service):
    boss = bearer("administrador")
    ok = client.put("/api/ai/agents/22_magnus", json={"route": ["claude:claude-opus-5-5"]}, headers=boss)
    assert ok.status_code == 200 and service.gateway.agent_config("MAGNUS").route == ["claude:claude-opus-5-5"]
    assert client.put("/api/ai/agents/07_trend", json={"route": []}, headers=boss).status_code == 422
    assert client.put("/api/ai/agents/MAGNUS", json={"route": ["desconhecido:x"]}, headers=boss).status_code == 422
    assert service.store.events("ai_config_changed")[0]["by"] == "u1"
    service.gateway.providers = {n: Provider(n, {"ANTHROPIC_API_KEY": "chave-secreta"}) for n in PROVIDERS}
    body = client.get("/api/ai/config", headers=boss).text
    assert "chave-secreta" not in body and '"key_present":true' in body
    assert client.get("/painel").status_code == 200


def test_signals_are_scored_at_a_fixed_horizon(service):
    from palacio.evaluation import resolve_signals, scorecard
    H = 3_600_000
    candles = service.cache.load("BTCUSDT", "1h")
    start = candles[0].open_time
    for i, (signal, price) in enumerate((("BUY", 50.0), ("SELL", 50.0))):
        service.store.db.execute(
            "INSERT INTO predictions(meeting_id,agent,mode,symbol,interval,signal,price,created_ms,due_ms) "
            "VALUES (?,?,'calculo','BTCUSDT','1h',?,?,?,?)", (str(i), "TREND", signal, price, start, start + 24 * H))
    assert resolve_signals(service.store, service.cache) == 2
    card = scorecard(service.store)["signals"][0]
    assert card["judged"] == 2 and card["accuracy_pct"] == 50 and not card["conclusive"]


def test_window_report_measures_closed_trades(service):
    from conftest import order, quote
    from palacio.evaluation import window_report
    now = utcnow()
    for price in ("110", "90"):
        assert service.broker.execute(order(now=now, qty="1"), quote(at=now), now)[1]
        assert service.broker.protect(quote(price, at=now), now)[0][2]
        now += timedelta(seconds=301)
    report = window_report(service.store, service.cache, "90d", ["BTCUSDT"], "1h")
    assert report["closed_trades"] == 2 and report["win_rate_pct"] == 50
    assert report["profit_factor"] == pytest.approx(report["gross_profit"] / report["gross_loss"], abs=1e-3)
    assert report["expectancy"] == pytest.approx(report["realized_pnl"] / 2, abs=1e-5)


def test_evaluation_and_muse_routes(client):
    for path in ("/wallet", "/evaluation/24h", "/events", "/api/wallet", "/api/orders", "/api/evaluation/7d",
                 "/api/ai/performance", "/api/office", "/api/system/services", "/api/history?limit=5"):
        assert client.get(path, headers=bearer()).status_code == 200, path
    assert client.get("/metrics").status_code == 404


def test_fase12_admin_da_ia_por_papel(client):
    assert client.get("/api/ai/admin", headers=bearer("operador")).status_code == 403
    r = client.get("/api/ai/admin", headers=bearer("administrador"))
    assert r.status_code == 200
    corpo = r.json()
    assert {"provedores", "travas", "hoje", "mes", "alertas", "agentes"} <= set(corpo)
    assert set(corpo["agentes"]) >= {"SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS"}
    assert client.post("/api/ai/verificar", headers=bearer("administrador")).status_code == 403
    v = client.post("/api/ai/verificar", headers=bearer("proprietario"))
    assert v.status_code == 200 and v.json()["ok"] is False      # sem chave: não acessa a rede


def test_fase12_dossie_da_decisao(client):
    h = bearer("visualizador")
    d = client.get("/api/decisions?limit=1", headers=h).json()[0]
    r = client.get(f"/api/decisions/{d['id']}/dossie", headers=h)
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["registrado_na_reuniao"] is True and corpo["processamento"]["recebidos"] == 24
    assert corpo["resultado_posterior"]["situacao"] in ("sem previsão registrada", "pendente")
    assert client.get("/api/decisions/inexistente/dossie", headers=h).status_code == 404


def test_fase12_aprendizado(client):
    r = client.get("/api/aprendizado", headers=bearer("visualizador"))
    assert r.status_code == 200 and r.json()["reunioes"] >= 1 and "nota" in r.json()


def test_fase12_central_do_proprietario(client, tmp_path, monkeypatch):
    import json as _json
    (tmp_path / "comparacao").mkdir()
    (tmp_path / "comparacao" / "2026-12-15.json").write_text(_json.dumps({"ranking": [{"carteira": "caixa"}]}))
    monkeypatch.setenv("PALACIO_ESTRATEGIAS_DIR", str(tmp_path))
    assert client.get("/api/central", headers=bearer("operador")).status_code == 403
    r = client.get("/api/central", headers=bearer("administrador"))
    assert r.status_code == 200
    c = r.json()
    for k in ("agentes", "vps", "testnet", "ia", "laboratorio", "ranking_carteiras", "ultimas_operacoes",
              "ultimas_decisoes", "alertas", "resultado_liquido", "backups", "disponibilidade"):
        assert k in c, k
    assert c["dinheiro_real"] is False and c["ranking_carteiras"]["ranking"] == [{"carteira": "caixa"}]
    assert c["laboratorio"]["situacao"] == "não montado neste serviço"
    assert len(c["ultimas_decisoes"]) >= 1


def test_fase12_central_le_o_monitor(client, tmp_path, monkeypatch):
    import json as _json
    (tmp_path / "estado.json").write_text(_json.dumps({"em": "2026-12-15T02:00:00+00:00", "problemas": ["backup do banco com 30 h"],
                                                       "backups": {"banco_idade_h": 30, "contas_idade_h": 2, "limite_h": 26}}))
    monkeypatch.setenv("PALACIO_MONITOR_DIR", str(tmp_path))
    c = client.get("/api/central", headers=bearer("administrador")).json()
    assert "backup do banco com 30 h" in c["alertas"] and c["backups"]["banco_idade_h"] == 30


def test_fase121_assistente_e_historico_da_ia(client, service):
    h = bearer("administrador")
    corpo = client.get("/api/ai/admin", headers=h).json()
    passos = corpo["assistente"]["passos"]
    assert [p["passo"] for p in passos] == [1, 2, 3, 4, 5, 6] and corpo["assistente"]["pronto"] is False
    assert passos[0]["ok"] is False and passos[5]["ok"] is False          # sem chave e sem autorização
    assert passos[4]["valor"]["mensal"] == 20.0 and passos[4]["valor"]["diario"] == 0.66
    assert set(corpo["contribuicao"]) == {"SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS"}
    assert corpo["contribuicao"]["MAGNUS"]["reunioes"] >= 1 and corpo["contribuicao"]["MAGNUS"]["respondeu"] == 0
    assert corpo["qualidade"]["MAGNUS"] == {"chamadas": 0, "situacao": "sem chamadas ainda"}
    assert "modelos_configurados" in corpo["agentes"]["MAGNUS"]
    service.store.db.execute("INSERT INTO ai_calls(at,day,agent,provider,model,tokens,cost_usd,latency_ms,status) "
                             "VALUES ('2026-12-15T02:00:00','2026-12-15','MAGNUS','claude','claude-sonnet-5-5',1200,0.01,900,'ok')")
    hist = client.get("/api/ai/historico?limit=5", headers=h).json()
    assert hist[0]["agent"] == "MAGNUS" and hist[0]["latency_ms"] == 900 and "content" not in hist[0]
    assert client.get("/api/ai/historico", headers=bearer("operador")).status_code == 403


def test_fase122_relatorio_diario(client, service, tmp_path, monkeypatch):
    import json as _json
    from datetime import datetime, timezone
    est = tmp_path / "est"
    (est / "comparacao").mkdir(parents=True)
    hoje = datetime.now(timezone.utc).date().isoformat()
    (est / "comparacao" / f"{hoje}.json").write_text(_json.dumps({"ranking": [
        {"carteira": "sma_10_30", "patrimonio": 10000.0, "resultado_liquido_pct": 0.0}]}), encoding="utf-8")
    monkeypatch.setenv("PALACIO_ESTRATEGIAS_DIR", str(est))
    h = bearer("administrador")
    r = client.get("/api/relatorio-diario", headers=h)
    assert r.status_code == 200
    d = r.json()
    assert d["dinheiro_real"] is False and d["dia"] == hoje
    assert d["analises"]["reunioes"] >= 1 and d["analises"]["relatorios_de_agentes"] >= 20
    assert d["custos"]["ia_usd"] == 0 and d["carteiras"][0]["variacao_no_dia_pp"] is None   # sem dia anterior: não inventa
    assert "Relatório executivo" in d["texto"] and "nenhum dinheiro real" in d["texto"]
    assert client.get("/api/relatorio-diario?dia=2020-01-01", headers=h).json()["analises"]["reunioes"] == 0
    assert client.get("/api/relatorio-diario", headers=bearer("operador")).status_code == 403
    assert client.get("/api/relatorio-diario?dia=ontem", headers=h).status_code == 422


def test_fase15_noticias_e_macro_so_com_login(client):
    for rota in ("/api/news", "/api/macro"):
        assert client.get(rota).status_code == 401
        r = client.get(rota, headers={"authorization": f"Bearer {token()}"})
        assert r.status_code in (200, 503), r.text          # 503 = fontes públicas desligadas no ambiente de teste
