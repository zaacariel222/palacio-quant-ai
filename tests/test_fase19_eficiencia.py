"""Fase 19 (complemento): memória por cenário, deduplicação, cache de análise válida, medida completo × compacto,
fontes oficiais gratuitas, 429 sem insistência e pontuação de confiabilidade."""
import json
import urllib.error

import pytest

from palacio.store import Store
from test_fase09 import ENV, build


def _resposta(contador):
    def post(url, headers, body, timeout):
        contador.append(body)
        return {"content": [{"type": "text", "text": json.dumps({"summary": "Sem novidade relevante.", "signal": "WAIT",
                                                                 "objections": [], "uncertainties": []})}],
                "stop_reason": "end_turn", "usage": {"input_tokens": 900, "output_tokens": 60}}
    return post


def test_cache_reaproveita_resposta_valida_so_com_os_mesmos_dados(engine):
    store, chamadas = Store(), []
    _, _, g = build(engine, store, _resposta(chamadas), ENV, monthly=20.0)
    noticia = {"title": "Bitcoin ETF flows", "source": "Decrypt", "idade_min": 30}
    g.ask("ORACLE", "s", {"symbol": "BTCUSDT", "items": [noticia]})
    r = g.ask("ORACLE", "s", {"symbol": "BTCUSDT", "items": [{**noticia, "idade_min": 95}]})   # só envelheceu
    assert len(chamadas) == 1 and r._model.endswith("(cache)")
    uso = store.db.execute("SELECT agent, custo_evitado_usd FROM ai_cache_usos")
    assert uso[0][0] == "ORACLE" and uso[0][1] > 0
    g.ask("ORACLE", "s", {"symbol": "BTCUSDT", "items": [{**noticia, "title": "SEC approves ETF"}]})   # dado novo
    assert len(chamadas) == 2
    assert store.db.execute("SELECT COUNT(*) FROM ai_calls WHERE status='ok'")[0][0] == 2   # cache não vira chamada


def test_cache_desligado_e_falha_nunca_entra_no_cache(engine):
    store, chamadas = Store(), []
    _, _, g = build(engine, store, _resposta(chamadas), ENV, monthly=20.0)
    g.limits["cache_ttl_seconds"] = 0
    g.ask("PULSE", "s", {"symbol": "BTCUSDT", "items": [1]})
    g.ask("PULSE", "s", {"symbol": "BTCUSDT", "items": [1]})
    assert len(chamadas) == 2


def test_memoria_do_cenario_sem_repeticao_e_medida_do_contexto(engine):
    store, chamadas = Store(), []
    _, _, g = build(engine, store, _resposta(chamadas), ENV, monthly=20.0)
    for h in range(6):
        store.remember("ORACLE", f"ETHUSDT 2026-12-15 0{h}:00: sem notícia relevante")
    store.remember("ORACLE", "BTCUSDT 2026-12-15 06:00: ETF com entrada forte")
    for h in range(7, 9):
        store.remember("ORACLE", f"ETHUSDT 2026-12-15 0{h}:00: sem notícia relevante")
    mem = g._memoria("ORACLE", {"symbol": "BTCUSDT"})
    assert mem[0].startswith("BTCUSDT") and "ETF" in mem[0]                  # mesmo ativo primeiro
    assert sum("sem notícia relevante" in m for m in mem) == 1 and "(repetida 8x)" in mem[1]
    g.ask("ORACLE", "s", {"symbol": "BTCUSDT", "items": ["a", "a", "b"], "objections": []})
    det = store.db.execute("SELECT ctx_chars_completo, ctx_chars_compacto FROM ai_calls_detalhe")[0]
    assert det[0] > det[1] > 0
    enviado = json.loads(chamadas[0])["messages"][0]["content"] if isinstance(chamadas[0], str) else chamadas[0]["messages"][0]["content"]
    assert '"items":["a","b"]' in enviado and '"objections"' not in enviado


def test_binance_oficial_e_429_respeita_o_provedor():
    from palacio.data.fontes import SourceMonitor, transient
    from palacio.data.intelligence import Intelligence, parse_binance
    body = json.dumps({"data": {"catalogs": [{"articles": [
        {"title": "Binance Will Delist ABC", "code": "0123456789abcdef0123456789abcdef", "releaseDate": 1797300000000},
        {"title": "sem código", "code": "../x", "releaseDate": 1797300000000}]}]}}).encode()
    itens = parse_binance(body, "Binance deslistagens")
    assert len(itens) == 1 and itens[0]["url"].endswith("/0123456789abcdef0123456789abcdef")
    assert itens[0]["category"] == "corretora"
    erro = urllib.error.HTTPError("u", 429, "Too Many Requests", {"Retry-After": "7200"}, None)
    assert not transient(erro)                                   # não repete na hora
    tentativas = []

    def get(url):
        tentativas.append(url)
        raise erro
    mon = SourceMonitor(get)
    mon._sleep = lambda s: None
    with pytest.raises(urllib.error.HTTPError):
        mon.get("https://www.coindesk.com/arc/outboundfeeds/rss/")
    assert len(tentativas) == 1
    relogio = [1_797_300_000.0]
    intel = Intelligence(get=get, ttl=1800, clock=lambda: relogio[0])
    intel.news()
    n = len(tentativas)
    relogio[0] += 3600                                           # 1 h depois: o provedor pediu 2 h
    intel.news()
    assert len(tentativas) == n
    assert intel.proxima_tentativa["rss:CoinDesk"] == pytest.approx(1_797_300_000.0 + 7200)


def test_pontuacao_de_fontes_e_impacto_das_noticias(tmp_path):
    from test_service_api import make
    from palacio import desempenho_ia as d
    svc = make(tmp_path)
    svc.store.log("meeting", {"id": "m1", "at": "2099-01-01T10:00:00+00:00", "symbol": "BTCUSDT", "reports": [
        {"agent": "ORACLE", "status": "ok", "mode": "ia", "signal": "WAIT", "summary": "ETF approval headline from SEC"},
        {"agent": "MAGNUS", "status": "ok", "mode": "ia", "signal": "WAIT", "summary": "ORACLE sem sinal"}],
        "decision": {"action": "WAIT", "rationale": "x"},
        "noticias_contexto": {"n": 2, "oficiais": 1, "titulos": ["SEC approval for bitcoin ETF"],
                              "por_fonte": {"SEC": {"itens": 1, "corroboradas": 0, "mais_nova_min": 50},
                                            "Decrypt": {"itens": 1, "corroboradas": 1, "mais_nova_min": 20}}}})
    i = d.impacto_noticias(svc, "2098-01-01T00:00:00+00:00")
    assert i["reunioes_com_oracle_ia"] == 1 and i["oracle_citou_noticia_pct"] == 100.0
    assert i["magnus_mencionou_oracle_ou_noticia_pct"] == 100.0
    f = d.confiabilidade_fontes(svc)
    nomes = [x["fonte"] for x in f]
    assert {"SEC", "CFTC", "Binance listagens", "CoinDesk"} <= set(nomes)
    assert all(0 <= x["pontuacao"] <= 100 for x in f)
