"""Fase 09: IA por evento, classificação dos WAIT, saída por regra, teto mensal, alertas e modo sombra."""
import json
from datetime import timedelta
from decimal import Decimal as D

import pytest

from conftest import NOW, ROOT, quote
from palacio.agents.registry import load_agents
from palacio.ai.gateway import Gateway
from palacio.ai.providers import PROVIDERS, AIError, Provider
from palacio.data.binance import Candle
from palacio.orchestrator.analysts import Context
from palacio.orchestrator.evento import evento_relevante
from palacio.orchestrator.pipeline import HIERARCHY, Pipeline
from palacio.orchestrator.sombra import Sombra
from palacio.simulation.broker import SimulatedBroker
from palacio.store import Store

H = 3_600_000
ENV = {"ANTHROPIC_API_KEY": "chave-de-teste", "PALACIO_MODEL_CLAUDE": "claude-sonnet-5-5"}


def candles(closes):
    return [Candle(open_time=i * H, open=c, high=c + .05, low=c - .05, close=c, volume=10) for i, c in enumerate(closes)]


FLAT = [100 + 0.1 * (i % 3) for i in range(149)]      # sem cruzamento, sem salto, sem extremo no último candle
UP = [100 + i * 0.1 for i in range(150)]
DOWN = [115 - i * 0.1 for i in range(150)]


def ctx(broker, closes):
    price = str(round(closes[-1], 2))
    return Context(symbol="BTCUSDT", interval="1h", candles=candles(closes), quotes=quote(price), source="teste",
                   now=NOW, portfolio=broker.portfolio, limits=broker._engine.limits)


def answer(signal):
    return {"content": [{"type": "text", "text": json.dumps({"summary": "resposta de teste", "signal": signal})}],
            "usage": {"input_tokens": 1000, "output_tokens": 100}}


def build(engine, store, post=None, env=None, monthly=None, **kw):
    broker = SimulatedBroker(engine, D("10000"), store=store)
    providers = {n: Provider(n, env or {}, post or (lambda *a: pytest.fail("chamou a rede"))) for n in PROVIDERS}
    store.put("ai_config", {"budget": {"paid_calls_authorized": True, "daily_cost_usd": 2.0}})
    gateway = Gateway(ROOT / "config/models.yaml", store, providers, max_daily_usd=2.0, max_monthly_usd=monthly)
    return Pipeline(load_agents(ROOT / "config"), gateway, broker, store, **kw), broker, gateway


def test_evento_relevante_mesma_definicao_da_fase07():
    assert evento_relevante(FLAT) is None
    assert "máxima" in evento_relevante(UP) and "mínima" in evento_relevante(DOWN)
    assert "movimento" in evento_relevante(FLAT[:-1] + [103.0])
    assert evento_relevante(FLAT[:10]).startswith("histórico curto")  # sem base, a IA não é dispensada


def test_sem_evento_a_ia_nao_e_chamada_e_o_wait_e_classificado(engine):
    calls = []
    pipeline, broker, gateway = build(engine, Store(), lambda *a: calls.append(1) or answer("BUY"), ENV, por_evento=True)
    meeting = pipeline.run(ctx(broker, FLAT))
    assert not calls and gateway.usage()["calls"] == 0
    assert meeting["decision"]["action"] == "WAIT" and meeting["tipo_wait"] == "sem_evento" and meeting["evento"] is None
    assert {r["agent"]: r["status"] for r in meeting["reports"]}["MAGNUS"] == "sem_evento"
    # com evento, o mesmo pipeline chama a IA normalmente
    meeting = pipeline.run(ctx(broker, UP))
    assert calls and meeting["evento"] and meeting["tipo_wait"] is None and meeting["decision"]["action"] == "BUY"


def test_wait_por_falha_tecnica_e_por_decisao_do_conselho_sao_diferentes(engine):
    pipeline, broker, _ = build(engine, Store())  # sem chave: MAGNUS desconectado
    assert pipeline.run(ctx(broker, UP))["tipo_wait"] == "falha_tecnica"
    pipeline, broker, _ = build(engine, Store(), lambda *a: answer("WAIT"), ENV)
    assert pipeline.run(ctx(broker, UP))["tipo_wait"] == "decisao_do_conselho"


def test_saida_por_regra_com_magnus_indisponivel_so_reduz_exposicao(engine):
    store = Store()
    entrada, broker, _ = build(engine, store, rules_fallback=True)
    assert entrada.run(ctx(broker, UP))["fill"]          # posição aberta pelo modo de regras
    sem_regra = Pipeline(entrada.agents, entrada.gateway, broker, store)
    m = sem_regra.run(ctx(broker, [x + 0.05 for x in DOWN[:-1]] + [114.9]))
    assert m["decision"]["action"] == "WAIT" and broker.portfolio.positions  # comportamento antigo: sem saída
    com_regra = Pipeline(entrada.agents, entrada.gateway, broker, store, saida_por_regra=True)
    m = com_regra.run(ctx(broker, [x + 0.05 for x in DOWN[:-1]] + [114.9]))
    assert m["decision"]["action"] == "CLOSE" and "regra de saída" in m["decision"]["rationale"]
    assert m["fill"] and not broker.portfolio.positions
    # sem posição, a regra nunca abre operação
    m = com_regra.run(ctx(broker, DOWN))
    assert m["decision"]["action"] == "WAIT" and not broker.portfolio.positions


def test_teto_mensal_bloqueia_e_reserva_respeita(engine):
    _, _, gateway = build(engine, Store(), lambda *a: answer("WAIT"), ENV, monthly=0.0)
    assert "PALACIO_AI_MAX_MONTHLY_USD" in gateway.why_disconnected("MAGNUS")
    store = Store()
    _, _, gateway = build(engine, store, lambda *a: answer("WAIT"), ENV, monthly=0.05)
    mes = NOW.date().isoformat()[:7]
    gateway.ask("MAGNUS", "s", {})
    store.db.execute("INSERT INTO ai_calls(at,day,agent,provider,model,tokens,cost_usd,latency_ms,status) "
                     "VALUES (?,?,?,?,?,?,?,0,'ok')", ((NOW - timedelta(days=40)).isoformat(), mes + "-01", "MAGNUS",
                                                       "claude", "claude-sonnet-5-5", 1, 0.0))
    from palacio.schemas import utcnow
    agora = utcnow().date().isoformat()[:7]
    store.db.execute("INSERT INTO ai_calls(at,day,agent,provider,model,tokens,cost_usd,latency_ms,status) "
                     "VALUES (?,?,?,?,?,?,?,0,'ok')", (utcnow().isoformat(), agora + "-01", "STRATEGIST",
                                                       "claude", "claude-sonnet-5-5", 1, 0.049))
    with pytest.raises(AIError, match="mensal"):
        gateway.ask("MAGNUS", "s", {"novo": 1})     # dado novo: chamada paga de verdade (o cache não conta no teto)
    assert any("teto mensal" in a for a in gateway.alerts())


def test_sombra_registra_sem_decidir_e_recusa_quando_ocupada(engine):
    registro = Store()
    post = lambda url, headers, body, timeout: {"choices": [{"message": {"content": json.dumps(
        {"summary": "sombra de teste", "signal": "BUY"})}}], "usage": {"prompt_tokens": 50, "completion_tokens": 10}}
    sombra = Sombra(load_agents(ROOT / "config"), ROOT / "config/models.yaml", "http://teste", "modelo-local",
                    ":memory:", registro, post=post)
    pipeline, broker, _ = build(engine, registro, sombra=sombra)
    meeting = pipeline.run(ctx(broker, UP))
    import threading
    for t in threading.enumerate():
        if t.name == "sombra":
            t.join(10)
    assert meeting["decision"]["action"] == "WAIT" and not broker.fills   # a sombra disse BUY; nada foi feito
    linhas = [r for r in registro.db.execute("SELECT payload FROM audit WHERE event='sombra'")]
    item = json.loads(linhas[-1][0])
    assert item["situacao"] == "concluida" and item["sinal_magnus_sombra"] == "BUY" and item["validas"] == 4
    assert item["decisao_oficial"] == "WAIT"
    sombra._ocupada.acquire()
    sombra._ocupada.acquire()
    assert sombra.submeter(meeting, HIERARCHY) is None
    item = json.loads(registro.db.execute("SELECT payload FROM audit WHERE event='sombra'")[-1][0])
    assert item["situacao"] == "ignorada"


def test_fonte_publica_reconecta_em_falha_rapida_e_nao_repete_falha_lenta():
    import urllib.error
    from palacio.data.fontes import SourceMonitor
    chamadas = []

    def instavel(url):
        chamadas.append(url)
        if len(chamadas) < 3:
            raise urllib.error.URLError("conexão recusada")
        return b"ok"
    m = SourceMonitor(instavel)
    m._sleep = lambda s: None
    assert m.get("https://api.alternative.me/fng/") == b"ok" and len(chamadas) == 3
    # falha permanente (404) não é repetida
    chamadas.clear()
    def nao_existe(url):
        chamadas.append(url)
        raise urllib.error.HTTPError(url, 404, "nao", {}, None)
    m = SourceMonitor(nao_existe)
    m._sleep = lambda s: None
    with pytest.raises(urllib.error.HTTPError):
        m.get("https://api.alternative.me/fng/")
    assert len(chamadas) == 1
    # falha lenta (prazo) não é repetida
    relogio = iter([0.0, 9.0])
    m = SourceMonitor(lambda u: (_ for _ in ()).throw(urllib.error.URLError("lento")), perf=lambda: next(relogio))
    m._sleep = lambda s: None
    with pytest.raises(urllib.error.URLError):
        m.get("https://api.alternative.me/fng/")


def test_ia_repete_uma_vez_so_falhas_sem_cobranca(monkeypatch):
    import io
    import urllib.error
    import urllib.request
    from palacio.ai import providers
    respostas = [urllib.error.HTTPError("u", 529, "sobrecarga", {}, None), io.BytesIO(b'{"ok": 1}')]

    class R:
        def __init__(self, b): self.b = b
        def __enter__(self): return self.b
        def __exit__(self, *a): return False

    def abrir(req, timeout):
        r = respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return R(r)
    monkeypatch.setattr(urllib.request, "urlopen", abrir)
    assert providers.http_post("http://x", {}, {}, 5, sleep=lambda s: None) == {"ok": 1}
    respostas[:] = [urllib.error.HTTPError("u", 400, "ruim", {}, None)]
    with pytest.raises(AIError, match="HTTP 400"):
        providers.http_post("http://x", {}, {}, 5, sleep=lambda s: None)
