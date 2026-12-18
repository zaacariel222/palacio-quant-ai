"""24-S Missão 1: reprodução da causa das 5.424 chaves duplicadas e regressão da correção experimental (SQLite e PostgreSQL)."""
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from palacio import desempenho_ia as D
from palacio.aprimoramento.oportunidades_s import registrar_oportunidades_s
from palacio.store import Store

T0 = datetime(2026, 12, 15, 6, tzinfo=timezone.utc)
AGORA = datetime(2026, 12, 16, 12, tzinfo=timezone.utc)


class Contador:
    """Envolve o banco e conta INSERTs em oportunidades e exceções levantadas por eles."""
    def __init__(self, db):
        self.db, self.inserts, self.erros = db, 0, 0
        original = db.execute

        def execute(sql, params=()):
            if sql.lstrip().upper().startswith("INSERT INTO OPORTUNIDADES"):
                self.inserts += 1
            try:
                return original(sql, params)
            except Exception:
                if sql.lstrip().upper().startswith("INSERT INTO OPORTUNIDADES"):
                    self.erros += 1
                raise
        db.execute = execute


def _cenario(target, n_reunioes=6):
    st = Store(target)
    db = st.db
    db.migrate(("CREATE TABLE IF NOT EXISTS candles(symbol TEXT, interval TEXT, open_time BIGINT, open DOUBLE PRECISION, high DOUBLE PRECISION, "
                "low DOUBLE PRECISION, close DOUBLE PRECISION, volume DOUBLE PRECISION, source TEXT, fetched_at TEXT, PRIMARY KEY(symbol, interval, open_time))",))
    t0 = int(T0.timestamp() * 1000)
    for i in range(60):
        db.execute("INSERT INTO candles VALUES (?,?,?,?,?,?,?,?,?,?)", ("TESTUSDT", "1h", t0 + i * 3_600_000, 100 + i, 100 + i, 100 + i, 100 + i, 1.0, "t", "t"))
    for k in range(n_reunioes):
        st.log("meeting", {"id": f"m{k}", "at": f"2026-12-15T{10 + k:02d}:00:30+00:00", "symbol": "TESTUSDT", "interval": "1h",
                           "reports": [{"agent": "TREND", "status": "ok", "signal": "BUY"}],
                           "decision": {"action": "WAIT", "rationale": "x"}, "tipo_wait": "decisao_do_conselho", "risk_approved": None, "fill": None})
    return SimpleNamespace(store=st)


def _linhas(svc):
    return svc.store.db.execute("SELECT meeting_id, horizonte_h, origem, direcao, hipotese, entrada_ms FROM oportunidades ORDER BY meeting_id, horizonte_h")


def test_reproduz_a_causa_original_uma_excecao_por_linha_a_cada_execucao(target):
    svc = _cenario(target)
    c = Contador(svc.store.db)
    assert D.registrar_oportunidades(svc, AGORA) == 12 and c.erros == 0
    for rodada in (1, 2, 3):                                           # as execuções horárias seguintes
        assert D.registrar_oportunidades(svc, AGORA) == 0
        assert c.erros == 12 * rodada                                  # uma violação de UNIQUE para cada linha já existente
    assert len(_linhas(svc)) == 12                                     # nenhuma oportunidade duplicada nem perdida
    if svc.store.db.postgres:                                          # cada tentativa rejeitada queima um valor da sequência
        svc.store.log("meeting", {"id": "tardia", "at": "2026-12-15T22:00:30+00:00", "symbol": "TESTUSDT", "interval": "1h",
                                  "reports": [{"agent": "TREND", "status": "ok", "signal": "BUY"}], "decision": {"action": "WAIT", "rationale": "x"},
                                  "tipo_wait": "decisao_do_conselho", "risk_approved": None, "fill": None})
        assert D.registrar_oportunidades(svc, AGORA) == 2
        # 12 linhas + 36 inserções rejeitadas + a nova: o id da linha nova já reflete as 36 queimadas (na VPS: id máximo 10.140 para 284 linhas)
        assert svc.store.db.execute("SELECT MAX(id) FROM oportunidades")[0][0] >= 12 + 36 + 1


def test_correcao_nao_gera_erro_e_produz_as_mesmas_linhas(target, tmp_path):
    a, b = _cenario(target), None
    D.registrar_oportunidades(a, AGORA)
    esperado = _linhas(a)
    # segundo cenário idêntico em outro banco (SQLite) para comparar o resultado
    b = _cenario(str(tmp_path / "b.db"))
    c = Contador(b.store.db)
    assert registrar_oportunidades_s(b, AGORA) == 12
    for _ in range(5):
        assert registrar_oportunidades_s(b, AGORA) == 0
    assert c.erros == 0 and c.inserts == 12                            # reexecuções não tocam mais no banco
    assert _linhas(b) == esperado


def test_correcao_registra_reuniao_nova_sem_repetir_as_antigas(target):
    svc = _cenario(target, 3)
    c = Contador(svc.store.db)
    assert registrar_oportunidades_s(svc, AGORA) == 6
    svc.store.log("meeting", {"id": "novo", "at": "2026-12-15T20:00:30+00:00", "symbol": "TESTUSDT", "interval": "1h",
                              "reports": [{"agent": "TREND", "status": "ok", "signal": "SELL"}], "decision": {"action": "WAIT", "rationale": "x"},
                              "tipo_wait": "decisao_do_conselho", "risk_approved": None, "fill": None})
    assert registrar_oportunidades_s(svc, AGORA) == 2
    assert c.erros == 0 and c.inserts == 8 and len(_linhas(svc)) == 8


def test_correcao_nao_esconde_erro_inesperado(target):
    svc = _cenario(target, 1)
    original = svc.store.db.execute

    def quebrado(sql, params=()):
        if sql.lstrip().upper().startswith("INSERT INTO OPORTUNIDADES"):
            raise RuntimeError("falha real de banco")
        return original(sql, params)
    svc.store.db.execute = quebrado
    with pytest.raises(RuntimeError):
        registrar_oportunidades_s(svc, AGORA)                          # a produção engole este erro como se fosse "já registrada"
    assert D.registrar_oportunidades(svc, AGORA) == 0                  # a original devolve 0 em silêncio: falha real indistinguível de duplicata
