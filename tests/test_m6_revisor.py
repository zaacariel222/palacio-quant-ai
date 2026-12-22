"""M6 (revisor independente): defeitos do revisor legado fechados com teste vermelho antes / verde depois.
Local, sem rede, sem chamada paga. Fixtures reaproveitadas de test_fase24o_autonomo (não modificado)."""
import dataclasses

import pytest

from palacio.autonomo import niveis as N, revisor as RV
from palacio.autonomo.engenheiro import Engenheiro
from test_fase24o_autonomo import BOM, ENT_REV, ERRO, PROJETO, GeradorSimulado, investigar


@pytest.fixture(scope="module")
def proposta():
    return investigar(BOM)


# ------------------------------------------------------------------ legado: homoglifos
def test_homoglifo_cirilico_nao_burla_revisor_diferente_do_autor(proposta):
    p = proposta
    falso = p.autor.replace("o", "\u043e").replace("e", "\u0435")          # o/e cirílicos: visualmente idêntico ao autor
    assert falso != p.autor
    assert N.normalizar_id(falso) == N.normalizar_id(p.autor)               # unificados
    v = RV.revisar(p, revisor_id=falso, entradas=dataclasses.replace(ENT_REV, origem=falso))
    assert not v.aprovada and not v.criterios["independencia"][0]


def test_id_com_alfabetos_misturados_e_rejeitado(proposta):
    misto = "revis\u043er_independente"                                     # 'o' cirílico no meio de texto latino
    v = RV.revisar(proposta, revisor_id=misto, entradas=dataclasses.replace(ENT_REV, origem=misto))
    assert not v.aprovada and not v.criterios["independencia"][0]
    assert "alfabeto" in v.criterios["independencia"][1]


def test_grego_tambem_e_unificado():
    assert N.normalizar_id("\u03bfp\u03b5rador") == N.normalizar_id("operador")      # omicron, epsilon gregos


# ------------------------------------------------------------------ legado: testes triviais
@pytest.mark.parametrize("fonte", [
    "def test_x():\n    assert True\n",
    "def test_x():\n    pass\n",
    "import calc\n\n\ndef test_x():\n    calc.media([1])\n",                                   # sem asserts
    "import calc\n\n\ndef test_x():\n    assert 1 == 1\n",
    "import calc\n\n\ndef test_x():\n    x = calc.media([2])\n    assert x == x\n",             # tautologia
    "def test_x():\n    assert 3 == 3\n",                                                       # não importa o módulo
    "import calc\n\n\ndef test_x():\n    assert len([1]) == 1\n",                              # importa mas não exercita
    "import calc\nimport pytest\n\n\n@pytest.mark.skip\ndef test_x():\n    assert calc.media([2]) == 2\n",
    "import calc\n\n\ndef test_x():\n    try:\n        assert calc.media([2]) == 99\n    except Exception:\n        pass\n",
])
def test_teste_trivial_do_revisor_nao_conta_como_independencia(proposta, fonte):
    ent = RV.EntradasRevisor(origem="revisor_independente", testes={"test_rev_trivial.py": fonte}, casos_dourados=("calc.media([2, 4])",))
    v = RV.revisar(proposta, entradas=ent)
    assert not v.aprovada
    assert not v.criterios["testes_do_revisor_substantivos"][0]


def test_teste_substantivo_continua_aprovado(proposta):
    assert RV.revisar(proposta, entradas=ENT_REV).aprovada


# ------------------------------------------------------------------ legado: caminho proibido vira veredito
@pytest.mark.parametrize("nome", ["config/test_rev.py", ".env", "src/palacio/risk/test_x.py", "../fora/test_x.py"])
def test_teste_do_revisor_em_caminho_proibido_e_veredito_reprovado_nao_excecao(proposta, nome):
    ent = RV.EntradasRevisor(origem="revisor_independente", testes={nome: "import calc\n\n\ndef test_x():\n    assert calc.media([2]) == 2\n"})
    v = RV.revisar(proposta, entradas=ent)                                  # não pode levantar CaminhoProibido
    assert not v.aprovada and "caminho" in v.motivo.lower()


def test_teste_de_reproducao_do_gerador_em_caminho_proibido_na_proposta_vira_reprovado(proposta):
    p = dataclasses.replace(proposta, teste_reproducao={"config/test_repro.py": "x"})
    v = RV.revisar(p, entradas=ENT_REV)
    assert not v.aprovada
