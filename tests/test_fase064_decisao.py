"""Fase 06.4 — decisão e risco: motivo de cada WAIT, dados insuficientes x posição aberta, prazos e fontes secundárias.
Somente simulação: a IA é simulada no teste (nenhuma chamada de rede ou paga)."""
import threading
import time
from decimal import Decimal as D

import pytest

from conftest import NOW, order, quote
from palacio.data.binance import Candle
from palacio.data.intelligence import Intelligence
from palacio.orchestrator import pipeline as pl
from palacio.orchestrator.analysts import Context
from palacio.store import Store
from test_pipeline import ENV, answer, build, by_agent

H = 3_600_000


def serie(start, step, gap=()):
    out = []
    for i in range(150):
        if i in gap:
            continue
        close = start + i * step
        out.append(Candle(open_time=i * H, open=close - .05, high=close + .5, low=close - .5, close=close, volume=10 + i))
    return out


def ctx(broker, candles, price):
    return Context(symbol="BTCUSDT", interval="1h", candles=candles, quotes=quote(price), source="teste",
                   now=NOW, portfolio=broker.portfolio, limits=broker._engine.limits)


def test_dados_insuficientes_bloqueiam_a_entrada_com_motivo(engine):
    store = Store()
    pipeline, broker, _ = build(engine, store, lambda *a: answer("BUY"), env=ENV)   # IA (simulada) pede compra
    meeting = pipeline.run(ctx(broker, serie(100, .1, gap=(120, 121)), "114.9"))
    assert by_agent(meeting)["SENTINEL"]["objections"]
    assert meeting["decision"]["action"] == "WAIT" and not broker.fills and meeting["fill"] is None
    assert meeting["motivo_wait"].startswith("WAIT: entrada bloqueada por dados insuficientes")
    assert "lacunas" in meeting["motivo_wait"]


def test_posicao_aberta_continua_protegida_com_dados_insuficientes(engine):
    store = Store()
    pipeline, broker, _ = build(engine, store, lambda *a: answer("SELL"), env=ENV)
    assert broker.execute(order(qty="5", price="100"), quote("100"), NOW)[1]       # posição simulada já aberta
    meeting = pipeline.run(ctx(broker, serie(110, -.07, gap=(120, 121)), "99.6"))
    assert by_agent(meeting)["SENTINEL"]["objections"]                              # mesmos dados insuficientes
    assert meeting["decision"]["action"] == "CLOSE" and meeting["risk_approved"] and meeting["fill"]
    assert not broker.portfolio.positions                                             # a saída não foi travada
    assert meeting["motivo_wait"] is None


def test_stop_loss_independe_do_ciclo_de_analise(engine):
    from datetime import timedelta
    pipeline, broker, _ = build(engine, Store())
    assert broker.execute(order(qty="5", price="100"), quote("100"), NOW)[1]
    later = NOW + timedelta(seconds=10)
    (kind, result, fill), = broker.protect(quote("90", at=later, vol=None), later)    # sem reunião, sem SENTINEL
    assert kind == "stop_loss" and result.approved and fill


@pytest.mark.parametrize("resposta,motivo", [
    ("SELL", "WAIT: pedido de venda sem posição aberta"),
    ("WAIT", "resposta de teste"),                               # WAIT do próprio MAGNUS: o motivo é o dele
])
def test_todo_wait_tem_motivo(engine, resposta, motivo):
    pipeline, broker, _ = build(engine, Store(), lambda *a: answer(resposta), env=ENV)
    meeting = pipeline.run(ctx(broker, serie(100, .1), "114.9"))
    assert meeting["decision"]["action"] == "WAIT" and meeting["motivo_wait"].startswith(motivo)


def test_sem_ia_o_wait_diz_que_o_magnus_esta_desconectado(engine):
    pipeline, broker, _ = build(engine, Store())
    meeting = pipeline.run(ctx(broker, serie(100, .1), "114.9"))
    assert meeting["motivo_wait"].startswith("WAIT: MAGNUS sem decisão válida (desconectado)")


def test_agente_travado_nao_trava_o_ciclo(engine, monkeypatch):
    liberar = threading.Event()

    def volume(ctx):  # mesmo nome do agente real; fica preso até o fim do teste
        liberar.wait(10)
        raise RuntimeError("não deveria ser usado")
    monkeypatch.setattr(pl, "ANALYSTS", tuple(volume if f.__name__ == "volume" else f for f in pl.ANALYSTS))
    pipeline, broker, _ = build(engine, Store(), fallback=True)
    pipeline.agent_timeout_s = 0.5
    t0 = time.monotonic()
    try:
        meeting = pipeline.run(ctx(broker, serie(100, .1), "114.9"))
    finally:
        liberar.set()
    assert time.monotonic() - t0 < 5
    reports = by_agent(meeting)
    assert reports["VOLUME"]["status"] == "erro" and "prazo" in reports["VOLUME"]["summary"]
    assert len(meeting["reports"]) == 24
    assert reports["TREND"]["status"] == "ok" and reports["SENTINEL"]["status"] == "ok"   # tarefas independentes seguiram


def test_fonte_secundaria_lenta_nao_trava_as_outras():
    intel = Intelligence(get=lambda url: b"{}")
    liberar = threading.Event()
    intel.news = lambda: (liberar.wait(10), ["nunca"])[1]
    intel.social = lambda: [{"title": "post", "url": "https://x"}]
    intel.onchain = lambda: {"taxa": 3}
    intel.macro = lambda: None
    t0 = time.monotonic()
    try:
        got = intel.gather(deadline_s=0.5)
    finally:
        liberar.set()
    assert time.monotonic() - t0 < 2
    assert got["news"] == [] and got["social"] and got["onchain"] == {"taxa": 3}
    assert "prazo:news" in intel.errors


def test_lock_por_fonte_nao_serializa_fontes_diferentes():
    intel = Intelligence(get=lambda url: b"{}")
    dentro, sair = threading.Event(), threading.Event()

    def lenta():
        dentro.set()
        sair.wait(5)
        return 1
    th = threading.Thread(target=lambda: intel._cached("lenta", lenta))
    th.start()
    assert dentro.wait(2)
    t0 = time.monotonic()
    assert intel._cached("rapida", lambda: 2) == 2          # não espera a lenta terminar
    assert time.monotonic() - t0 < 1
    sair.set()
    th.join()
