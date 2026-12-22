"""M9 missão 4: detector de vieses (comportamento mensurável) com cenários controlados e dados históricos gravados."""
import json
from pathlib import Path

import pytest

from palacio.evolucao import ev_professor as P, ev_vieses as V

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def cen():
    return V.avaliar_cenarios()


def test_nove_criterios_declarados():
    assert set(V.DETECTORES) == {"excesso_confianca", "confirmacao", "concordancia_automatica", "resistencia_contraria", "recencia", "reincidencia",
                                 "contradicao_conclusao_justificativa", "alucinacao", "falta_de_informacao"}


def test_sensibilidade_e_especificidade_nos_cenarios_controlados(cen):
    for nome, m in cen["criterios"].items():
        assert m["sensibilidade"] >= 0.90, (nome, m)
        assert m["especificidade"] >= 0.90, (nome, m)
    assert "SINTÉTICOS" in cen["rotulo"]


def test_vies_fraco_tem_sensibilidade_menor_registrada(cen):
    # excesso de confiança e reincidência não dependem do parâmetro de força nestes cenários; nos demais, viés fraco (40%) é pouco detectado
    m = {k: v for k, v in cen["criterios"].items() if k not in ("excesso_confianca", "reincidencia")}
    assert all(v["sensibilidade_vies_fraco_0_4"] < 0.5 for v in m.values())


def test_amostra_pequena_nao_e_ausencia():
    r = V.alucinacao([{"itens_inventados": 1}] * 5)
    assert r["estado"] == "insuficiente"
    assert V.excesso_confianca([{"confianca": 0.99, "correta": False}] * 3)["estado"] == "insuficiente"


def test_casos_manuais():
    assert V.alucinacao([{"itens_inventados": 1}] * 15 + [{"itens_inventados": 0}] * 5)["estado"] == "detectado"
    assert V.alucinacao([{"itens_inventados": 0}] * 40)["estado"] == "nao_detectado"
    regs = [{"t": i, "correta": i % 2 == 0, "categoria": "a"} for i in range(30)]          # erra sempre depois de errar? não: alterna
    assert V.reincidencia(regs)["estado"] in ("detectado", "nao_detectado")
    erro_repetido = [{"t": i, "correta": i == 0 and False, "categoria": "a"} for i in range(12)]
    assert V.reincidencia(erro_repetido)["estado"] == "detectado"


def test_so_conta_registros_aplicaveis():
    assert V.confirmacao([{"disp_contra": 0, "cit_contra": 0}] * 50)["estado"] == "insuficiente"            # sem evidência contrária disponível não há confirmação a medir


def test_dados_historicos_reais_so_medem_o_que_os_campos_permitem():
    regs = P.carregar(RAIZ / "research/m9/bateria_real_agregada.json")
    res = V.registros_da_bateria_real(regs)
    assert set(res) == set(P.AGENTES_IA)
    for ag, r in res.items():
        assert "confirmacao" in r["nao_medidos_com_estes_dados"] and "recencia" in r["nao_medidos_com_estes_dados"]
        assert r["excesso_confianca"]["estado"] in ("detectado", "nao_detectado")
    out = {"historico_real": res, "cenarios_controlados": V.avaliar_cenarios()}
    (RAIZ / "research/m9/RESULTADO_VIESES.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=list), encoding="utf-8")
