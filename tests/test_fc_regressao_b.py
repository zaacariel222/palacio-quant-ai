"""Regressão dos achados B1–B7 da revisão independente da controladoria financeira (cada teste falhava antes da correção)."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

AQUI = Path(__file__).resolve().parents[1] / "research/homologacao/controladoria"
sys.path.insert(0, str(AQUI))
import fc_central as CEN  # noqa: E402
import fc_constantes as CT  # noqa: E402
import fc_decomposicao as DEC  # noqa: E402
import fc_economia as ECO  # noqa: E402
import fc_metricas as M  # noqa: E402

NC = M.NaoCalculavel


# ---- B1
@pytest.mark.parametrize("c", [0.01, 0.1, 0.3, -0.02, 0.0123456789])
def test_b1_psr_dsr_serie_constante_nao_calculavel(c):
    r = [c] * 60
    assert isinstance(M.sharpe(r, 365), NC)
    assert isinstance(M.psr(r), NC)
    assert isinstance(M.dsr(r, 10), NC)


# ---- B2
def test_b2_entradas_nao_finitas_e_invalidas():
    assert isinstance(M.cagr(100.0, float("nan"), 100), NC)
    assert isinstance(M.cagr(100.0, float("inf"), 100), NC)
    assert isinstance(M.cagr(100.0, 110.0, float("nan")), NC)
    assert isinstance(M.turnover(float("nan"), 100.0), NC)
    assert isinstance(M.turnover(float("inf"), 100.0, 100), NC)
    assert isinstance(M.turnover(10.0, float("inf")), NC)
    assert isinstance(M.sharpe([0.1, -0.2, 0.3], 365, min_obs=1), NC)
    assert isinstance(M.sharpe([0.1], 365, min_obs=1), NC)
    assert isinstance(M.sortino([0.1, -0.2, 0.3], 365, min_obs=0), NC)
    assert isinstance(M.psr([0.1, -0.2, 0.3], min_obs=1), NC)
    assert isinstance(M.sharpe([0.1, -0.2, 0.3] * 20, float("nan")), NC)
    assert isinstance(M.sharpe([0.1, -0.2, 0.3] * 20, float("inf")), NC)


def test_b2_calmar_periodos_ano_invalido():
    eq = np.linspace(100, 120, 60) * (1 + 0.01 * np.sin(np.arange(60)))
    for pa in (0, -5, float("nan"), float("inf")):
        r = M.calmar(eq, pa)                # não pode levantar ZeroDivisionError
        assert isinstance(r, NC) and r.motivo
    assert isinstance(M.calmar(eq, 365, dias=float("nan")), NC)
    c = M.calmar(eq, 365)
    assert not isinstance(c, NC) or c.motivo


# ---- B3
def test_b3_ruina_drawdown_menos_100_com_marcador():
    eq = [100.0, 110.0, 80.0, 0.0, 0.0, 0.0]
    d = M.drawdown(eq)
    assert isinstance(d, dict) and d["max_drawdown"] == -1.0 and d["marcador"] == "RUINA" and d["ruina"] and not d["recuperado"]
    assert d["indice_ruina"] == 3 and d["indice_pico"] == 1
    d2 = M.drawdown([100.0, 50.0, -10.0, -10.0])
    assert d2["max_drawdown"] == -1.0 and d2["marcador"] == "RUINA"
    for f in (M.ulcer_index, lambda e: M.calmar(e, 365)):
        x = f(eq)
        assert isinstance(x, NC) and "RUINA" in x.motivo
    r = M.retornos_de_equity(eq)
    assert isinstance(r, NC) and "RUINA" in r.motivo
    s = M.resumo_serie(eq + [0.0] * 40)
    assert s["drawdown"]["max_drawdown"] == -1.0 and s["drawdown"]["marcador"] == "RUINA"
    for k in ("sharpe", "sortino", "calmar", "psr_vs_0"):
        assert isinstance(s[k], NC) and "RUINA" in s[k].motivo
    assert M.cagr(100.0, 0.0, 365) == -1.0
    assert M.drawdown([0.0, 1.0, 2.0]) is not None and isinstance(M.drawdown([0.0, 1.0, 2.0]), NC)   # equity inicial inválida segue NC


# ---- B4
def test_b4_formatacao_segura_de_nc():
    for x in (NC("motivo X"), {"status": "NÃO CALCULÁVEL", "motivo": "motivo X"}, float("nan"), float("inf")):
        t = CEN.fmt(x)
        assert "NÃO CALCULÁVEL" in t
    assert CEN.fmt(1.2345, ".2f") == "1.23"


def _central_com(mod):
    c = CEN.montar()
    mod(c)
    return CEN.md(c)


def test_b4_md_nao_quebra_com_metricas_nc_e_ruina():
    def mod(c):
        for k in ("sharpe", "sortino", "calmar", "psr_vs_0", "ulcer"):
            c["metricas_curva"][k] = NC("sem dado")
        c["risco_e_recuperacao"]["ulcer_pct"] = NC("sem dado")
        c["metricas_por_operacao"]["profit_factor"] = NC("sem perdas")
        c["metricas_por_operacao"]["taxa_acerto"] = NC("zero operações")
        c["risco_e_recuperacao"]["drawdown"] = M.drawdown([100.0, 50.0, 0.0, 0.0])
    t = _central_com(mod)
    assert "RUINA" in t and "NÃO CALCULÁVEL (sem dado)" in t


def test_b4_textos_derivados_dos_numeros():
    assert "NÃO recuperou" in CEN._leitura_recuperacao({"recuperado": False, "submerso_no_fim": True})
    assert "recuperou o pico" in CEN._leitura_recuperacao({"recuperado": True, "submerso_no_fim": False})
    assert "superou o caixa" in CEN._leitura_comparacao(5.0, {"a": -10.0})
    assert "NÃO perdeu menos" in CEN._leitura_comparacao(-60.0, {"a": -10.0})
    t = _central_com(lambda c: c["evidencia_estatistica"]["bruto_por_operacao_bootstrap"].update({"ic95": [0.5, 2.0]}))
    assert "NÃO inclui zero" in t


# ---- B5
def test_b5_nao_demonstrado_em_vez_de_nao_existe():
    r = DEC.estresse(-135.58, 405.29, 202.64, 10_000.0, ic95_bruto_por_operacao=[-1.45, 0.85], n_operacoes=429)
    ce = r["custo_maximo_suportavel"]
    assert ce["status"] == "NÃO DEMONSTRADO" and "NÃO EXISTE" not in json.dumps(ce, ensure_ascii=False)
    assert ce["estimativa_pontual_bruto_sobre_custo"] == pytest.approx(-0.223, abs=1e-3)
    assert ce["ic95_bruto_por_operacao_usd"] == [-1.45, 0.85] and ce["bruto_distinguivel_de_zero"] is False


def test_b5_saidas_geradas_sem_nao_existe():
    for nome in ("central_financeira.json", "decomposicao_estresse.json"):
        j = json.loads((AQUI / nome).read_text("utf-8"))
        txt = json.dumps(j, ensure_ascii=False)
        assert '"NÃO EXISTE"' not in txt
    d = json.loads((AQUI / "decomposicao_estresse.json").read_text("utf-8"))
    assert d["estresse_de_custos"]["custo_maximo_suportavel"]["status"] == "NÃO DEMONSTRADO"
    raiz = AQUI.parents[2]
    for md in ("docs/homologacao/CENTRAL_FINANCEIRA.md", "docs/homologacao/CONTROLADORIA_RESPOSTAS.md"):
        t = (raiz / md).read_text("utf-8")
        assert "máximo suportável: **NÃO EXISTE" not in t and "suportável: NÃO EXISTE" not in t


# ---- B6
def test_b6_constantes_centralizadas_e_rotulo_nao_conservador():
    assert CT.SLIP_MEDIDO_MAXIMO_LADO < CT.SLIP_SIMULADOR_LADO       # medido é MENOR que a premissa => otimista
    assert not any("conservador" in k for k in CT.SLIP_LADO)
    assert not any("conservador" in k for k in ECO.SLIP_LADO)
    assert ECO.SLIP_LADO is CT.SLIP_LADO and ECO.TAXA_LADO == CT.TAXA_LADO
    e = ECO.gerar()
    chaves = e["por_capital"][0]["cenarios"]["A_comprovado_regras"]["equilibrio_retorno_bruto_mensal_pct"]
    assert {CT.ROTULO_SLIP_1BP, CT.ROTULO_SLIP_1_2BPS, CT.ROTULO_SLIP_SIM} <= set(chaves)
    assert chaves[CT.ROTULO_SLIP_1BP] < chaves[CT.ROTULO_SLIP_1_2BPS] < chaves[CT.ROTULO_SLIP_SIM]


def test_b6_contrafactual_nos_dois_valores():
    d = json.loads((AQUI / "decomposicao_estresse.json").read_text("utf-8"))["contrafactuais_isolados_NAO_SOMAR"]
    a = d["slippage_medido_otimista_1bp_por_lado_e_taxa_oficial"]
    b = d["slippage_medido_otimista_1,2bps_por_lado_e_taxa_oficial"]
    assert b < a < d["taxa_zero_so"] or b < a


# ---- B7
def test_b7_pbo_empates_rank_medio_e_variancia_zero():
    rng = np.random.default_rng(1)
    t = 320
    base = rng.normal(0, 0.01, (t, 1))
    m = np.hstack([base, base.copy(), base.copy()])         # colunas idênticas: empate total fora da amostra
    r = M.pbo_cscv(m, n_blocos=8)
    # com empate total o rank médio é o meio => logit ~ 0 (pbo definido), e NÃO "pior rank" (pbo = 0 ou 1 por viés)
    assert isinstance(r, dict) and r["logit_mediano"] == pytest.approx(0.0, abs=1e-9)
    m2 = np.hstack([rng.normal(0, 0.01, (t, 3)), np.full((t, 1), 0.001)])
    r2 = M.pbo_cscv(m2, n_blocos=8)
    assert isinstance(r2, dict) and r2["colunas_variancia_zero_global"] == 1 and r2["divisoes_com_coluna_excluida"] > 0
    # coluna constante NÃO pode ser "melhor" nem "pior" por Sharpe artificial 0: resultado igual ao sem a coluna
    r3 = M.pbo_cscv(m2[:, :3], n_blocos=8)
    assert r2["pbo"] == pytest.approx(r3["pbo"]) and r2["logit_mediano"] == pytest.approx(r3["logit_mediano"])
    assert isinstance(M.pbo_cscv(np.hstack([np.full((t, 1), 0.001), np.full((t, 1), 0.002)]), n_blocos=8), NC)


# ---- M5 (revisao adversarial independente): furos de entrada nao finita/zero que as correcoes B1-B7 deixaram
def _serie(n=60):
    return np.linspace(100, 130, n) * (1 + 0.01 * np.sin(np.arange(n)))


@pytest.mark.parametrize("pa", [0, 0.0, -3, float("nan"), float("inf"), 1e-300])
def test_m5_resumo_serie_periodos_ano_invalido_nao_levanta(pa):
    s = M.resumo_serie(_serie(), periodos_ano=pa)          # antes: ZeroDivisionError com 0
    for k in ("cagr", "sharpe", "sortino", "calmar"):
        assert isinstance(s[k], NC) and s[k].motivo
    assert isinstance(s["drawdown"], dict)                  # o que independe de periodos_ano segue calculado


def test_m5_psr_sr_ref_nao_finito():
    r = np.random.default_rng(3).normal(0.001, 0.01, 120)
    for ref in (float("nan"), float("inf"), -float("inf")):
        assert isinstance(M.psr(r, ref), NC)
    assert not isinstance(M.psr(r, 0.0), NC)


def test_m5_dsr_n_tentativas_nao_finito_ou_absurdo():
    r = np.random.default_rng(3).normal(0.001, 0.01, 120)
    for n in (float("nan"), float("inf"), 10 ** 300, 1e20):
        assert isinstance(M.dsr(r, n), NC)                 # antes: dict com nan ou StatisticsError
    assert isinstance(M.sharpe_maximo_esperado(float("nan"), 0.01), NC)
    assert isinstance(M.sharpe_maximo_esperado(10, float("nan")), NC)
    assert isinstance(M.dsr(r, 10), dict)


def test_m5_cagr_overflow_nao_levanta():
    assert isinstance(M.cagr(1.0, 1e300, 30), NC)           # antes: OverflowError
    assert M.cagr(100.0, 110.0, 365) == pytest.approx(0.10)  # caso normal inalterado


def test_m5_calmar_periodos_ano_minusculo_nc():
    assert isinstance(M.calmar(_serie(), 1e-300), NC)       # antes: 0.0 sem sentido
    assert isinstance(M.calmar(_serie(), 1e12), NC)
    assert not isinstance(M.calmar(_serie(), 365), NC) or M.calmar(_serie(), 365).motivo
