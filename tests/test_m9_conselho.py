"""M9 missão 7: conselho experimental vs voto simples, agente individual e determinístico (laboratório, sem IA)."""
import json
from pathlib import Path
from types import SimpleNamespace

from palacio.evolucao import ev_conselho as C

RAIZ = Path(__file__).resolve().parents[1]
DADOS = json.loads((RAIZ / "research/m9/bateria_real_agregada.json").read_text(encoding="utf-8"))


def _it(dim, votos, ref_ok=True, incoer=()):
    return {"dim": dim, "ref": {"correta": ref_ok, "chave": "x"},
            "resp": {a: {"voto": v, "correta": v == "OK", "incoerente": a in incoer, "custo": 0} for a, v in zip(C.AGENTES, votos)}}


def test_voto_plural_empate_e_sem_decisao():
    assert C._plural(["OK", "OK", "b", "b"]) is None
    assert C._plural(["OK", "OK", "b"]) == "OK"
    assert C._plural([C.SEM_VOTO + "x"]) is None


def test_calculadora_corrige_maioria_errada_so_em_item_calculavel():
    itens = {"i1": _it("matematica", ["e1", "e1", "e1", "OK", "e2", "e3"]), "i2": _it("contestacao", ["e1", "e1", "e1", "OK", "e2", "e3"])}
    ok, det = C.conselho(itens)
    assert ok == [True, False] and det["i1"]["origem"] == "calculadora" and det["i2"]["origem"] == "voto"


def test_supervisor_descarta_incoerentes_antes_da_votacao():
    itens = {"i": _it("contestacao", ["e1", "e1", "e1", "OK", "OK", "e2"], ref_ok=True, incoer=("ORACLE", "PULSE", "SUPERVISOR"))}
    assert C.conselho(itens, supervisor=False, calculadora=False)[0] == [False]
    assert C.conselho(itens, supervisor=True, calculadora=False)[0] == [True]


def test_unanimidade_nao_aciona_calculadora():
    itens = {"i": _it("matematica", ["e1"] * 6, ref_ok=True)}
    ok, det = C.conselho(itens)
    assert ok == [False] and not det["i"]["divergiu"]                   # unanimidade errada continua errada: unanimidade não é prova


def test_veto_do_motor_de_risco_e_absoluto():
    itens = {"i": _it("matematica", ["OK"] * 6)}
    assert C.conselho(itens, veto=lambda i: True)[0] == [False]
    veto = C.veto_do_motor_de_risco(lambda d: SimpleNamespace(approved=False))
    assert veto(object()) is True
    assert C.veto_do_motor_de_risco(lambda d: SimpleNamespace(approved=True))(object()) is False


def test_comparacao_nos_dados_reais_e_reproduzivel():
    custo = sum(r["custo_usd"] for r in DADOS["registros"]) / len(DADOS["registros"])
    r = C.comparar(DADOS, custo)
    assert r["n_itens"] == 165
    a = r["acuracia"]
    assert 0 < a["individual_media"] < 1 and a["deterministico"] >= 0.9
    assert r["chamadas"]["conselho_completo"] >= r["chamadas"]["voto_simples"] > r["chamadas"]["individual"]
    assert C.comparar(DADOS, custo) == r
    (RAIZ / "research/m9/RESULTADO_CONSELHO.json").write_text(json.dumps(r, ensure_ascii=False, indent=1, default=list), encoding="utf-8")
