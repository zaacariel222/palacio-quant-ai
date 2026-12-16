"""Fase 24: Central de Rentabilidade — acompanhamento prospectivo lido do servidor, sem valor inventado."""
from datetime import datetime, timedelta, timezone

import pytest

from palacio.prospectivo import CUSTO_LADO, INICIO, prospectivo
from test_service_api import make


@pytest.fixture
def svc(tmp_path):
    return make(tmp_path)


def _candle(svc, simbolo, preco):
    svc.store.db.execute("CREATE TABLE IF NOT EXISTS candles(symbol TEXT, interval TEXT, open_time BIGINT, "
                         "open DOUBLE PRECISION, high DOUBLE PRECISION, low DOUBLE PRECISION, close DOUBLE PRECISION, "
                         "volume DOUBLE PRECISION, source TEXT, fetched_at TEXT, PRIMARY KEY(symbol, interval, open_time))")
    svc.store.db.execute("INSERT INTO candles VALUES (?,?,?,?,?,?,?,?,?,?)",
                         (simbolo, "1h", int(INICIO.timestamp() * 1000), preco, preco, preco, preco, 1.0, "teste", "x"))


def test_antes_do_inicio_nao_mostra_resultado(svc):
    r = prospectivo(svc, INICIO - timedelta(hours=2))
    assert r["protocolo"]["situacao"] == "aguardando o início"
    assert r["oficial"]["retorno_pct"] is None and r["referencias"]["comprar_manter_50_50"]["retorno_pct"] is None
    assert r["dinheiro_real"] is False


def test_durante_a_janela_le_curva_referencias_e_nao_conclui(svc):
    svc.store.log("equity", {"at": (INICIO - timedelta(hours=1)).isoformat(), "equity": "10000"})
    svc.store.log("equity", {"at": (INICIO + timedelta(days=1)).isoformat(), "equity": "9500"})
    _candle(svc, "BTCUSDT", 40000.0)
    _candle(svc, "ETHUSDT", 2000.0)
    svc.store.put("marks", {"BTCUSDT": "44000", "ETHUSDT": "2000"})
    agora = INICIO + timedelta(days=2, hours=3)
    r = prospectivo(svc, agora)
    assert r["protocolo"]["situacao"].startswith("em andamento: dia 3 de 30")
    assert r["oficial"]["patrimonio_inicial"] == 10000.0
    assert r["oficial"]["drawdown_max_pct"] == pytest.approx(-5.0)
    esperado = ((1.10 + 1.0) / 2 * (1 - CUSTO_LADO) ** 2 - 1) * 100
    assert r["referencias"]["comprar_manter_50_50"]["retorno_pct"] == pytest.approx(esperado, abs=1e-3)
    assert r["tecnico"]["reunioes_esperadas"] == (2 * 24 + 3 + 1) * 2       # inclui a reunião da hora corrente
    assert "sem conclusão" in r["veredito"]
    assert r["criterios"][0]["progresso"].startswith("2.1/30 dias · 0/20")


def test_janela_completa_pede_avaliacao_final(svc):
    r = prospectivo(svc, INICIO + timedelta(days=31))
    assert "aguardando a avaliação final" in r["protocolo"]["situacao"]
    assert r["protocolo"]["dias_decorridos"] == 30.0
    assert r["tecnico"]["reunioes_esperadas"] == 30 * 24 * 2


def test_central_inclui_o_bloco(svc):
    pytest.importorskip("fastapi")
    from palacio.central import central
    c = central(svc, {}, INICIO + timedelta(hours=5))
    assert "protocolo" in c["prospectivo"] and c["prospectivo"]["dinheiro_real"] is False
