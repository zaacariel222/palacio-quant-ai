"""M6 / Missão 3: consumo de IA lido automaticamente, falha fechada, virada UTC, concorrência entre PROCESSOS, reservas, interrupção e retomada.
Tudo com fonte SQLite temporária e transporte FALSO: nenhuma rede, nenhuma chave, nenhuma chamada paga."""
import hashlib
import json
import multiprocessing as mp
import os
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from palacio.cognicao import consumo_auto as CA
from palacio.cognicao import pago_t as P
from test_fase24t_pago import ITENS, falso

UTC = timezone.utc
T0 = datetime(2026, 12, 21, 12, 0, 0, tzinfo=UTC)
DDL = ("CREATE TABLE ai_calls(id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, day TEXT, agent TEXT, provider TEXT, model TEXT, "
       "tokens BIGINT, cost_usd DOUBLE PRECISION, latency_ms BIGINT, status TEXT)")


def iso(d):
    return d.replace(tzinfo=None).isoformat()          # ai_calls grava sem fuso (UTC)


def criar_db(caminho, linhas):
    """linhas: [(datetime UTC, custo, status)]"""
    con = sqlite3.connect(caminho)
    con.execute(DDL)
    for at, custo, st in linhas:
        con.execute("INSERT INTO ai_calls(at,day,agent,provider,model,tokens,cost_usd,latency_ms,status) VALUES (?,?,?,?,?,?,?,?,?)",
                    (iso(at), at.date().isoformat(), "MAGNUS", "claude", "m", 10, custo, 1, st))
    con.commit()
    con.close()
    return caminho


class Rel:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def guarda(tmp_path, db, rel, **kw):
    kw.setdefault("teto_dia_avaliacao", 0.10)
    return CA.GuardaAuto(tmp_path / "livro.jsonl", fonte=CA.FonteSqlite(db, rel), relogio=rel, **kw)


# ------------------------------------------------------------------ leitura automática (sem digitação)
def test_consumo_da_producao_vem_da_fonte_e_nao_do_operador(tmp_path):
    db = criar_db(tmp_path / "p.db", [(T0 - timedelta(days=1), 0.40, "ok"), (T0 - timedelta(hours=1), 0.25, "ok"), (T0, 0.05, "reservada")])
    g = guarda(tmp_path, db, Rel(T0), producao_hoje_usd=0.0, producao_mes_usd=0.0)
    g.reservar(0.001, "2026-12-21")
    assert g.producao_hoje_usd == pytest.approx(0.30) and g.producao_mes_usd == pytest.approx(0.70)       # 'reservada' conta pelo máximo
    c = CA.consumo_atual(CA.FonteSqlite(db, Rel(T0)), Rel(T0))
    assert c["determinado"] and c["dia_usd"] == pytest.approx(0.30) and c["folga_dia_usd"] == pytest.approx(0.20)


def test_valor_digitado_a_mao_e_ignorado_a_fonte_manda(tmp_path):
    db = criar_db(tmp_path / "p.db", [(T0, 0.45, "ok")])
    g = guarda(tmp_path, db, Rel(T0), producao_hoje_usd=0.0, producao_mes_usd=0.0)       # operador "digita" zero: a fonte diz 0,45
    with pytest.raises(P.LimiteExcedido, match="limite diário total"):
        g.reservar(0.001, "2026-12-21")


def test_teto_dia_050_e_mes_500_somam_producao_e_avaliacao(tmp_path):
    db = criar_db(tmp_path / "p.db", [(T0 - timedelta(days=2), 4.95, "ok")])
    g = guarda(tmp_path, db, Rel(T0))
    g.reservar(0.03, "2026-12-21")
    with pytest.raises(P.LimiteExcedido, match="mensal"):
        g.reservar(0.03, "2026-12-21")
    with pytest.raises(ValueError):
        guarda(tmp_path, db, Rel(T0), teto_dia_total=0.51)
    with pytest.raises(ValueError):
        guarda(tmp_path, db, Rel(T0), teto_mes_total=5.01)


def test_fonte_e_somente_leitura(tmp_path):
    db = criar_db(tmp_path / "p.db", [(T0, 0.1, "ok")])
    antes = hashlib.sha256(db.read_bytes()).hexdigest()
    g = guarda(tmp_path, db, Rel(T0))
    g.reservar(0.01, "2026-12-21")
    assert hashlib.sha256(db.read_bytes()).hexdigest() == antes
    con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    with pytest.raises(sqlite3.OperationalError):
        con.execute("DELETE FROM ai_calls")
    con.close()


# ------------------------------------------------------------------ falha fechada (consumo indeterminado => bloqueio com motivo)
def bloqueia(g, motivo, dia="2026-12-21"):
    with pytest.raises(CA.ConsumoIndeterminado, match=motivo):
        g.reservar(0.001, dia)
    assert not g._caminho_reservas().exists() or g._caminho_reservas().read_text() == ""       # nada reservado => nenhuma chamada paga


def test_fonte_ausente_bloqueia(tmp_path):
    bloqueia(guarda(tmp_path, tmp_path / "nao_existe.db", Rel(T0)), "ausente")


def test_arquivo_que_nao_e_banco_bloqueia(tmp_path):
    lixo = tmp_path / "lixo.db"
    lixo.write_bytes(b"isto nao e sqlite" * 100)
    bloqueia(guarda(tmp_path, lixo, Rel(T0)), "ilegível")


def test_esquema_inesperado_bloqueia(tmp_path):
    db = tmp_path / "e.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE ai_calls(id INTEGER, custo REAL)")
    con.commit()
    con.close()
    bloqueia(guarda(tmp_path, db, Rel(T0)), "esquema inesperado")
    vazio = tmp_path / "v.db"
    sqlite3.connect(vazio).close()
    bloqueia(guarda(tmp_path, vazio, Rel(T0)), "esquema inesperado")


@pytest.mark.parametrize("custo,motivo", [("abc", "custo inválido"), (None, "custo inválido"), (-1.0, "custo inválido"), (float("inf"), "custo inválido")])
def test_linha_com_custo_corrompido_bloqueia_em_vez_de_ignorar(tmp_path, custo, motivo):
    db = criar_db(tmp_path / "p.db", [(T0, 0.01, "ok")])
    con = sqlite3.connect(db)
    con.execute("INSERT INTO ai_calls(at,day,cost_usd,status) VALUES (?,?,?,?)", (iso(T0), "2026-12-21", custo, "ok"))
    con.commit()
    con.close()
    bloqueia(guarda(tmp_path, db, Rel(T0)), motivo)


def test_linha_com_dia_inconsistente_ou_data_ilegivel_bloqueia(tmp_path):
    db = criar_db(tmp_path / "p.db", [])
    con = sqlite3.connect(db)
    con.execute("INSERT INTO ai_calls(at,day,cost_usd,status) VALUES (?,?,?,?)", (iso(T0), "2026-12-20", 0.0, "ok"))
    con.commit()
    con.close()
    bloqueia(guarda(tmp_path, db, Rel(T0)), "day diverge")
    db2 = criar_db(tmp_path / "q.db", [])
    con = sqlite3.connect(db2)
    con.execute("INSERT INTO ai_calls(at,day,cost_usd,status) VALUES (?,?,?,?)", ("ontem à noite", "2026-12-21", 0.0, "ok"))
    con.commit()
    con.close()
    bloqueia(guarda(tmp_path, db2, Rel(T0)), "ilegível")


def test_leitura_obsoleta_bloqueia(tmp_path):
    db = criar_db(tmp_path / "p.db", [(T0, 0.01, "ok")])

    class Velha:
        def ler(self):
            return CA.Leitura(CA.FonteSqlite(db, Rel(T0)).ler().linhas, T0 - timedelta(hours=2))
    g = CA.GuardaAuto(tmp_path / "livro.jsonl", fonte=Velha(), relogio=Rel(T0), teto_dia_avaliacao=0.1)
    bloqueia(g, "obsoleta")


def test_consumo_no_futuro_relogio_inconsistente_bloqueia(tmp_path):
    db = criar_db(tmp_path / "p.db", [(T0 + timedelta(hours=3), 0.01, "ok")])
    bloqueia(guarda(tmp_path, db, Rel(T0)), "futuro")


def test_relogio_que_volta_bloqueia_entre_chamadas(tmp_path):
    db = criar_db(tmp_path / "p.db", [])
    rel = Rel(T0)
    g = guarda(tmp_path, db, rel)
    g.reservar(0.001, "2026-12-21")
    rel.t = T0 - timedelta(hours=5)
    bloqueia_sem_limpar = pytest.raises(CA.ConsumoIndeterminado, match="relógio inconsistente")
    with bloqueia_sem_limpar:
        g.reservar(0.001, "2026-12-21")
    # outro processo/Guarda sobre o mesmo livro enxerga a mesma marca persistida
    g2 = guarda(tmp_path, db, rel)
    with pytest.raises(CA.ConsumoIndeterminado, match="relógio inconsistente"):
        g2.reservar(0.001, "2026-12-21")
    rel.t = T0 + timedelta(minutes=1)
    g.reservar(0.001, "2026-12-21")                                           # relógio normalizado: volta a funcionar


def test_tabela_truncada_apos_observada_bloqueia(tmp_path):
    db = criar_db(tmp_path / "p.db", [(T0, 0.01, "ok"), (T0, 0.01, "ok")])
    g = guarda(tmp_path, db, Rel(T0))
    g.reservar(0.001, "2026-12-21")
    con = sqlite3.connect(db)
    con.execute("DELETE FROM ai_calls")
    con.commit()
    con.close()
    with pytest.raises(CA.ConsumoIndeterminado, match="regrediu"):
        g.reservar(0.001, "2026-12-21")


def test_dia_informado_diferente_do_relogio_bloqueia(tmp_path):
    db = criar_db(tmp_path / "p.db", [])
    bloqueia(guarda(tmp_path, db, Rel(T0)), "diverge do dia UTC", dia="2026-12-20")


def test_falha_inesperada_da_fonte_bloqueia(tmp_path):
    class Quebra:
        def ler(self):
            raise RuntimeError("segredo interno")
    g = CA.GuardaAuto(tmp_path / "livro.jsonl", fonte=Quebra(), relogio=Rel(T0), teto_dia_avaliacao=0.1)
    with pytest.raises(CA.ConsumoIndeterminado) as e:
        g.reservar(0.001, "2026-12-21")
    assert "segredo interno" not in str(e.value) and "RuntimeError" in str(e.value)
    with pytest.raises(CA.ConsumoIndeterminado):
        CA.GuardaAuto(tmp_path / "x.jsonl", teto_dia_avaliacao=0.1)                 # sem fonte: não existe Guarda sem fonte


def test_consulta_sem_reserva_devolve_motivo_de_bloqueio(tmp_path):
    c = CA.consumo_atual(CA.FonteSqlite(tmp_path / "nada.db", Rel(T0)), Rel(T0))
    assert c["determinado"] is False and c["bloqueado"] and "ausente" in c["motivo"]


def test_executar_para_com_motivo_e_nao_chama_o_transporte(tmp_path):
    g = guarda(tmp_path, tmp_path / "nada.db", Rel(T0))
    t = falso()
    r = P.executar(ITENS, g, t, "2026-12-21")
    assert r["chamadas_nesta_execucao"] == 0 and "ausente" in r["parou_por"] and not t.chamadas


# ------------------------------------------------------------------ livro .jsonl como fonte
def test_fonte_livro_jsonl_le_e_recusa_linha_parcial(tmp_path):
    g0 = P.Guarda(tmp_path / "l.jsonl", 0, 0, teto_dia_avaliacao=0.10)
    P.executar(ITENS[:1], g0, falso(), "2026-12-21", agentes=("ORACLE",))
    leit = CA.FonteLivroJsonl(g0.livro, Rel(T0)).ler()
    assert len(leit.linhas) == 1 and leit.linhas[0].custo_usd > 0
    with g0.livro.open("ab") as f:
        f.write(b'{"dia": "2026-12-21", "cust')
    with pytest.raises(CA.ConsumoIndeterminado, match="parcial"):
        CA.FonteLivroJsonl(g0.livro, Rel(T0)).ler()
    assert g0.livro.read_bytes().endswith(b'"cust')                                      # leitura não altera a fonte


# ------------------------------------------------------------------ virada UTC
def test_virada_do_dia_utc_23_59_59_para_00_00_00(tmp_path):
    ontem_tarde = datetime(2026, 12, 21, 23, 0, tzinfo=UTC)
    db = criar_db(tmp_path / "p.db", [(ontem_tarde, 0.45, "ok")])
    rel = Rel(datetime(2026, 12, 21, 23, 59, 59, tzinfo=UTC))
    g = guarda(tmp_path, db, rel)
    with pytest.raises(P.LimiteExcedido, match="limite diário total"):
        g.reservar(0.03, "2026-12-21")                                                  # ainda dia 21: produção 0,45 > teto
    rel.t = datetime(2026, 12, 22, 0, 0, 0, tzinfo=UTC)
    g.reservar(0.03, "2026-12-22")                                                      # dia 22: contagem diária zerada
    assert g.producao_hoje_usd == 0.0 and g.producao_mes_usd == pytest.approx(0.45)
    with pytest.raises(CA.ConsumoIndeterminado, match="diverge do dia UTC"):
        g.reservar(0.01, "2026-12-21")                                                  # quem ainda usa o dia antigo é bloqueado


def test_virada_de_mes_zera_o_mes_e_virada_de_ano(tmp_path):
    db = criar_db(tmp_path / "p.db", [(datetime(2026, 12, d, 10, 0, tzinfo=UTC), 0.45, "ok") for d in range(20, 31)])
    rel = Rel(datetime(2026, 12, 31, 23, 59, 59, tzinfo=UTC))
    g = guarda(tmp_path, db, rel)
    with pytest.raises(P.LimiteExcedido, match="mensal"):
        g.reservar(0.06, "2026-12-31")
    rel.t = datetime(2027, 1, 1, 0, 0, 0, tzinfo=UTC)                                    # virada de mês E de ano
    g.reservar(0.06, "2027-01-01")
    assert g.producao_mes_usd == 0.0
    db2 = criar_db(tmp_path / "q.db", [(datetime(2027, 1, d, 10, 0, tzinfo=UTC), 0.45, "ok") for d in range(20, 31)])
    rel2 = Rel(datetime(2027, 1, 31, 23, 59, 59, tzinfo=UTC))
    g2 = CA.GuardaAuto(tmp_path / "l2.jsonl", fonte=CA.FonteSqlite(db2, rel2), relogio=rel2, teto_dia_avaliacao=0.1)
    with pytest.raises(P.LimiteExcedido, match="mensal"):
        g2.reservar(0.06, "2027-01-31")
    rel2.t = datetime(2027, 2, 1, 0, 0, 0, tzinfo=UTC)
    g2.reservar(0.06, "2027-02-01")
    assert g2.producao_mes_usd == 0.0


def test_fuso_fora_de_utc_nao_desloca_o_dia(tmp_path):
    tz = timezone(timedelta(hours=-3))
    db = criar_db(tmp_path / "p.db", [(datetime(2026, 12, 21, 23, 30, tzinfo=UTC), 0.45, "ok")])
    rel = Rel(datetime(2026, 12, 21, 21, 0, tzinfo=tz))                                  # 00:00 UTC do dia 22
    g = guarda(tmp_path, db, rel)
    g.reservar(0.03, "2026-12-22")
    assert g.producao_hoje_usd == 0.0


# ------------------------------------------------------------------ concorrência entre PROCESSOS
def _fixo():
    return T0


def _trabalhador(livro, db, barreira, fila, tentativas, maximo):
    g = CA.GuardaAuto(__import__("pathlib").Path(livro), fonte=CA.FonteSqlite(db, _fixo), relogio=_fixo, teto_dia_avaliacao=0.10)
    barreira.wait()
    ok = 0
    for _ in range(tentativas):
        try:
            g.reservar(maximo, "2026-12-21", "ORACLE", f"{os.getpid()}:{_}")
            ok += 1
        except P.LimiteExcedido:
            pass
    fila.put(ok)


def test_n_processos_disputando_o_ultimo_saldo_nunca_passam_do_teto(tmp_path):
    db = criar_db(tmp_path / "p.db", [(T0, 0.30, "ok")])                                  # sobram 0,50-0,10(margem)-0,30 = 0,10
    ctx = mp.get_context("spawn")
    n = 6
    barreira, fila = ctx.Barrier(n), ctx.Queue()
    ps = [ctx.Process(target=_trabalhador, args=(str(tmp_path / "livro.jsonl"), str(db), barreira, fila, 4, 0.03)) for _ in range(n)]
    for p in ps:
        p.start()
    ok = sum(fila.get(timeout=120) for _ in ps)
    for p in ps:
        p.join(60)
        assert p.exitcode == 0
    assert ok == 3                                                                         # 3 x 0,03 = 0,09 <= 0,10; a 4ª passaria
    g = guarda(tmp_path, db, Rel(T0))
    assert g.gasto("2026-12-21") == pytest.approx(0.09)
    assert 0.30 + g.gasto("2026-12-21") + 0.10 <= 0.50 + 1e-9
    reservas = [json.loads(x) for x in g._caminho_reservas().read_text(encoding="utf-8").splitlines()]
    assert len(reservas) == 3 and len({r["chamada"] for r in reservas}) == 3


# ------------------------------------------------------------------ interrupção e retomada
def _reserva_e_morre(livro, db):
    g = CA.GuardaAuto(__import__("pathlib").Path(livro), fonte=CA.FonteSqlite(db, _fixo), relogio=_fixo, teto_dia_avaliacao=0.10)
    g.reservar(0.04, "2026-12-21", "ORACLE", "item-1:a")
    os._exit(137)                                                                          # kill abrupto: sem registrar, sem cancelar


def _morre_no_meio_da_reserva(livro):
    with open(str(livro).replace(".jsonl", ".reservas"), "ab") as f:
        f.write(b'{"dia": "2026-12-21", "agente": "ORACLE", "cham')                      # linha parcial, sem quebra
        f.flush()
    os._exit(137)


def test_kill_depois_de_reservar_continua_contando_o_maximo_na_retomada(tmp_path):
    db = criar_db(tmp_path / "p.db", [(T0, 0.30, "ok")])
    ctx = mp.get_context("spawn")
    p = ctx.Process(target=_reserva_e_morre, args=(str(tmp_path / "livro.jsonl"), str(db)))
    p.start()
    p.join(60)
    assert p.exitcode == 137
    g = guarda(tmp_path, db, Rel(T0))                                                      # "retomada": novo processo, mesmo livro
    assert g.gasto("2026-12-21") == pytest.approx(0.04)                                    # a chamada possivelmente cobrada não foi esquecida
    with pytest.raises(P.LimiteExcedido):
        g.reservar(0.07, "2026-12-21")                                                     # 0,30+0,04+0,07+0,10 > 0,50
    g.reservar(0.06, "2026-12-21")                                                         # 0,04+0,06 = parcela diária de 0,10 (limite exato)
    assert g.gasto("2026-12-21") <= 0.10 + 1e-9


def test_kill_no_meio_da_gravacao_da_reserva_e_isolado_sem_perder_nada(tmp_path):
    db = criar_db(tmp_path / "p.db", [(T0, 0.10, "ok")])
    g = guarda(tmp_path, db, Rel(T0))
    g.reservar(0.02, "2026-12-21", "ORACLE", "a")
    ctx = mp.get_context("spawn")
    p = ctx.Process(target=_morre_no_meio_da_reserva, args=(str(g.livro),))
    p.start()
    p.join(60)
    assert p.exitcode == 137
    g.reservar(0.02, "2026-12-21", "ORACLE", "b")                                          # retoma: isola o pedaço e segue
    assert g.gasto("2026-12-21") == pytest.approx(0.04)
    assert b'"cham' in g._caminho_reservas().with_suffix(".incompleta").read_bytes()      # preservado à parte, nunca apagado


def test_retomada_pelo_executar_nao_repete_o_que_ja_foi_registrado(tmp_path):
    db = criar_db(tmp_path / "p.db", [])
    g = guarda(tmp_path, db, Rel(T0))
    t = falso()
    P.executar(ITENS[:1], g, t, "2026-12-21", agentes=("ORACLE",))
    n1 = len(t.chamadas)
    g2 = guarda(tmp_path, db, Rel(T0))
    P.executar(ITENS[:1], g2, t, "2026-12-21", agentes=("ORACLE",))
    assert len(t.chamadas) == n1 and g2.gasto() == pytest.approx(g.gasto())
