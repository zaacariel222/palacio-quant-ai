"""Testes do cálculo local do piloto A/E (sem rede, sem chamada paga, sem holdout)."""
import importlib.util
import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("piloto_ae_poder", RAIZ / "research" / "homologacao" / "piloto_ae_poder.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)
JSON = RAIZ / "docs" / "homologacao" / "dados" / "piloto_ae_poder.json"


def test_mcnemar_exato_valores_conhecidos():
    assert M.mcnemar_exato_p(0, 0) == 1.0
    assert M.mcnemar_exato_p(5, 5) == 1.0
    assert M.mcnemar_exato_p(10, 0) == pytest.approx(2 / 1024)
    assert M.mcnemar_exato_p(8, 2) == pytest.approx(2 * (1 + 10 + 45) / 1024)


def test_poder_mcnemar_exato_propriedades():
    # sob efeito nulo, a taxa de rejeição exata não passa de alpha
    assert M.poder_mcnemar(100, 0.3, 0.0, 0.05) <= 0.05 + 1e-9
    # cresce com n e com o efeito
    assert M.poder_mcnemar(150, 0.3, 0.15, 0.05) > M.poder_mcnemar(60, 0.3, 0.15, 0.05)
    assert M.poder_mcnemar(100, 0.3, 0.20, 0.05) > M.poder_mcnemar(100, 0.3, 0.05, 0.05)
    # caso extremo verificável à mão: todos discordantes a favor, n=10 => p=2/1024 <= 0,05
    assert M.poder_mcnemar(10, 1.0, 1.0, 0.05) == pytest.approx(1.0)
    with pytest.raises(ValueError):
        M.poder_mcnemar(10, 0.1, 0.2, 0.05)


def test_troca_de_sinais_p_minimo_e_exato():
    # 11 grupos todos positivos: p bilateral mínimo = 2/2048
    p = M.p_valor_troca_sinais([1.0] * 11)[0]
    assert p == pytest.approx(2 / 2048)
    # soma zero: p = 1
    assert M.p_valor_troca_sinais([1.0, -1.0, 0.0])[0] == 1.0


def test_troca_de_sinais_sem_efeito_nao_passa_de_alpha():
    r = M.poder_troca_sinais(M.GRUPOS_TESTE, 0.15, 0.15, 3, False, 2000, (0.05,), 7)
    assert r["taxa_p_menor_alpha_sem_exigir_media"]["0.05"] <= 0.07


def test_poder_cresce_com_efeito_e_e_deterministico():
    r1 = M.poder_troca_sinais(M.GRUPOS_TESTE, 0.25, 0.05, 3, False, 1000, (0.05,), 11)
    r2 = M.poder_troca_sinais(M.GRUPOS_TESTE, 0.25, 0.05, 3, False, 1000, (0.05,), 11)
    assert r1 == r2
    fraco = M.poder_troca_sinais(M.GRUPOS_TESTE, 0.10, 0.05, 3, False, 1000, (0.05,), 11)
    assert r1["poder"]["0.05"] > fraco["poder"]["0.05"]


def _tabela():
    try:
        return M.tabela_custos()
    except Exception as e:  # pragma: no cover
        pytest.skip(f"código congelado indisponível: {e}")


def test_reproduz_custo_do_protocolo_congelado():
    tab = _tabela()
    base = M.custo_cenario(tab)
    proto = json.loads((RAIZ / "research/fase24/experimento_ae/protocolo.json").read_text(encoding="utf-8"))["opcoes"]["piloto_3_agentes"]
    assert base["chamadas"] == proto["chamadas_maximas"]
    assert base["pior_caso_usd"] == pytest.approx(proto["pior_caso_usd"], abs=0.005)
    assert base["esperado_usd"] == pytest.approx(proto["custo_esperado_usd"], abs=0.005)


def test_alternativas_que_cabem_no_teto_nominal():
    tab = _tabela()
    base = M.custo_cenario(tab)["pior_caso_usd"]
    assert base > M.TETO_ABSOLUTO_USD
    um_agente = M.custo_cenario(tab, agentes=("MAGNUS",))
    assert um_agente["pior_caso_usd"] <= M.TETO_ABSOLUTO_USD
    # saída menor sempre reduz o pior caso; menos agentes também
    assert M.custo_cenario(tab, max_tokens=450)["pior_caso_usd"] < base
    assert M.custo_cenario(tab, agentes=("MAGNUS", "CHALLENGER"))["pior_caso_usd"] < base


def test_guarda_real_nunca_deixa_o_gasto_passar_do_teto():
    _tabela()
    for k in (None, 3.0):
        r = M.simular_guarda(k)
        assert r["gasto_usd"] <= M.TETO_ABSOLUTO_USD + 1e-9
        assert r["gasto_dentro_do_teto"]


def test_json_gravado_e_coerente_e_nao_contem_holdout_nem_segredo():
    if not JSON.exists():
        pytest.skip("JSON ainda não gerado")
    txt = JSON.read_text(encoding="utf-8")
    d = json.loads(txt)
    assert "24t-HOLDOUT" not in txt and "24T-HOLDOUT" not in txt.upper()
    assert "sk-ant" not in txt
    assert d["protocolo_original"]["teto_autorizado_usd"] == 0.5
    assert all(g["gasto_usd"] <= 0.5 + 1e-9 for g in d["simulacao_da_guarda"])
    assert any(a["pior_caso_cabe_no_teto"] for a in d["alternativas"])
    assert not d["alternativas"][0]["exige_novo_pre_registro"]
    assert all(a["exige_novo_pre_registro"] for a in d["alternativas"][1:])
