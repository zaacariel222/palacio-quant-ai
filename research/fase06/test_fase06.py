"""Testes do laboratório da Fase 06: sem antecipação, custos nunca zero, agregação correta e estatística."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402
import validate as v  # noqa: E402


def bars(n=600, seed=1, tf="1h"):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    o = np.r_[100.0, c[:-1]]
    h, l = np.maximum(o, c) * 1.002, np.minimum(o, c) * 0.998
    t = np.arange(n, dtype=np.int64) * lab.HOUR * lab.TF_HOURS[tf]
    vol = rng.uniform(10, 20, n)
    return lab.Bars("TESTE", tf, t, o, h, l, c, vol, vol * c * 1e4)


@pytest.mark.parametrize("family", list(lab.GRIDS))
def test_sinal_nao_usa_o_futuro(family):
    b = bars()
    p = lab.GRIDS[family][0]
    full = lab.signal(family, b, p)
    cut = 450
    trunc = lab.Bars(b.symbol, b.tf, *(getattr(b, k)[:cut] for k in ("t", "o", "h", "l", "c", "v", "qv")))
    assert np.array_equal(full[:cut], lab.signal(family, trunc, p)), "o sinal até t mudou quando o futuro foi removido"


def test_execucao_na_abertura_seguinte():
    b = bars(10)
    target = np.zeros(10); target[3:] = 1
    r = lab.simulate(b, target)
    assert r.pos[3] == 0 and r.pos[4] == 1           # decidido no fechamento de 3, mantido durante 4
    assert r.gross[4] == pytest.approx(b.o[5] / b.o[4] - 1)
    assert r.cost[4] > 0 and r.cost[3] == 0


def test_custo_nunca_zero_e_cresce_com_o_cenario():
    b = bars()
    target = (np.arange(len(b)) // 10) % 2.0
    costs = [lab.simulate(b, target, s).cost.sum() for s in ("normal", "elevado", "extremo")]
    assert 0 < costs[0] < costs[1] < costs[2]
    lab.COSTS["zero"] = (0.0, 0.0, 0.0)
    try:
        with pytest.raises(ValueError):
            lab.simulate(b, target, "zero")
    finally:
        del lab.COSTS["zero"]


def test_permanencia_minima_reduz_rotatividade():
    b = bars()
    target = (np.arange(len(b)) % 2).astype(float)
    assert lab.simulate(b, target, min_hold=24).turnover < lab.simulate(b, target).turnover / 10


def test_agregacao_diaria():
    b = bars(24 * 3 + 5)
    d = lab.resample(b, "1d")
    assert len(d) == 3                                # o dia incompleto do fim é descartado
    assert d.o[1] == b.o[24] and d.c[1] == b.c[47]
    assert d.h[1] == b.h[24:48].max() and d.v[1] == pytest.approx(b.v[24:48].sum())


def test_holm():
    assert v.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])


def test_teste_da_media_detecta_efeito_e_nao_inventa():
    rng = np.random.default_rng(3)
    assert v.mean_test(rng.normal(0.01, 0.01, 400), runs=2000)["p_unilateral"] < 0.01
    assert v.mean_test(rng.normal(0.0, 0.01, 400), runs=2000)["p_unilateral"] > 0.05


def test_monte_carlo_tem_10_mil_cenarios():
    rng = np.random.default_rng(4)
    mc = v.monte_carlo(rng.normal(0, 0.01, 300))
    assert mc["cenarios"] == 10_000 and 0 <= mc["prob_perda"] <= 1


def test_walk_forward_sem_sobreposicao():
    w = v.walk_forward_windows("2022-01-01", "2026-12-12")
    assert len(w) == 6
    for a, b in zip(w, w[1:]):
        assert a[1] == a[2] and b[2] == a[3]          # teste começa onde o treino acaba; testes encadeados


def test_memoria_somente_acrescimo(tmp_path):
    import sqlite3
    from memory import Memory
    m = Memory(tmp_path / "m.sqlite")
    e = m.experiment({"familia": "tendencia", "p": 1}, "holdout", "teste")
    m.result(e, "rejeitada", {"x": 1})
    assert m.already_tested({"p": 1, "familia": "tendencia"}, "holdout") == ["rejeitada"]
    assert m.lessons()["por_familia"]["tendencia"] == {"total": 1, "rejeitadas": 1}
    with pytest.raises(sqlite3.DatabaseError):
        m.db.execute("UPDATE resultados SET veredito = 'aprovada_para_teste_prospectivo'")
    with pytest.raises(sqlite3.DatabaseError):
        m.db.execute("DELETE FROM experimentos")
    with pytest.raises(sqlite3.IntegrityError):
        m.db.execute("INSERT INTO experimentos (ts,config_hash,config,segmento,autor,promovida) VALUES (0,'h','{}','s','x',1)")
    with pytest.raises(PermissionError):
        m.promote("tendencia")


def test_ia_subordinada_e_sem_orcamento_nao_executa(monkeypatch):
    import ai_experiment as ai
    pos = np.array([1.0, 1.0, 0.0, 1.0])
    out = ai.subordinate(pos, [{"acao": "reduzir", "fracao": 0.5}, {"acao": "aumentar", "fracao": 9},
                               {"acao": "reduzir", "fracao": 1.0}, {"acao": "texto qualquer"}])
    assert out.tolist() == [0.5, 1.0, 0.0, 1.0]       # nunca aumenta, nunca abre posição sozinha
    assert ai.run_arm("B", pos, [{}] * 4, None)["estado"] == "nao_executado"

    class Fake:  # usado só neste teste; nunca é resultado de modelo
        name = "falso"
        def review(self, ctx):
            return {"acao": "reduzir", "fracao": 0.0}
    monkeypatch.delenv("PALACIO_IA_AUTORIZADO", raising=False)
    with pytest.raises(ai.NotAuthorized):
        ai.run_arm("B", pos, [{}] * 4, Fake())
    monkeypatch.setenv("PALACIO_IA_AUTORIZADO", "sim")
    monkeypatch.setenv("PALACIO_IA_ORCAMENTO_USD", "0")
    with pytest.raises(ai.NotAuthorized):
        ai.run_arm("C", pos, [{}] * 4, Fake())
    b = ai.Budget(1.0)
    b.charge(0.6)
    with pytest.raises(ai.NotAuthorized):
        b.charge(0.6)


def test_download_retoma_do_checkpoint(tmp_path, monkeypatch):
    import fetch_data as fd
    H = fd.HOUR
    full = [[i * H, "1", "1", "1", "1", "1", (i + 1) * H - 1, "1"] for i in range(2500)]
    calls = {"n": 0, "fail_at": 2}

    def fake(url):
        calls["n"] += 1
        if calls["n"] == calls["fail_at"]:
            raise ConnectionError("queda simulada")
        start = int(url.split("startTime=")[1].split("&")[0])
        return [k for k in full if k[0] >= start][:1000]
    monkeypatch.setattr(fd, "get_page", fake)
    monkeypatch.setattr(fd.time, "sleep", lambda s: None)
    with pytest.raises(ConnectionError):
        fd.fetch("X", 2500 * H, tmp_path)
    assert len((tmp_path / "X.jsonl").read_text().splitlines()) == 1     # 1 página salva antes da queda
    with open(tmp_path / "X.jsonl", "a") as f:
        f.write('[[999')                                                  # linha truncada pela queda
    calls["fail_at"] = -1
    rows = fd.fetch("X", 2500 * H, tmp_path)
    assert [k[0] for k in rows] == [k[0] for k in full]                   # completo, sem duplicar
    calls["fail_at"] = -1
    assert [k[0] for k in fd.fetch("X", 2500 * H, tmp_path)] == [k[0] for k in full]  # cache íntegro depois


def test_registro_auditavel_detecta_adulteracao(tmp_path, monkeypatch):
    sys.path.insert(0, str(Path(__file__).resolve().parent / "ops"))
    import worker
    monkeypatch.setattr(worker, "RUNTIME", tmp_path)
    for i in range(3):
        worker.audit_log("hora_processada", hora=i)
    log = tmp_path / "auditoria.jsonl"
    assert worker.verify_audit_log(log)
    lines = log.read_text("utf-8").splitlines()
    lines[1] = lines[1].replace('"hora": 1', '"hora": 9')
    log.write_text("\n".join(lines) + "\n", "utf-8")
    assert not worker.verify_audit_log(log)
