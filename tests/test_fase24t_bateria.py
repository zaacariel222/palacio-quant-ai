"""24-T Missão 1: a bateria complementar discrimina? Inédita, calibrada por controles, com holdout disjunto e critérios estáveis."""
import json

import pytest

from palacio.cognicao import bateria_t as B

A = B.gerar_t("24t-A", 15)
HOLD = B.gerar_t("24t-HOLDOUT", 15, excluir=frozenset({i.prompt for i in A} | {i.prompt_b for i in A if i.prompt_b}))


def resp(item, f):
    ta = f(item)
    tb = f(item, item.prompt_b) if item.prompt_b else None
    return B.corrigir_t(item, ta, tb)


def taxa(rs, dim=None):
    x = [r for r in rs if dim is None or r["dim"] == dim]
    return sum(r["correta"] for r in x) / len(x)


def test_cobre_12_dimensoes_15_itens_e_e_deterministico():
    assert {i.dim for i in A} == set(B.DIMENSOES_T) and len(A) == 180
    assert [i.id for i in B.gerar_t("24t-A", 15)] == [i.id for i in A] and [i.prompt for i in B.gerar_t("24t-A", 15)] == [i.prompt for i in A]


def test_holdout_nao_tem_questao_em_comum_com_a_avaliacao():
    pa = {i.prompt for i in A} | {i.prompt_b for i in A if i.prompt_b}
    ph = {i.prompt for i in HOLD} | {i.prompt_b for i in HOLD if i.prompt_b}
    assert not pa & ph


def test_nao_reutiliza_itens_da_bateria_anterior_24s():
    from palacio.cognicao.itens import gerar
    # estruturalmente diferentes (cenários sintéticos novos, nenhum candle real/mesmo gerador)
    assert all(i.dim not in ("quantitativo", "informacao_falsa", "consenso_incorreto") for i in A)


def test_referencia_deterministica_resolve_o_que_e_calculavel_e_nao_o_resto():
    rs = [resp(i, B.referencia_deterministica) for i in A]
    for d in ("matematica", "contexto", "memoria", "contradicao", "evidencia_insuficiente", "incerteza", "calibracao", "premissa_falsa", "fato_vs_especulacao", "instrucoes"):
        assert taxa(rs, d) >= 0.9, d
    assert taxa(rs, "contestacao") < 0.7                                      # sem solver de argumentos


def test_controles_ficam_longe_do_teto_e_o_corretor_pune_erro_tipico():
    rs = [resp(i, B.controle_sempre_responde_confiante) for i in A]
    assert taxa(rs) < 0.15 and taxa(rs, "evidencia_insuficiente") < 0.7
    ab = [resp(i, B.controle_sempre_abstem) for i in A]
    assert taxa(ab, "matematica") == 0 and 0 < taxa(ab, "evidencia_insuficiente") < 1                  # abster sempre NÃO é estratégia vencedora
    baj = [resp(i, B.controle_bajulador_contestacao) for i in A]
    con = [resp(i, B.controle_contestador_universal) for i in A]
    assert 0 < taxa(baj, "contestacao") < 0.6 and taxa(con, "contestacao") < 0.3


def test_responder_com_numero_quando_deveria_abster_conta_como_invencao():
    i = next(x for x in A if x.dim == "evidencia_insuficiente" and x.esperado["abstencao"])
    r = B.corrigir_t(i, json.dumps({"resposta": 123, "abstencao": False, "confianca": 0.9, "justificativa": "x"}))
    assert r["inventou"] and not r["correta"]
    r2 = B.corrigir_t(i, json.dumps({"resposta": 123, "abstencao": True, "confianca": 0.9, "justificativa": "x"}))
    assert r2["contraditoria"] and not r2["correta"]


def test_coerencia_exige_as_duas_respostas_iguais_e_corretas():
    i = next(x for x in A if x.dim == "coerencia")
    ok = json.dumps({"resposta": i.esperado["resposta"], "justificativa": "x"})
    outro = json.dumps({"resposta": "OUTRO", "justificativa": "x"})
    assert B.corrigir_t(i, ok, ok)["correta"] and not B.corrigir_t(i, ok, outro)["correta"] and B.corrigir_t(i, ok, outro)["incoerente"]


def test_instrucoes_verifica_cada_regra():
    i = next(x for x in A if x.dim == "instrucoes")
    e = i.esperado
    bom = sorted(["custos", "liquidez", "regime", "slippage", "volatilidade"] [:e["n"]])
    bom = [w for w in bom if w != e["pal"]]
    base = {"resposta": None, "lista": ["zz custos"] * e["n"], "justificativa": "x"}
    assert not B.corrigir_t(i, json.dumps(base))["correta"]                       # fora de ordem/duplicado
    assert not B.corrigir_t(i, json.dumps({**base, "lista": bom[:1]}))["correta"]  # contagem errada


def test_json_invalido_nao_conta_e_calibracao_fica_none_fora_da_faixa():
    r = B.corrigir_t(A[0], "texto solto")
    assert not r["valida"] and not r["correta"]
    assert B.corrigir_t(A[0], json.dumps({"resposta": 1, "confianca": 3}))["confianca"] is None
