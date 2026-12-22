"""M9 missão 3: diagnóstico confirmatório com os dados reais gravados e exercícios inéditos com partições disjuntas."""
import json
from pathlib import Path

import pytest

from palacio.cognicao import bateria_t as B
from palacio.evolucao import ev_exercicios as EX, ev_professor as P

RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "research/m9/bateria_real_agregada.json"


@pytest.fixture(scope="module")
def regs():
    return P.carregar(DADOS)


@pytest.fixture(scope="module")
def diag(regs):
    return P.diagnosticar(regs)


def test_dados_reais_completos_e_integros(regs):
    d = json.loads(DADOS.read_text(encoding="utf-8"))
    import hashlib
    assert hashlib.sha256(json.dumps(d["registros"], sort_keys=True).encode()).hexdigest() == d["sha256"]
    assert len(regs) == 1080 and {r["agente"] for r in regs} == set(P.AGENTES_IA)
    assert all(sum(1 for r in regs if r["agente"] == a) == 180 for a in P.AGENTES_IA)
    assert "texto" not in regs[0]                                             # nenhuma resposta bruta no git


def test_fisher_exato_valores_conhecidos():
    assert P.fisher_unilateral(8, 10, 2, 10) == pytest.approx(0.011507, abs=1e-4)
    assert P.fisher_unilateral(5, 10, 5, 10) > 0.5
    assert P.fisher_unilateral(0, 10, 0, 10) == 1.0


def test_magnus_matematica_confirmada(diag):
    h = diag["hipoteses"]["H1 MAGNUS: matemática"]
    assert h["veredito"] == "CONFIRMADA" and h["taxa_agente"] > 0.8 and h["p_holm"] < 0.05 and h["ic95_dif"][0] > 0


def test_hipoteses_nao_sustentadas_ficam_registradas_como_tal(diag):
    v = {k.split(" ")[0]: h["veredito"] for k, h in diag["hipoteses"].items()}
    assert v["H3"] != "CONFIRMADA"                                            # ORACLE: excesso de confiança NÃO sustentado (todos os agentes erram confiantes)
    assert v["H2a"] != "CONFIRMADA" and v["H4"] == "REFUTADA"                 # CHALLENGER/contestação e SUPERVISOR/coerência
    assert v["H5"] == "REFUTADA" and v["H6"] == "REFUTADA"                    # PULSE e STRATEGIST: sem sinal nos dados


def test_deficiencia_principal_e_magnus_matematica(diag):
    d = P.deficiencia_principal(diag)
    assert d["confirmada"] and d["agente"] == "MAGNUS"


def test_resultado_commitado_reproduz(diag):
    salvo = json.loads((RAIZ / "research/m9/RESULTADO_DIAGNOSTICO.json").read_text(encoding="utf-8"))
    for k, h in diag["hipoteses"].items():
        assert salvo["hipoteses"][k]["veredito"] == h["veredito"] and salvo["hipoteses"][k]["p_holm"] == pytest.approx(h["p_holm"])


# ---------------- exercícios ----------------
def test_gabarito_calculavel_de_forma_independente():
    for (ag, p), exs in EX.gerar_todos(12).items():
        for e in exs:
            assert EX.recalcular_gabarito(e) == e.gabarito, e.id
            assert EX.corrigir(e, e.gabarito if ag != "MAGNUS" else str(e.gabarito))


def test_particoes_disjuntas_por_hash():
    todos = EX.gerar_todos(12)
    resumo = EX.verificar_particoes(todos)
    assert len(resumo) == 18 and all(v["n"] == 12 for v in resumo.values())


def test_teste_de_sobreposicao_detecta_copia():
    todos = EX.gerar_todos(6)
    treino = todos[("MAGNUS", "treino")][0]
    todos[("MAGNUS", "final")] = todos[("MAGNUS", "final")] + [EX.Exercicio("copia", "MAGNUS", treino.familia, "final", treino.enunciado, treino.dados, treino.gabarito)]
    with pytest.raises(ValueError, match="sobreposição"):
        EX.verificar_particoes(todos)


def test_exercicios_ineditos_frente_a_bateria_24t():
    ja = {B_i.prompt.strip().lower() for B_i in B.gerar_t("24t-A", 15)}
    for exs in EX.gerar_todos(12).values():
        assert not any(e.enunciado.strip().lower() in ja for e in exs)


def test_determinismo_e_graders_recusam_resposta_errada():
    assert [e.hash_enunciado for e in EX.gerar("ORACLE", "final", 5)] == [e.hash_enunciado for e in EX.gerar("ORACLE", "final", 5)]
    e = EX.gerar("SUPERVISOR", "treino", 1)[0]
    assert not EX.corrigir(e, "INCOERENTE" if e.gabarito == "COERENTE" else "COERENTE")
    assert any(x.gabarito != "VALIDO" for x in EX.gerar("CHALLENGER", "treino", 12)) and any(x.gabarito == "VALIDO" for x in EX.gerar("CHALLENGER", "treino", 12))
