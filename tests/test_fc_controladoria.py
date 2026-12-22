"""Testes da Controladoria Financeira: auditoria das 429 operações, decomposição, estresse, economia, benchmark causal e central. Sem rede."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "research/homologacao/controladoria"))
import fc_auditoria_429 as AUD  # noqa: E402
import fc_decomposicao as DEC  # noqa: E402
import fc_economia as ECO  # noqa: E402
import fc_metricas as M  # noqa: E402

pytestmark = pytest.mark.skipif(not AUD.OPS.exists(), reason="registro das 429 operações ausente")


@pytest.fixture(scope="module")
def fontes():
    return AUD.carregar()


def test_auditoria_totais_conferem(fontes):
    a = AUD.auditar(*fontes)
    assert all(v["confere"] for v in a["totais"].values())
    assert a["identidade_bruto_menos_custos"]["confere"]
    assert a["recomputo_por_operacao_ok"]
    assert a["duplicidade"]["entradas_duplicadas_(ativo,hora)"] == 0
    assert a["sobreposicao_mesmo_ativo"]["n"] == 0
    assert a["caixa_vs_curva_diaria"]["dias_divergentes"] == 0 and a["caixa_vs_curva_diaria"]["final_confere"]
    assert a["mtm_drawdown_curva_diaria"]["confere"]


def test_auditoria_detecta_adulteracao(fontes):
    ops, comp = json.loads(json.dumps(fontes[0])), fontes[1]
    ops["operacoes"][10]["taxa_saida"] += 5.0          # custo inflado em US$ 5
    a = AUD.auditar(ops, comp)
    assert not a["recomputo_por_operacao_ok"]
    assert not a["totais"]["taxas"]["confere"]


def test_auditoria_detecta_duplicata(fontes):
    ops = json.loads(json.dumps(fontes[0]))
    ops["operacoes"].append(dict(ops["operacoes"][0]))
    a = AUD.auditar(ops, fontes[1])
    assert a["duplicidade"]["entradas_duplicadas_(ativo,hora)"] == 1
    assert not a["totais"]["n"]["confere"]


def test_decomposicao_identidade_e_estresse(fontes):
    d = DEC.decompor(*fontes)
    i = d["identidade_exata"]
    assert i["liquido"] == pytest.approx(i["bruto"] + i["taxas"] + i["slippage"], abs=0.011)
    g = {x["multiplo_dos_custos_oficiais"]: x for x in d["estresse_de_custos"]["grade"]}
    assert set(g) == {0.0, 0.5, 1.0, 1.5, 2.0, 3.0}
    assert g[0.0]["liquido"] == pytest.approx(-135.58, abs=0.01)
    assert g[1.0]["liquido"] == pytest.approx(-743.51, abs=0.02)
    # linearidade
    assert g[2.0]["liquido"] - g[1.0]["liquido"] == pytest.approx(g[1.0]["liquido"] - g[0.0]["liquido"], abs=0.02)
    assert d["estresse_de_custos"]["custo_maximo_suportavel"]["status"] == "NÃO DEMONSTRADO"
    ci = d["perderia_dinheiro_com_custo_zero"]["bootstrap_bruto_por_operacao_usd"]["ic95"]
    assert ci[0] < 0 < ci[1]                         # bruto indistinguível de zero


def test_breakeven_existe_quando_bruto_positivo():
    r = DEC.estresse(100.0, 40.0, 10.0, 10_000.0)
    assert r["custo_maximo_suportavel"]["status"] == "EXISTE" and r["custo_maximo_suportavel"]["multiplo"] == pytest.approx(2.0)


def test_particoes_somam_total(fontes):
    d = DEC.decompor(*fontes)
    for k in ("por_ativo", "por_tipo_entrada", "por_trimestre"):
        assert sum(v["liquido"] for v in d[k].values()) == pytest.approx(-743.51, abs=0.1)
        assert sum(v["n"] for v in d[k].values()) == 429


def test_decomposicao_json_sem_nan_inf(fontes):
    txt = json.dumps(M.para_json(DEC.decompor(*fontes)), allow_nan=False)
    assert "Infinity" not in txt and "NaN" not in txt


def test_economia_premissas_e_monotonia():
    e = ECO.gerar()
    assert [l["capital_brl"] for l in e["por_capital"]] == [500, 1000, 2500, 5000, 10000, 25000, 50000, 100000]
    eq = [l["cenarios"]["A_comprovado_regras"]["equilibrio_retorno_bruto_mensal_pct"][ECO.ROTULO_SLIP_1_2BPS] for l in e["por_capital"]]
    assert all(a > b for a, b in zip(eq, eq[1:]))                # mais capital => piso menor
    a500 = e["por_capital"][0]["cenarios"]["A_comprovado_regras"]
    assert a500["custo_fixo_mensal_brl"] == pytest.approx(108.99)
    assert a500["sobrevivencia_operacional_meses_sem_negociar"] == pytest.approx(500 / 108.99, abs=0.1)
    assert e["por_capital"][0]["alerta_ordem_minima"] and not e["por_capital"][-1]["alerta_ordem_minima"]
    assert "NÃO DEMONSTRADA" in e["por_capital"][0]["rentabilidade"]["veredito"]
    assert "5.5" in e["premissa_cambio"]


def test_fracao_causal_nao_usa_o_futuro():
    import fc_benchmark as B
    rng = np.random.default_rng(5)
    expo = rng.random(200)
    w1 = B.fracao_causal(expo)
    expo2 = expo.copy()
    expo2[120:] = 1.0 - expo2[120:]                  # altera o futuro de d=120
    w2 = B.fracao_causal(expo2)
    assert np.array_equal(w1[:121], w2[:121])        # w[d] só depende de expo[1..d-1]
    assert not np.array_equal(w1[130:], w2[130:])
    assert np.all(w1[:B.MIN_OBS_EXPO + 1] == 0)      # aquecimento: caixa


def test_bh_rebalanceado_fracao_constante_sem_custo():
    import fc_benchmark as B
    C = np.array([[100.0, 100.0], [110.0, 100.0], [110.0, 90.0], [121.0, 90.0]])
    r = B.bh_rebalanceado(C, np.full(4, 0.5), 0.0)
    ret_esperado = [0.25 * 0.10, 0.25 * -0.10, 0.25 * 0.10]          # 50% na carteira 50/50 => 25% por ativo, diário
    assert r["ret"] == pytest.approx(ret_esperado, abs=1e-12)
    com_custo = B.bh_rebalanceado(C, np.full(4, 0.5), 0.0015)
    assert com_custo["ret"][0] < r["ret"][0]                         # custo de entrada


def test_central_gerada_e_rotulada():
    j = RAIZ / "research/homologacao/controladoria/central_financeira.json"
    if not j.exists():
        pytest.skip("central ainda não gerada")
    c = json.loads(j.read_text("utf-8"))
    assert "SIMULAÇÃO" in c["rotulo"] and set(c["origem_dos_dados"]) >= {"REAL", "SIMULADO", "SINTETICO"}
    assert c["resultado_429"]["liquido"] == pytest.approx(-743.51, abs=0.01)
    assert c["ponto_de_equilibrio"]["custo_de_execucao"]["status"] == "NÃO DEMONSTRADO"
    assert c["estrategias_avaliadas"]["aprovadas"] == []
    json.dumps(c, allow_nan=False)
