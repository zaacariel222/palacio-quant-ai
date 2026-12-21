"""Missão 2, B-2 e B-4. B-2: reprodução em caminho protegido falha fechada com resultado explícito. B-4: independência VERIFICÁVEL do revisor."""
import dataclasses

import pytest

from palacio.autonomo import candidata as CA, revisor as RV
from palacio.autonomo.engenheiro import Engenheiro, Proposta
from test_fase24o_autonomo import BOM, ENT_REV, ERRO, PROJETO, GeradorSimulado, investigar

CASOS = ("calc.media([1, 2, 3])", "calc.validar(1)", "calc.media([])")


@pytest.fixture(scope="module")
def proposta():
    return investigar(BOM)


@pytest.mark.parametrize("caminho", ["config/limites.yaml", ".env", "src/palacio/risk/engine.py", "../fora.py"])
def test_b2_reproducao_em_caminho_protegido_devolve_recusa_sem_excecao(caminho):
    class G(GeradorSimulado):
        def teste_de_reproducao(self, e, c, a):
            return {caminho: "x"}
    r = Engenheiro(G(BOM)).investigar(PROJETO, ERRO, CASOS)
    assert isinstance(r, str) and r.startswith("RECUSADO")


def test_b4_sem_entradas_proprias_a_independencia_e_so_nominal_e_nao_aprova(proposta):
    p = proposta
    v = RV.revisar(p)                                       # nome diferente, mas nenhuma entrada própria
    assert not v.aprovada and not v.criterios["entradas_independentes"][0]


def test_b4_revisor_igual_ao_autor_falha_mesmo_com_variacao_de_caixa_e_espacos(proposta):
    p = proposta
    for rid in (p.autor, p.autor.upper(), f"  {p.autor} ", ""):
        v = RV.revisar(p, revisor_id=rid, entradas=dataclasses.replace(ENT_REV, origem=rid))
        assert not v.aprovada and not v.criterios["independencia"][0], rid


def test_b4_entradas_copiadas_do_gerador_nao_sao_independentes(proposta):
    p = proposta
    copia = RV.EntradasRevisor(origem="revisor_independente", testes=dict(p.teste_reproducao), casos_dourados=p.casos_dourados)
    v = RV.revisar(p, entradas=copia)
    assert not v.aprovada and not v.criterios["entradas_independentes"][0]
    renomeada = RV.EntradasRevisor(origem="revisor_independente", testes={"test_outro_nome.py": next(iter(p.teste_reproducao.values()))})
    assert not RV.revisar(p, entradas=renomeada).criterios["entradas_independentes"][0]    # mesmo conteúdo, outro nome


def test_b4_entradas_de_outra_origem_nao_contam(proposta):
    p = proposta
    v = RV.revisar(p, entradas=dataclasses.replace(ENT_REV, origem="engenheiro_autonomo"))
    assert not v.aprovada and not v.criterios["entradas_independentes"][0]


def test_b4_teste_proprio_do_revisor_que_falha_reprova_o_que_o_gerador_aprovaria(proposta):
    p = proposta
    ruim = RV.EntradasRevisor(origem="revisor_independente", testes={"test_rev_exige_none.py": "import calc\n\n\ndef test_x():\n    assert calc.media([]) is None\n"})
    v = RV.revisar(p, entradas=ruim)
    assert not v.aprovada and not v.criterios["testes_do_revisor_passam"][0]


def test_b4_aprovacao_registra_a_prova_de_independencia(proposta):
    p = proposta
    v = RV.revisar(p, revisor_id="revisor_x", entradas=dataclasses.replace(ENT_REV, origem="revisor_x"))
    assert v.aprovada, v.motivo
    pr = v.prova
    assert pr["revisor_id"] == "revisor_x" and pr["autor"] == p.autor and pr["sandboxes_novos"] is True
    assert pr["entradas"]["sobreposicao"] == [] and pr["entradas"]["testes"] and pr["gerador"]["testes_sha"]
    reg = CA.RegistroCandidatas()
    c = reg.registrar(p, v, "revisor_x")
    assert reg.obter(c.id).veredito["prova"]["entradas"]["origem"] == "revisor_x"      # a prova persiste junto da candidata


def test_b4_ciclo_completo_sem_entradas_registra_rejeicao_nunca_candidata_aprovada():
    reg = CA.RegistroCandidatas()
    c = CA.ciclo_completo(Engenheiro(GeradorSimulado(BOM)), reg, PROJETO, ERRO, CASOS)
    assert isinstance(c, CA.Candidata) and c.estado == "REJEITADA_REGISTRADA"


def test_b4_registro_recusa_revisor_igual_ao_autor_normalizado(proposta):
    p = proposta
    assert reg_recusa(p, p.autor.upper() + " ")


def reg_recusa(p, rid):
    return CA.RegistroCandidatas().registrar(p, RV.revisar(p, rid, ENT_REV), rid).startswith("RECUSADO")
