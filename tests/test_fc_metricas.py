"""Testes do motor unificado da Controladoria (fc_metricas). Sem rede, sem dados externos."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research/homologacao/controladoria"))
import fc_metricas as M  # noqa: E402

NC = M.NaoCalculavel


def test_nc_nao_e_numero():
    x = M.sharpe([0.01] * 40, 365)
    assert isinstance(x, NC) and not x
    with pytest.raises(TypeError):
        float(x)
    assert M.para_json(x)["status"] == "NÃO CALCULÁVEL"
    assert M.para_json(float("inf"))["status"] == "NÃO CALCULÁVEL"
    assert M.para_json(float("nan"))["status"] == "NÃO CALCULÁVEL"


def test_zero_trades():
    for f in (M.taxa_acerto, M.expectativa, M.profit_factor, M.lucro_absoluto):
        assert isinstance(f([]), NC)
    assert M.resumo_operacoes([])["n"] == 0


def test_sem_perdas_profit_factor_e_sortino_nc():
    assert isinstance(M.profit_factor([1, 2, 3]), NC)
    r = np.abs(np.sin(np.arange(60))) / 100 + 0.001
    assert isinstance(M.sortino(r, 365), NC)
    assert M.taxa_acerto([1, 2, 3]) == 1.0


def test_profit_factor_valor():
    assert M.profit_factor([10, -5, -5, 5]) == pytest.approx(1.5)
    assert M.expectativa([10, -5, -5, 5]) == pytest.approx(1.25)


def test_variancia_zero_e_serie_curta():
    assert isinstance(M.sharpe([0.0] * 100, 365), NC)
    assert isinstance(M.sharpe([0.01, 0.02, -0.01], 365), NC)          # amostra < 30
    assert isinstance(M.sharpe(np.random.default_rng(1).normal(0, .01, 100), 0), NC)   # sem anualização
    assert isinstance(M.psr([0.01] * 50), NC)
    assert isinstance(M.psr([0.01, 0.0]), NC)


def test_sharpe_anualizacao_exata():
    r = np.array([0.01, -0.005, 0.02, 0.0, 0.004] * 8)
    s1 = M.sharpe(r, 1)
    assert M.sharpe(r, 365) == pytest.approx(s1 * math.sqrt(365))
    assert M.sharpe(r, 252) == pytest.approx(s1 * math.sqrt(252))


def test_nan_inf_rejeitados():
    r = np.array([0.01] * 40 + [float("nan")])
    assert isinstance(M.sharpe(r, 365), NC)
    assert isinstance(M.drawdown([1, float("inf"), 2]), NC)


def test_drawdown_e_recuperacao():
    eq = [100, 110, 99, 88, 100, 110, 115]
    d = M.drawdown(eq)
    assert d["max_drawdown"] == pytest.approx(88 / 110 - 1)
    assert d["indice_pico"] == 1 and d["indice_fundo"] == 3
    assert d["recuperado"] and d["recuperacao_obs_do_fundo"] == 2
    assert d["duracao_max_submersa_obs"] == 3
    assert M.ulcer_index(eq) > 0


def test_drawdown_nao_recuperado_e_sem_drawdown():
    d = M.drawdown([100, 120, 90, 95])
    assert d["recuperado"] is False and d["recuperacao_obs_do_fundo"] is None and d["submerso_no_fim"]
    d2 = M.drawdown([100, 101, 102])
    assert d2["max_drawdown"] == 0 and d2["recuperado"] is True
    assert isinstance(M.calmar(list(np.linspace(100, 150, 60)), 365), NC)            # sem drawdown
    assert isinstance(M.drawdown([100]), NC)
    assert M.drawdown([100, 0, 50])["marcador"] == "RUINA"      # B3: ruína é -100%, não NÃO CALCULÁVEL


def test_cagr():
    assert M.cagr(100, 200, 365) == pytest.approx(1.0)
    assert M.cagr(100, 400, 730) == pytest.approx(1.0)
    assert isinstance(M.cagr(100, 150, 10), NC)                            # janela curta não é anualizada
    assert M.cagr(100, 0, 365) == -1.0
    assert isinstance(M.cagr(0, 10, 365), NC)


def test_calmar_valor():
    eq = list(np.linspace(100, 150, 200)) + list(np.linspace(150, 120, 50)) + list(np.linspace(120, 200, 115))
    c = M.calmar(eq, 365)
    d = M.drawdown(eq)["max_drawdown"]
    assert c == pytest.approx(M.cagr(100, eq[-1], len(eq) - 1) / abs(d))


def test_retorno_bruto_liquido_e_capital():
    x = M.retorno_bruto_liquido(-135.58, 607.93, 10000)
    assert x["lucro_liquido"] == pytest.approx(-743.51)
    assert x["retorno_liquido"] == pytest.approx(-0.074351)
    assert isinstance(M.retorno(5, 0), NC)


def test_turnover_e_exposicao():
    assert M.turnover(20000, 10000)["turnover_periodo"] == 2.0
    assert "turnover_anualizado" not in M.turnover(20000, 10000, 10)
    assert M.turnover(20000, 10000, 365)["turnover_anualizado"] == pytest.approx(2.0)
    assert isinstance(M.turnover(1, 0), NC)
    assert M.exposicao_media([0, 0.5, 1]) == pytest.approx(0.5)


def test_psr_ruido_vs_sinal():
    rng = np.random.default_rng(7)
    ruido = rng.normal(0, 0.01, 500)
    sinal = rng.normal(0.003, 0.01, 500)
    assert M.psr(sinal) > 0.99
    assert 0.0 < M.psr(ruido) < 0.99
    assert M.psr(sinal, sr_ref_por_periodo=0.5) < 0.01


def test_dsr_pune_tentativas():
    rng = np.random.default_rng(3)
    r = rng.normal(0.0008, 0.01, 400)
    d1 = M.dsr(r, 2)
    d2 = M.dsr(r, 500)
    assert d2["dsr"] < d1["dsr"]
    assert "premissa" in d1["premissa_variancia"] or "1/(T-1)" in d1["premissa_variancia"]
    assert isinstance(M.dsr(r, 1), NC)
    assert isinstance(M.dsr(r[:10], 5), NC)
    assert M.dsr(r, 50, var_sr_tentativas=1e-4)["premissa_variancia"] == "informada"


def test_pbo_ruido_alto_e_sinal_baixo():
    rng = np.random.default_rng(11)
    ruido = rng.normal(0, 0.01, (800, 20))
    p = M.pbo_cscv(ruido, n_blocos=8)
    assert 0.3 < p["pbo"] < 0.7                                         # ruído puro: ~0,5
    forte = ruido.copy()
    forte[:, 3] += 0.004                                                # uma configuração realmente melhor
    q = M.pbo_cscv(forte, n_blocos=8)
    assert q["pbo"] < 0.1
    assert M.pbo_cscv(ruido, n_blocos=8) == p                            # determinístico


def test_pbo_nc():
    assert isinstance(M.pbo_cscv(np.zeros((100, 1))), NC)
    assert isinstance(M.pbo_cscv(np.zeros((10, 5)), n_blocos=16), NC)
    assert isinstance(M.pbo_cscv(np.ones(10)), NC)
    assert isinstance(M.pbo_cscv(np.random.default_rng(0).normal(size=(400, 3)), n_blocos=30), NC)  # combinações demais
    x = np.random.default_rng(0).normal(size=(400, 3)); x[0, 0] = np.nan
    assert isinstance(M.pbo_cscv(x), NC)


def test_resumo_serie_equity_constante_e_curta():
    r = M.resumo_serie([100.0] * 60)
    assert isinstance(r["sharpe"], NC) and isinstance(r["calmar"], NC) and isinstance(r["psr_vs_0"], NC)
    assert r["lucro_liquido"] == 0
    r2 = M.resumo_serie([100, 101])
    assert isinstance(r2["sharpe"], NC) and isinstance(r2["cagr"], NC)
    r3 = M.resumo_serie([100])
    assert isinstance(r3["sharpe"], NC)
