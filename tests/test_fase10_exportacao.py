"""Fase 10: exportação de sinais para pesquisa (reprodutível, sem dados pessoais, resultados só de candles fechados)."""
from research.fase10.exportar_sinais import CAMPOS, HORA_MS, linhas, para_jsonl, sanitizar

T0 = 1_797_000_000_000 // HORA_MS * HORA_MS


def _reuniao(sinal="SELL"):
    return {"id": "m1", "cycle_id": "c1", "symbol": "BTCUSDT", "interval": "1h",
            "at": __import__("datetime").datetime.fromtimestamp((T0 + 5000) / 1000, __import__("datetime").timezone.utc).isoformat(),
            "decision": {"action": "WAIT", "rationale": "MAGNUS sem decisão"}, "risk_reasons": [], "risk_approved": None,
            "fill": None, "ai_cost_usd": 0.0, "tipo_wait": "falha_tecnica", "evento": None,
            "versoes": {"codigo": "abc123", "agentes": {"TREND": "f00"}},
            "reports": [{"agent": "TREND", "signal": sinal, "status": "ok", "mode": "calculo", "model": None,
                         "summary": "SMA10<SMA30; contato fulano@exemplo.com id 123e4567-e89b-12d3-a456-426614174000",
                         "objections": [], "uncertainties": []}]}


def _candles(n_depois=30):
    # 120 h antes em alta lenta, depois queda de 1% por hora
    c = {T0 - (120 - i) * HORA_MS: 100 + i * 0.1 for i in range(121)}
    ref = c[T0 - HORA_MS]
    for h in range(n_depois):
        c[T0 + h * HORA_MS] = ref * (0.99 ** (h + 1))
    return c


def test_linha_completa_sem_dados_pessoais_e_com_resultados():
    rows = linhas([_reuniao()], {"BTCUSDT": _candles()}, {"TREND": 7}, T0 + 40 * HORA_MS)
    r = rows[0]
    assert list(r) == CAMPOS and r["agent_id"] == "07_trend" and r["versao_agente"] == "f00"
    assert "@" not in r["justificativa"] and "123e4567" not in r["justificativa"]
    assert r["regime_tendencia"] == "alta" and r["retorno_1h_pct"] < 0 and r["acerto_direcao_24h"] is True
    assert r["retorno_liquido_24h_pct"] == round(-r["retorno_24h_pct"] - 0.30, 4)
    assert r["confianca"] is None


def test_resultado_futuro_so_com_candle_fechado_e_wait_sem_acerto():
    rows = linhas([_reuniao("WAIT")], {"BTCUSDT": _candles()}, {"TREND": 7}, T0 + 2 * HORA_MS)
    r = rows[0]
    assert r["retorno_1h_pct"] is not None and r["retorno_4h_pct"] is None and r["retorno_24h_pct"] is None
    assert r["acerto_direcao_1h"] is None and r["retorno_liquido_24h_pct"] is None


def test_reprodutivel_mesmos_bytes():
    a = para_jsonl(linhas([_reuniao()], {"BTCUSDT": _candles()}, {"TREND": 7}, T0 + 40 * HORA_MS))
    b = para_jsonl(linhas([_reuniao()], {"BTCUSDT": _candles()}, {"TREND": 7}, T0 + 40 * HORA_MS))
    assert a == b


def test_sanitizar_remove_tokens_chaves_e_ip():
    t = sanitizar("Bearer abc.def eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abc 10.0.0.1 " + "a" * 64)
    assert "eyJ" not in t and "10.0.0.1" not in t and "a" * 64 not in t and "abc.def" not in t


def test_formato_grok_um_arquivo_por_agente_ativo_intervalo_e_sinal_nulo_sem_producao():
    import json
    from research.fase10.exportar_sinais import formato_grok, linhas_de_falha
    m = _reuniao("SELL")
    m["reports"].append({"agent": "MAGNUS", "signal": "WAIT", "status": "desconectado", "summary": "sem chave"})
    rows = linhas([m], {"BTCUSDT": _candles()}, {"TREND": 7, "MAGNUS": 23}, T0 + 40 * HORA_MS)
    rows += linhas_de_falha([{"at": "2026-12-14T03:00:00+00:00", "symbol": "BTCUSDT", "interval": "1h",
                              "error": "candles atrasados"}], {"TREND": 7, "MAGNUS": 23})
    arqs = formato_grok(rows)
    assert set(arqs) == {"grok/TREND_BTCUSDT_1h.json", "grok/MAGNUS_BTCUSDT_1h.json"}
    trend = json.loads(arqs["grok/TREND_BTCUSDT_1h.json"])
    assert [s["signal"] for s in trend["signals"]] == [None, -1] or [s["signal"] for s in trend["signals"]] == [-1, None]
    assert all(s["open_time"] % HORA_MS == 0 for s in trend["signals"]) and len(trend["sha256"]) == 64
    magnus = json.loads(arqs["grok/MAGNUS_BTCUSDT_1h.json"])
    assert {s["status"] for s in magnus["signals"]} == {"desconectado", "ciclo_falhou"}
    assert all(s["signal"] is None for s in magnus["signals"])


def test_falha_de_ciclo_registra_uma_vez_por_ativo_e_hora(tmp_path):
    from test_resilience import make
    service = make(tmp_path)
    service._orchestrate = lambda ctx: (_ for _ in ()).throw(RuntimeError("queda"))
    service.run_once()
    service.store.put("last:BTCUSDT:1h", None)
    service.store.put("last:ETHUSDT:1h", None)
    service.run_once()
    falhas = service.store.events("cycle_failed_hour", 50)
    assert sorted(f["symbol"] for f in falhas) == sorted(service.symbols)


def test_monitor_traz_duracao_analises_memorias_proxima_execucao_e_motivo():
    from palacio.agents.registry import load_agents
    from palacio.events import Office
    from palacio.schemas import AgentReport, utcnow
    from palacio.store import Store
    store = Store()
    office = Office(store, load_agents("config"))
    office.agent_started("TREND", "c1", "calculando", "test")
    office.agent_finished(AgentReport(agent="TREND", summary="SMA10<SMA30", created_at=utcnow()), "c1", "test")
    office.agent_finished(AgentReport(agent="MAGNUS", summary="agente desconectado (claude: chave ausente)",
                                      status="desconectado", created_at=utcnow()), "c1", "test")
    store.remember("TREND", "a"); store.remember("TREND", "b")
    by = {a["name"]: a for a in office.snapshot()}
    t, m = by["TREND"], by["MAGNUS"]
    assert t["last_duration_ms"] is not None and t["analyses_total"] == 1 and t["memories_total"] == 2
    assert t["unavailable_reason"] is None and t["next_run_at"] > t["last_run_at"]
    assert m["analyses_total"] == 0 and m["last_duration_ms"] is None
    assert "chave ausente" in m["unavailable_reason"]
