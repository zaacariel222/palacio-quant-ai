import importlib.util
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("amostra_minima", RAIZ / "research" / "homologacao" / "amostra_minima.py")
M = importlib.util.module_from_spec(_s)
_s.loader.exec_module(M)


def test_anos_para_detectar_valor_de_referencia_e_escala():
    # (1,645 + 0,8416)^2 / 1 = 6,18 anos para Sharpe 1
    assert M.anos_para_detectar(1.0, 0.05) == pytest.approx(6.183, abs=0.01)
    # dobrar o Sharpe divide o tempo por 4
    assert M.anos_para_detectar(2.0, 0.05) == pytest.approx(M.anos_para_detectar(1.0, 0.05) / 4)
    assert M.anos_para_detectar(1.0, 0.05 / 6) > M.anos_para_detectar(1.0, 0.05)


def test_sharpe_maximo_esperado_cresce_com_tentativas_e_cai_com_o_tempo():
    assert M.sharpe_maximo_esperado(1, 1.0) == 0.0
    assert M.sharpe_maximo_esperado(136, 1.0) > M.sharpe_maximo_esperado(6, 1.0)
    assert M.sharpe_maximo_esperado(136, 0.5) > M.sharpe_maximo_esperado(136, 2.0)
    # ordem de grandeza conferida à mão: ~2,6 desvios-padrão (1/raiz(T)) para N=136
    assert M.sharpe_maximo_esperado(136, 1.0) == pytest.approx(2.64, abs=0.03)


def test_dsr_a_favor_e_contra():
    assert M.sharpe_deflacionado(2.0, 0.5, 136) < 0.5          # 180 dias, Sharpe 2: não supera o acaso do melhor de 136
    assert M.sharpe_deflacionado(6.0, 2.0, 136) > 0.95         # Sharpe muito alto por 2 anos supera
    assert M.sharpe_deflacionado(2.0, 2.0, 1) > M.sharpe_deflacionado(2.0, 2.0, 136)


def test_tabela_nao_tem_dado_financeiro():
    t = M.tabela()
    assert t["n_testes_com_novas_hipoteses"] == 142
    assert "NÃO é resultado de mercado" in t["aviso"]
