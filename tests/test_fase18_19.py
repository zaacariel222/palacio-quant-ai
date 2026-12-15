"""Fases 18–19: alertas ativos × históricos, consumo efetivo da IA, auditoria das chamadas, oportunidades perdidas
(sem informação futura), ROI e comandos de consulta do Telegram."""
import json
import re
from datetime import datetime, timedelta, timezone

import pytest

pytest.importorskip("fastapi")

from palacio import desempenho_ia as d  # noqa: E402
from palacio.telegram_bot import Bot, Telegram  # noqa: E402
from test_fase16_telegram import TOKEN, FakeTG, msg, DONO  # noqa: E402
from test_service_api import make  # noqa: E402

AGORA = datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def svc(tmp_path):
    s = make(tmp_path)
    s.run_once()
    return s


def _vinculado(svc, agora):
    fake = FakeTG()
    bot = Bot(svc, Telegram(TOKEN, post=fake), env={}, clock=lambda: agora[0])
    bot._put("vinculo", {"chat_id": DONO, "usuario": "dono", "user_id": "u1", "em": agora[0].isoformat()})
    bot._base_cursores()
    return bot, fake


def _snap_com(svc, monkeypatch, **estados):
    original = svc.office.snapshot

    def snap():
        out = []
        for a in original():
            if a["name"] in estados:
                a = {**a, **estados[a["name"]]}
            out.append(a)
        return out
    monkeypatch.setattr(svc.office, "snapshot", snap)


def test_falha_recuperada_nao_e_alerta_ativo(svc, monkeypatch):
    from palacio.painel_operacional import operational_health
    _snap_com(svc, monkeypatch,
              MAGNUS={"status": "idle", "last_error": "falha de IA: teto de saída", "last_error_at": "2026-12-15T05:00:32Z",
                      "last_analysis_at": "2026-12-15T06:00:20Z"},
              PULSE={"status": "error", "last_error": "pausa automática", "last_error_at": "2026-12-15T06:00:22Z"})
    f = operational_health(svc, {}, AGORA)["falhas"]
    ativos = [a["agente"] for a in f["agentes"]]
    assert "PULSE" in ativos and "MAGNUS" not in ativos   # (sem chave no teste, os outros de IA estão desconectados de fato)
    assert [a["agente"] for a in f["agentes_recuperados"]] == ["MAGNUS"]
    from palacio.central import central
    c = central(svc, {}, AGORA)
    chaves = {a["chave"]: a for a in c["alertas_detalhados"]}
    assert "agente:PULSE" in chaves and "agente:MAGNUS" not in chaves
    assert chaves["agente:PULSE"]["ciclo"] == "2026-12-15T06:00Z" and chaves["agente:PULSE"]["gravidade"] == "media"
    assert not any("MAGNUS" in t for t in c["alertas"])


def test_fonte_com_alternativas_tem_gravidade_baixa():
    from palacio.central import alertas_estruturados
    op = {"falhas": {"agentes": [], "fontes": [{"fonte": "CoinDesk RSS", "agente": "ORACLE", "estado": "indisponivel",
                                               "ultimo_erro": "HTTP Error 429", "ultima_falha": "2026-12-15T12:00:07+00:00"}]},
          "fontes": {"detalhe": [{"fonte": "Decrypt RSS", "agente": "ORACLE", "estado": "conectada"}]},
          "disponibilidade": {"status": "ok"}, "ultima_reuniao": None}
    a = alertas_estruturados(op, ["IA: US$ 0.4100 de US$ 0.50 do teto diário"], None)
    fonte = next(x for x in a if x["chave"] == "fonte:CoinDesk RSS")
    assert fonte["gravidade"] == "baixa" and "1 outra(s) fonte(s)" in fonte["texto"]
    b = alertas_estruturados(op, ["IA: US$ 0.4300 de US$ 0.50 do teto diário"], None)
    assert [x["chave"] for x in a if x["origem"] == "IA"] == [x["chave"] for x in b if x["origem"] == "IA"]


def test_alerta_abre_uma_vez_com_brt_e_recupera_uma_vez(svc):
    agora = [AGORA]
    bot, fake = _vinculado(svc, agora)
    falha = {"chave": "agente:PULSE", "gravidade": "media", "origem": "agente PULSE", "estado": "error",
             "texto": "agente PULSE: pausa automática", "desde": "2026-12-15T06:00:22Z", "ciclo": "2026-12-15T06:00Z"}
    c1 = {"alertas_detalhados": [falha], "falhas_recuperadas": []}
    for h in range(3):                               # no vínculo: um resumo; depois, continua ativa: nada novo
        agora[0] = AGORA + timedelta(hours=h)
        bot._alertas(c1, agora[0])
    textos = [r[0] for r in svc.store.db.execute("SELECT texto FROM telegram_saida ORDER BY criada_em")]
    assert len(textos) == 1 and "Falhas ATIVAS" in textos[0] and "15/12 03:00 BRT" in textos[0] and "Gravidade: media" in textos[0]
    c2 = {"alertas_detalhados": [], "falhas_recuperadas": [{"agente": "PULSE", "recuperado_em": "2026-12-15T11:00:05Z"}]}
    for h in (3, 4):
        agora[0] = AGORA + timedelta(hours=h)
        bot._alertas(c2, agora[0])
    textos = [r[0] for r in svc.store.db.execute("SELECT texto FROM telegram_saida ORDER BY criada_em")]
    assert len(textos) == 2 and textos[1].startswith("✅ Recuperado — agente PULSE") and "08:00 BRT" in textos[1]
    agora[0] = AGORA + timedelta(hours=5)
    bot._alertas({**c1, "alertas_detalhados": [{**falha, "desde": "2026-12-15T16:00:00Z"}]}, agora[0])
    ultimo = svc.store.db.execute("SELECT texto FROM telegram_saida ORDER BY criada_em DESC LIMIT 1")[0][0]
    assert ultimo.startswith("⚠️ [MEDIA] Falha ativa — agente PULSE") and "13:00 BRT" in ultimo   # nova ocorrência


def test_migracao_corrige_alertas_historicos_enviados_no_vinculo(svc):
    agora = [AGORA]
    bot, fake = _vinculado(svc, agora)
    bot._put("alertas_ativos", None)
    bot._put("alertas", ["agente MAGNUS: falha de IA: claude: teto de saída atingido antes da resposta",
                         "fonte CoinDesk RSS: indisponivel"])
    coindesk = {"chave": "fonte:CoinDesk RSS", "gravidade": "baixa", "origem": "fonte de ORACLE",   # texto novo, mais longo
                "texto": "fonte CoinDesk RSS: indisponivel (HTTP Error 429); ORACLE segue com 6 outra(s) fonte(s)",
                "desde": None, "desde_texto": "sem nenhum sucesso nas últimas 24 h", "ciclo": None}
    bot._alertas({"alertas_detalhados": [coindesk], "falhas_recuperadas": []}, agora[0])
    textos = [r[0] for r in svc.store.db.execute("SELECT texto FROM telegram_saida")]
    assert len(textos) == 1 and "HISTÓRICAS" in textos[0] and "MAGNUS" in textos[0] and "CoinDesk" not in textos[0]
    bot._alertas({"alertas_detalhados": [coindesk], "falhas_recuperadas": []}, agora[0] + timedelta(minutes=1))
    assert svc.store.db.execute("SELECT COUNT(*) FROM telegram_saida")[0][0] == 1


def test_consumo_da_ia_mostra_percentual_efetivo(svc, monkeypatch):
    agora = [AGORA]
    bot, fake = _vinculado(svc, agora)
    monkeypatch.setattr(svc.gateway, "usage", lambda now=None: {"cost_usd": 0.3012, "calls": 48, "tokens": 1, "by_agent": {}, "day": "x"})
    monkeypatch.setattr(type(svc.gateway), "cost_ceiling", property(lambda self: 0.5))
    bot.verificar()
    texto = svc.store.db.execute("SELECT texto FROM telegram_saida WHERE chave LIKE 'ia:%'")[0][0]
    assert "60,24% do teto diário de US$ 0,50" in texto and "marco de 50% atingido" in texto


def test_auditoria_deriva_entrada_e_saida_pelo_custo(svc):
    db = svc.store.db
    for at, status, tokens, custo in (("2026-12-15T05:00:16", "formato_invalido", 4058, 0.013716),
                                      ("2026-12-15T06:00:11", "ok", 4194, 0.01076)):
        db.execute("INSERT INTO ai_calls(at, day, agent, provider, model, tokens, cost_usd, latency_ms, status) "
                   "VALUES (?,?,?,?,?,?,?,?,?)", (at, at[:10], "CHALLENGER", "claude", "claude-sonnet-5-5", tokens, custo, 3000, status))
    r = d.auditoria_ia(svc, None, AGORA)
    ch = r["por_agente"]["CHALLENGER"]
    assert r["validas"] == 1 and r["truncadas_ou_invalidas"] == 1 and r["custo_desperdicado_usd"] == pytest.approx(0.013716)
    assert abs(ch["tokens_saida"] - (700 + 297)) <= 2 and ch["tokens_entrada"] + ch["tokens_saida"] == 4058 + 4194   # 05:00 parou no teto de 700
    assert r["tokens_origem"] == {"medido": 0, "derivado_do_custo": 2}


def _candles(db, symbol, inicio, precos):
    db.migrate(("CREATE TABLE IF NOT EXISTS candles(symbol TEXT, interval TEXT, open_time BIGINT, open DOUBLE PRECISION, "
                "high DOUBLE PRECISION, low DOUBLE PRECISION, close DOUBLE PRECISION, volume DOUBLE PRECISION, "
                "source TEXT, fetched_at TEXT, PRIMARY KEY(symbol, interval, open_time))",))
    t0 = int(inicio.timestamp() * 1000)
    for i, p in enumerate(precos):
        db.execute("INSERT INTO candles VALUES (?,?,?,?,?,?,?,?,?,?)", (symbol, "1h", t0 + i * 3_600_000, p, p, p, p, 1.0, "t", "t"))


def test_oportunidade_pre_registrada_sem_informacao_futura(svc):
    db = svc.store.db
    # candles abrem 06:00 … ; a reunião das 10:00 só conhece o candle que abriu às 09:00 (fechou às 10:00)
    _candles(db, "TESTUSDT", datetime(2026, 12, 15, 6, tzinfo=timezone.utc), [100, 101, 102, 103, 999, 104, 105, 106, 107, 110])
    reports = [{"agent": f"A{i}", "status": "ok", "signal": "BUY"} for i in range(3)] + [{"agent": "B", "status": "ok", "signal": "SELL"}]
    svc.store.log("meeting", {"id": "m-op", "at": "2026-12-15T10:00:30+00:00", "symbol": "TESTUSDT", "interval": "1h",
                              "reports": reports, "decision": {"action": "WAIT", "rationale": "sem vantagem sobre os custos"},
                              "tipo_wait": "decisao_do_conselho", "risk_approved": None, "fill": None})
    assert d.registrar_oportunidades(svc, datetime(2026, 12, 15, 10, 5, tzinfo=timezone.utc)) == 2
    linha = db.execute("SELECT preco_entrada, direcao, retroativo FROM oportunidades WHERE horizonte_h=4")[0]
    assert linha == (103.0, "BUY", 0)                       # 999 (candle ainda aberto às 10:00) nunca foi lido
    assert d.avaliar_oportunidades(svc, datetime(2026, 12, 15, 13, 59, tzinfo=timezone.utc)) == 0   # antes do horizonte
    assert d.avaliar_oportunidades(svc, datetime(2026, 12, 15, 14, 1, tzinfo=timezone.utc)) == 1
    av = db.execute("SELECT preco_saida, retorno_liquido_pct, veredito FROM oportunidades WHERE horizonte_h=4")[0]
    assert av[0] == 106.0 and av[1] == pytest.approx((106 / 103 - 1) * 100 - 0.30, abs=1e-3)   # candle que fecha às 14:00 and av[2] == "oportunidade perdida"
    r = d.resumo_oportunidades(svc)
    assert r["registradas"] == 2 and r["por_horizonte"]["4h"]["pre_registradas_avaliadas"] == 1


def test_roi_incremental_com_custo_negativo_sem_operacoes(svc, tmp_path):
    pasta = tmp_path / "est" / "comparacao"
    pasta.mkdir(parents=True)
    (pasta / "2026-12-15.json").write_text(json.dumps({"ranking": [
        {"carteira": "regras_sem_ia", "patrimonio": 10000.0, "resultado_liquido_pct": 0.0},
        {"carteira": "comprar_e_manter_100", "patrimonio": 9800.0, "resultado_liquido_pct": -2.0},
        {"carteira": "caixa", "patrimonio": 10000.0, "resultado_liquido_pct": 0.0}]}), "utf-8")
    svc.store.db.execute("INSERT INTO ai_calls(at, day, agent, provider, model, tokens, cost_usd, latency_ms, status) "
                         "VALUES ('2026-12-15T06:00:00','2026-12-15','MAGNUS','claude','claude-sonnet-5-5',3000,0.25,1,'ok')")
    r = d.roi_ia(svc, {"PALACIO_ESTRATEGIAS_DIR": str(tmp_path / "est")}, AGORA)
    assert set(r["carteiras"]) >= {"conselho_com_ia", "conselho_sem_ia", "comprar_e_manter", "caixa"}
    inc = r["incremental"]
    assert inc["custo_ia"] == 0.25 and inc["incremental_liquido"] == pytest.approx(inc["resultado_com_ia"] - inc["resultado_sem_ia"] - 0.25)
    assert r["limites_mantidos"] == {"diario_usd": svc.gateway.cost_ceiling, "mensal_usd": svc.gateway.monthly_ceiling}


def test_novos_comandos_respondem_so_ao_dono(svc):
    agora = [datetime.now(timezone.utc)]
    bot, fake = _vinculado(svc, agora)
    for i, cmd in enumerate(("/desempenho", "/oportunidades", "/decisoes", "/memoria", "/eficiencia", "/roi", "/diagnostico"), 100):
        fake.updates.append(msg(DONO, cmd, i))
    fake.updates.append(msg(222, "/roi", 200))
    bot.ciclo(timeout=0)
    respostas = [t for c, t in fake.enviadas if c == DONO]
    assert len(respostas) == 7 and not any("indisponível agora" in t for t in respostas), respostas
    assert all(c == DONO for c, _ in fake.enviadas)
    assert len(max(respostas, key=len)) <= 4000


def test_429_repetido_espera_cada_vez_mais():
    from palacio.data.intelligence import Intelligence
    relogio = [1_797_300_000.0]
    chamadas = []

    def get(url):
        chamadas.append(relogio[0])
        raise OSError("HTTP Error 429: Too Many Requests")
    intel = Intelligence(get=get, ttl=1800, clock=lambda: relogio[0])
    for _ in range(200):                     # 200 × 5 min = 16,7 h
        intel.news()
        relogio[0] += 300
    from palacio.data.intelligence import NEWS_FEEDS
    porfonte = len(chamadas) / len(NEWS_FEEDS)
    assert porfonte < 8                       # sem a espera crescente seriam ~33 consultas por fonte


def test_sinal_isolado_vira_hipotese_minoritaria(svc):
    db = svc.store.db
    _candles(db, "SOLOUSDT", datetime(2026, 12, 15, 6, tzinfo=timezone.utc), [50, 50, 50, 50, 49, 48, 47, 46, 45, 44])
    svc.store.log("meeting", {"id": "m-solo", "at": "2026-12-15T10:00:30+00:00", "symbol": "SOLOUSDT", "interval": "1h",
                              "reports": [{"agent": "TREND", "status": "ok", "signal": "SELL"},
                                          {"agent": "VISION", "status": "ok", "signal": "WAIT"}],
                              "decision": {"action": "WAIT", "rationale": "x"}, "tipo_wait": "decisao_do_conselho",
                              "risk_approved": None, "fill": None})
    d.registrar_oportunidades(svc, datetime(2026, 12, 15, 10, 5, tzinfo=timezone.utc))
    votos = json.loads(db.execute("SELECT votos FROM oportunidades WHERE meeting_id='m-solo' AND horizonte_h=4")[0][0])
    assert votos == {"BUY": [], "SELL": ["TREND"], "minoritaria": True}
    d.avaliar_oportunidades(svc, datetime(2026, 12, 15, 14, 5, tzinfo=timezone.utc))
    assert db.execute("SELECT veredito FROM oportunidades WHERE meeting_id='m-solo' AND horizonte_h=4")[0][0] == \
        "queda confirmada: ficar fora acertou"
