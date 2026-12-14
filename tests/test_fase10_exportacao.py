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
