"""Homologação, missão 3: regras de classificação das fichas dos 24 agentes (sem IA, sem rede)."""
import json
from pathlib import Path

import pytest

from palacio.coletivo import avaliacao_agentes as AV

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def res():
    return AV.montar_fichas(RAIZ)


def test_24_agentes_8_eixos_classes_validas(res):
    ag = res["agentes"]
    assert len(ag) == 24 and sorted(f["numero"] for f in ag.values()) == list(range(1, 25))
    for f in ag.values():
        assert set(f["eixos"]) == set(AV.EIXOS)
        assert all(e["classificacao"] in AV.CLASSES and e["motivo"] for e in f["eixos"].values())
        assert sum(f["resumo_eixos"].values()) == 8
        assert f["melhorias_experimentais"]
    assert sum(1 for f in ag.values() if f["tipo"] == "IA") == 6


def test_nunca_ha_nota_numerica_nem_indicador_sem_motivo(res):
    for f in res["agentes"].values():
        ind = f["indicadores"]
        assert ind["nota_de_inteligencia"] is None and ind["nota_de_inteligencia_motivo"]
        assert ind["custo_ia_por_agente_usd"] is None and ind["custo_ia_motivo"]


def test_teto_nao_prova_competencia():
    """Dimensão em que TODOS os agentes acertaram tudo não discrimina: não sustenta nada."""
    dims = {"A": {"d1": (15, 15), "d2": (15, 15)}, "B": {"d1": (15, 15), "d2": (15, 15)}}
    disc = AV.dimensoes_discriminantes(dims)
    assert not disc["d1"]["discrimina"]
    r = AV.classificar_ia_eixo(("d1", "d2"), dims["A"], disc)
    assert r["classificacao"] == AV.NAO_COMPROVADO and not r["falha_medida"] and "teto" in r["motivo"]


def test_ia_nunca_passa_de_parcial_com_itens_gerais():
    dims = {"A": {"d": (15, 15), "e": (15, 15)}, "B": {"d": (10, 15), "e": (15, 15)}}
    disc = AV.dimensoes_discriminantes(dims)
    r = AV.classificar_ia_eixo(("d", "e"), dims["A"], disc)
    assert r["classificacao"] == AV.PARCIAL                        # 15/15 em dimensão que discrimina, mas itens gerais: não é Comprovado
    r2 = AV.classificar_ia_eixo(("d",), dims["B"], disc)
    assert r2["classificacao"] == AV.NAO_COMPROVADO and r2["falha_medida"]


def test_wilson_e_discriminantes_reais(res):
    assert AV.wilson_inferior(15, 15) == pytest.approx(0.796, abs=0.01)
    d = res["disc_dimensoes_ia"]
    assert not d["coerencia"]["discrimina"] and not d["fato_vs_especulacao"]["discrimina"] and d["matematica"]["discrimina"]


def test_codigo_um_caso_ou_uma_classe_so_nao_e_comprovado():
    medidas = {"leviathan_sem_dados": (1.0, 1), "einstein_falso_positivo": (0.0475, 400), "capital_exposicao": (1.0, 60), "guardian_limite": (1.0, 60)}
    assert AV.classificar_codigo_eixo("LEVIATHAN", AV.SPECS_CODIGO["LEVIATHAN"]["identificar_incerteza"], medidas)["classificacao"] == AV.NAO_COMPROVADO
    assert AV.classificar_codigo_eixo("EINSTEIN", AV.SPECS_CODIGO["EINSTEIN"]["evitar_decisao_prejudicial"], medidas)["classificacao"] == AV.PARCIAL
    assert AV.classificar_codigo_eixo("CAPITAL", AV.SPECS_CODIGO["CAPITAL"]["interpretar_informacoes"], medidas)["classificacao"] == AV.COMPROVADO
    assert AV.classificar_codigo_eixo("EINSTEIN", AV.SPECS_CODIGO["EINSTEIN"]["evitar_decisao_prejudicial"], {})["classificacao"] == AV.NAO_VERIFICADO


def test_falhas_medidas_aparecem_como_nao_comprovado(res):
    ag = res["agentes"]
    assert ag["TREND"]["eixos"]["identificar_incerteza"]["classificacao"] == AV.NAO_COMPROVADO and ag["TREND"]["eixos"]["identificar_incerteza"]["falha_medida"]
    assert ag["VOLUME"]["eixos"]["evitar_decisao_prejudicial"]["falha_medida"]
    assert ag["NEURAL"]["eixos"]["evitar_decisao_prejudicial"]["falha_medida"]
    assert ag["MAGNUS"]["eixos"]["interpretar_informacoes"]["falha_medida"]                 # matemática 2/15
    assert ag["CAPITAL"]["eixos"]["interpretar_informacoes"]["classificacao"] == AV.COMPROVADO


def test_nada_foi_medido_em_situacao_desconhecida_nem_financeira(res):
    for f in res["agentes"].values():
        assert f["eixos"]["reconhecer_situacao_desconhecida"]["classificacao"] == AV.NAO_VERIFICADO
        assert f["eixos"]["especializacao_financeira"]["classificacao"] == AV.NAO_VERIFICADO
    assert res["agentes"]["EXECUTOR"]["medido_alguma_vez"] is True       # só pelo eixo coletivo (24-X)
    assert res["agentes"]["EXECUTOR"]["eixos"]["evitar_decisao_prejudicial"]["classificacao"] == AV.NAO_VERIFICADO


def test_melhorias_sao_propostas_pre_registradas_nao_executadas(res):
    for cod, f in res["agentes"].items():
        for m in f["melhorias_experimentais"]:
            assert m["executada"] is False and m["depende_de_autorizacao_do_fundador"] is True
            assert m["hipotese"] and m["metrica"] and m["criterio_de_sucesso"] and m["itens_novos"] > 0
            assert (m["chamadas_pagas"] == 0) == (f["tipo"] == "código")
            assert m["custo_pior_caso_usd"] >= m["custo_esperado_usd"] >= 0
    total = sum(m["chamadas_pagas"] for f in res["agentes"].values() for m in f["melhorias_experimentais"])
    assert total > 0 and total * AV.CUSTO_CHAMADA_PIOR_USD < 5.0          # cabe no limite mensal de US$ 5 mesmo no pior caso


def test_json_do_painel_esta_sincronizado(res):
    gravado = json.loads((RAIZ / "docs/homologacao/dados/agentes_avaliacao.json").read_text("utf-8"))
    assert gravado["agentes"] == json.loads(json.dumps(res["agentes"], ensure_ascii=False))
    assert "24t-HOLDOUT" not in json.dumps(gravado)
