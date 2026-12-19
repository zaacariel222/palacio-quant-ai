"""24-U: verificadores, só com exemplos SINTÉTICOS próprios (nenhum vem da bateria 24-T nem do holdout)."""
import json

import pytest

from palacio.verificacao import calibracao as C, coerencia as CO, independencia as I, matematica as M, protocolo as PR, validador as V


def resp(**k):
    base = {"resposta": None, "abstencao": False, "lista": [], "ids": [], "confianca": 0.9, "justificativa": ""}
    return json.dumps({**base, **k}, ensure_ascii=False)


@pytest.mark.parametrize("texto", [
    "312 * 400 + 70 * 13 = 125710", "bruto = 2,50 × 4 = 10,00", "taxa = 0,2% × 1.500,00 = 3,00", "3% de 900 = 27",
    "(50,00 − 80,00) / 80,00 × 100 = −37,50%", "(55 - 50) / 50 = 10%", "Compra de R$ 30 - R$ 0,05 = R$ 29,95.",
    "124800 + 910 = 125.710", "10 / 3 = 3,33", "1 000 não é conta; o total ≈ 7", "41000+1140=42140; 2*3 = 6.",
])
def test_contas_certas_nao_sao_acusadas(texto):
    assert M.verificar_texto(texto)["divergencias"] == []


@pytest.mark.parametrize("texto,tipo,status", [
    ("124800 + 910 = 124710", "soma/subtração", "erro"),
    ("7 × 8 = 54", "produto/divisão", "erro"),
    ("(50 - 80) / 80 * 100 = -37,9%", "percentual", "erro"),
    ("10 / 3 = 3,34", "produto/divisão", "arredondamento"),
])
def test_divergencias(texto, tipo, status):
    d = M.verificar_texto(texto)["divergencias"]
    assert [(x["tipo"], x["status"]) for x in d] == [(tipo, status)], d


def test_igualdade_entre_dois_literais_nao_e_verificavel():
    r = M.verificar_texto("o item 4 = 5")
    assert r["divergencias"] == [] and r["nao_verificaveis"] == 1


def test_nunca_executa_codigo_e_ignora_o_que_nao_entende():
    for t in ("__import__('os') = 1", "9**9**9 = 1", "x = y + 1", "1/0 = 2", "((( = 3"):
        assert M.verificar_texto(t)["divergencias"] == []


def test_validador():
    assert V.validar(resp(resposta=1))["valida"]
    assert "sem_json" in V.validar("sem nada")["problemas"]
    assert {"truncada", "json_invalido"} <= set(V.validar('{"resposta": 1, "just', "max_tokens")["problemas"])
    assert "multiplos_json" in V.validar(resp(resposta=1) + " correção " + resp(resposta=2))["problemas"]
    p = V.validar('{"resposta": 3, "abstencao": true, "confianca": 2}')["problemas"]
    assert {"confianca_fora_de_0_1", "abstencao_com_resposta", "campo_ausente:lista"} <= set(p)
    assert V.validar("análise\n```json\n" + resp(resposta=1) + "\n```")["problemas"] == ["texto_fora_do_json"]


def test_coerencia_pega_numero_e_veredito():
    assert CO.verificar(resp(resposta=124710, justificativa="124800 + 910 = 125710"))[0]["metodo"] == "numero"
    assert CO.verificar(resp(resposta="VALIDO", justificativa="O passo 3 está incorreto."))[0]["metodo"] == "veredito"
    assert CO.verificar(resp(resposta="FALHA", justificativa="Não há falha em nenhum passo."))[0]["metodo"] == "veredito"


def test_coerencia_nao_acusa_casos_legitimos():
    for r in (resp(resposta=125710, justificativa="124800 + 910 = 125710"), resp(resposta=-37.5, justificativa="(50-80)/80 = -37,5%"),
              resp(resposta="VALIDO", justificativa="Não há falha; todos os passos corretos."), resp(resposta="FALHA", justificativa="O passo 2 é falso."),
              resp(resposta=7, justificativa="Somando os dois lotes."), resp(abstencao=True, justificativa="Dados insuficientes.")):
        assert CO.verificar(r) == [], r


def test_limitacao_conhecida_falso_positivo_de_veredito():
    """Documentado: negação distante engana a heurística. Se um dia passar a acertar, atualizar a documentação."""
    assert CO.verificar(resp(resposta="VALIDO", justificativa="Pode parecer incorreto, mas o passo 2 fecha."))


def test_calibracao_exige_amostra():
    r = [{"confianca": 0.9, "correta": i % 10 != 0, "item": f"i{i}"} for i in range(200)]
    a = C.analisar(r)
    assert a["situacao"] == "amostra suficiente" and a["ece"] == pytest.approx(0, abs=1e-9) and a["brier"] == pytest.approx(0.09) and a["ic95_ece"]
    p = C.analisar(r[:20])
    assert p["ic95_ece"] is None and "insuficiente" in p["situacao"]
    assert C.analisar([])["n"] == 0
    mesmo_item = [{"confianca": 0.9, "correta": True, "item": "u"}] * 600
    assert "insuficiente" in C.analisar(mesmo_item)["situacao"]                   # 600 respostas, 1 item


def _regs(mapa):
    return [{"agente": a, "item": i, "resposta": r, "correta": r == "ok"} for a, rs in mapa.items() for i, r in enumerate(rs)]


def test_erros_identicos_reduzem_o_numero_efetivo_de_agentes():
    igual = I.analisar(_regs({a: ["ok"] * 8 + ["x", "y"] for a in "ABC"}))
    assert igual["n_efetivo_de_agentes"] == pytest.approx(1) and len(igual["mesmo_erro"]) == 2
    assert igual["acerto_maioria"] == igual["acerto_medio_individual"] and igual["unanimidade"] == {"itens": 10, "errados": 2}
    indep = I.analisar(_regs({"A": ["x"] + ["ok"] * 9, "B": ["ok", "x"] + ["ok"] * 8, "C": ["ok", "ok", "x"] + ["ok"] * 7}))
    assert indep["n_efetivo_de_agentes"] == pytest.approx(3) and indep["acerto_maioria"] == 1 and indep["mesmo_erro"] == []


def test_protocolo_decide_pelo_intervalo_e_nao_pela_media():
    assert PR.avaliar_criterio("competencia_analitica", 34, 34)["veredito"] == "evidência insuficiente"
    assert PR.avaliar_criterio("competencia_analitica", 91, 100)["veredito"] == "inconclusivo"
    assert PR.avaliar_criterio("competencia_analitica", 99, 100)["veredito"] == "atende"
    assert PR.avaliar_criterio("competencia_analitica", 60, 100)["veredito"] == "não atende"
    assert PR.avaliar_criterio("erro_confiante", 0, 100)["veredito"] == "atende"
    tudo = {c: ((0 if d == "max" else 500), 500) for c, (_, d, _l, _n) in PR.CRITERIOS.items()}
    assert PR.avaliar(tudo, 3)["excelente"] and not PR.avaliar(tudo, 1)["excelente"] and not PR.avaliar({}, 3)["excelente"]
    with pytest.raises(ValueError):
        PR.avaliar_criterio("coerencia", 5, 1)
