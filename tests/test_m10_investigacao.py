"""M10: investigação do 98,18% (reprodução do conselho M9, ablações, vazamento) e orçamento do experimento mínimo. Sem rede, sem IA."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/homologacao/inteligencia_coletiva"))
import ic_98 as I  # noqa: E402
import ic_orcamento as O  # noqa: E402


@pytest.fixture(scope="module")
def r():
    return I.analisar()


def test_reproduz_o_conselho_do_m9(r):
    assert r["reproduz_98_18"] == {"corretos": 162, "de": 165, "bate_com_M9": True}
    a = r["acuracia"]
    assert a["voto"] == pytest.approx(158 / 165) and a["voto+calculadora"] == pytest.approx(161 / 165) and a["voto+supervisor"] == pytest.approx(159 / 165)
    assert a["deterministico"] == pytest.approx(155 / 165)


def test_tres_erros_sao_de_contestacao(r):
    assert [e["item"] for e in r["erros_restantes"]] == ["contestacao-06", "contestacao-10", "contestacao-11"]
    assert r["unanimidade_errada"]["itens_em_que_todos_erraram"] == ["contestacao-10", "contestacao-11"]
    assert r["erros_restantes"][0]["agentes_que_acertaram"] == ["SUPERVISOR", "STRATEGIST"] and r["erros_restantes"][0]["decisao_do_voto"] is None      # empate contado como erro


def test_calculadora_explica_3_itens_e_supervisor_1(r):
    assert r["calculadora"]["itens_em_que_calculadora_mudou_o_resultado_do_conselho_sem_ela"] == ["matematica-02", "matematica-07", "calibracao-00"]
    assert r["calculadora"]["mcnemar_com_vs_sem"]["p_exato"] == pytest.approx(0.25)
    s = r["supervisor"]
    assert s["itens_em_que_o_filtro_ganhou"] == ["contestacao-12"] and s["etapa_supervisor_(filtro_de_incoerentes) com calculadora"]["p_mcnemar_exato"] == 1.0
    assert s["agente_SUPERVISOR_como_votante: conselho completo com 6 vs sem ele (5)"]["ganha"] == 0


def test_ic_wald_e_mcnemar_divergem_por_poucas_discordancias(r):
    c = r["comparacoes"]["conselho_vs_voto"]
    assert (c["ganha"], c["perde"]) == (4, 0) and c["ic_wald_exclui_zero"] and not c["ic_exato_condicional_exclui_zero"]
    assert c["p_mcnemar_exato"] == pytest.approx(0.125) and c["p_mcnemar_assintotico"] == pytest.approx(0.0455, abs=1e-4)
    assert c["newcombe_pareado"][0] < 0 < c["newcombe_pareado"][1]
    sim = r["wald_vs_exato_simulacao"]["H1_q=2,4%_r=0"]
    assert sim["prob_IC_wald_exclui_0"] > sim["prob_rejeitar_exato"] and sim["cobertura_IC_wald"] < 0.95


def test_vazamento_voto_funde_acertos_pelo_corretor(r):
    v = r["vazamento"]
    assert v["itens_com_acertos_de_chaves_diferentes_fundidos_em_OK_pelo_corretor"] == 20 and v["voto_cego_(sem fundir acertos)_acuracia"] < v["voto_M9_acuracia"]


def test_selecao_in_sample_tem_otimismo(r):
    s = r["selecao"]
    assert s["n_configuracoes_plausiveis"] == 8 and s["melhor_em_A__em_A"] > s["melhor_em_A__em_B"] and s["otimismo_A_menos_B"] > 0


def test_orcamento_sem_chamadas_e_coerente():
    c = json.loads(O.CUSTOS.read_text(encoding="utf-8"))
    assert c["chamadas_concluidas"] == 1170 and c["custo_total_concluidas_usd"] == pytest.approx(0.1748, abs=1e-4)
    assert O.custo_chamada(1_000_000, 0) == pytest.approx(0.10) and O.custo_chamada(0, 1_000_000, "sonnet") == pytest.approx(10.0)
    e = O.experimento_minimo(c)
    s = next(x for x in e["cenarios"] if x["D"] == 0.4 and x["poder"] == 0.8 and x["repeticoes"] == 1)
    assert s["itens_ineditos_necessarios"] == 51 and s["chamadas"] == 306 and s["custo_pior_caso_usd"] < O.TETO_DIA
    assert O.dias_meses(0.126, 0.15)["dias_minimos"] == 1 and O.dias_meses(0.5, 0.15)["dias_minimos"] == 2
    g = O.comparar_orcamentos(c)
    z = [o for o in g["orcamentos"] if o["orcamento_mes"] == 0.0]
    assert all(o["avaliações Haiku simples (1 chamada)"] == 0 for o in z)
    assert all(not o["respeita_tetos_duros"] for o in g["orcamentos"] if o["orcamento_mes"] > O.TETO_MES)
