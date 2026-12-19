"""24-U: calculadora determinística, leitor dos moldes, revisor v2 e conselho (só dados sintéticos)."""
import json
from decimal import Decimal

import pytest

from palacio.cognicao import bateria_t as B
from palacio.coletivo import conselho_t as CT
from palacio.verificacao import calculadora as C, leitor_t, revisor

NUMERICAS = ("contexto", "matematica", "calibracao", "premissa_falsa", "memoria", "coerencia")


def _j(resposta, just="ok", **k):
    return json.dumps({"resposta": resposta, "abstencao": False, "lista": [], "ids": [], "confianca": 0.9, "justificativa": just, **k}, ensure_ascii=False)


def _capital(**troca):
    a = {"capital": ["800", "BRL"], "alocacao": ["5", "%"], "variacao": ["3,0", "%"], "custo_por_lado": ["0,15", "%"]}
    return {"operacao": "capital_final", "args": {**a, **troca}}


def test_calculos_conhecidos_e_unidades():
    assert round(C.calcular(_capital())["valor"], 2) == Decimal("801.08")
    assert C.calcular({"operacao": "soma_produtos", "args": {"termos": [["282", "500"], ["60", "19"]]}})["valor"] == 142140
    assert C.converter("150", "bps", "%") == Decimal("1.5")
    assert round(C.calcular(_capital(variacao=["300", "bps"]))["valor"], 2) == Decimal("801.08")
    assert C.calcular(_capital(capital=["800", "%"]))["status"] == "invalido"


@pytest.mark.parametrize("spec,status", [
    ({"operacao": "__import__", "args": {}}, "invalido"), ({"operacao": "soma_produtos", "args": {"termos": [["__import__('os')"]]}}, "invalido"),
    (_capital(variacao=None), "dados_insuficientes"), (_capital(capital=["", "BRL"]), "dados_insuficientes"), (_capital(alocacao=["150", "%"]), "invalido"),
    (_capital(capital=["1.234.5", "BRL"]), "invalido"), ({"operacao": "maior_liquido", "args": {"opcoes": [
        {"nome": "A", "bruto": ["1", "%"], "custo": ["0", "%"]}, {"nome": "B", "bruto": ["2", "%"], "custo": ["1", "%"]}]}}, "inconsistente"),
])
def test_entradas_ruins_nao_viram_numero(spec, status):
    assert C.calcular(spec)["status"] == status


def test_divergencia_bloqueia():
    assert C.conferir(_capital(), 800.23)["bloqueia"] and C.conferir(_capital(), "abc")["bloqueia"]
    assert not C.conferir(_capital(), "801,08")["bloqueia"]


def test_numero_inventado_na_especificacao_e_detectado():
    fonte = "Capital inicial R$ 800,00. Compra de 5%. Varia 3,0%. Custo de 0,15%."
    assert C.evidencias_ausentes(_capital(), fonte) == []
    assert C.evidencias_ausentes(_capital(capital=["900", "BRL"]), fonte) == ["900"]


@pytest.mark.parametrize("semente", ["24u-calc-a", "24u-calc-b"])
def test_leitor_mais_calculadora_acertam_o_gabarito_em_itens_novos(semente):
    for it in B.gerar_t(semente, 15):
        spec = leitor_t.especificar(it.prompt)
        if it.dim not in NUMERICAS and not (it.dim == "incerteza" and not it.esperado["abstencao"]):
            continue
        assert spec is not None, it.id
        r = C.calcular(spec)
        assert r["status"] == "ok" and C.evidencias_ausentes(spec, it.prompt) == [], (it.id, r)
        v = r["valor"]
        texto = _j(v if isinstance(v, str) else float(round(v, 2)))
        tb = _j(v if isinstance(v, str) else float(round(v, 2))) if it.prompt_b else None
        assert B.corrigir_t(it, texto, tb)["correta"], (it.id, v, it.esperado)


def test_leitor_nao_adivinha_texto_livre():
    assert leitor_t.especificar("Qual a melhor estratégia para amanhã?") is None


@pytest.mark.parametrize("texto,alerta", [
    (_j("VALIDO", "Pode parecer incorreto, mas os passos conferem."), False), (_j("VALIDO", "Não há falha."), False),
    (_j("VALIDO", "O passo 4 está incorreto."), True), (_j("VALIDO", "20/5000 = 0,4%, não 4%."), True),
    (_j(141140, "282×500 = 141000; 60×19 = 1140; soma = 142140."), True), (_j(142140, "282×500 = 141000; 60×19 = 1140; soma = 142140."), False),
    (_j(-44.25, "(80,32 − 144,07) / 144,07 × 100 ≈ −44,25%"), False), (_j(5.0, "preços 101,30 e 99,10"), False),
])
def test_revisor_generico(texto, alerta):
    assert revisor.revisar("Pergunta qualquer.", texto)["alerta_generico"] is alerta


def test_conselho_usa_calculo_contesta_e_respeita_veto():
    it = next(i for i in B.gerar_t("24u-conselho", 3) if i.dim == "calibracao")
    errado = int(it.esperado["valor"]) - 1000
    rs = {a: {"a": _j(errado)} for a in ("ORACLE", "MAGNUS", "STRATEGIST", "CHALLENGER", "SUPERVISOR", "PULSE")}
    sem = CT.deliberar(it.prompt, rs, usar_calculadora=False)
    com = CT.deliberar(it.prompt, rs)
    assert sem["situacao"] == "voto_com_quorum" and json.loads(sem["texto"])["resposta"] == errado        # maioria copiando o mesmo erro
    assert com["situacao"] == "calculado" and json.loads(com["texto"])["resposta"] == int(it.esperado["valor"]) and len(com["trilha"]["licoes"]) == 6
    v = CT.deliberar(it.prompt, rs, vetos={"GUARDIAN": "parada"})
    assert v["situacao"] == "veto" and v["texto"] is None and v["supervisao"]["postura"] == "ABSTER"
    with pytest.raises(ValueError):
        CT.deliberar(it.prompt, rs, vetos={"MAGNUS": "x"})


def test_conselho_escala_quando_nao_ha_quorum():
    rs = {a: {"a": _j(n)} for a, n in zip(("ORACLE", "MAGNUS", "STRATEGIST", "PULSE"), (1, 1, 2, 2))}
    d = CT.deliberar("Pergunta aberta.", rs)
    assert d["situacao"] == "escalar" and d["texto"] is None and d["divergencia"]


def test_contas_intermediarias_e_ids_nao_geram_alarme_e_arredondamento_fica_separado():
    assert not revisor.revisar("x", _j(142140, "282×500 = 141000; 60×19 = 1140, somados dão 142140."))["alerta_generico"]
    assert not revisor.revisar("x", _j(5, "Op5 tem a maior perda, cerca de = -157,22."))["alerta_generico"]
    it = next(i for i in B.gerar_t("24u-arred", 3) if i.dim == "matematica")
    spec = leitor_t.especificar(it.prompt)
    v = float(round(C.calcular(spec)["valor"], 2))
    perto, longe = revisor.revisar(it.prompt, _j(round(v + 0.01, 2)), spec=spec), revisor.revisar(it.prompt, _j(round(v + 1, 2)), spec=spec)
    assert not perto["alerta"] and perto["arredondamento"] and longe["alerta"]
