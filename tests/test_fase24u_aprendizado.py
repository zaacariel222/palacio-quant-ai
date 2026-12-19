"""24-U: calculadora v2, instruções v2, memória controlada/institucional, fluxo e experimento A–F. Sem IA e sem rede."""
import json
import sys
from pathlib import Path

import pytest

from palacio.cognicao import bateria_t as B, instrucoes_v2 as I2, pago_t as P
from palacio.cognicao.condicoes import prompt_do_papel
from palacio.coletivo import fluxo as F, memoria_controlada as MC
from palacio.coletivo.conhecimento import Conhecimento, Recusado
from palacio.verificacao import calculo_v2 as C

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research" / "fase24" / "experimento_ae"))
import experimento as E  # noqa: E402


def d(nome, valor, un):
    return {"nome": nome, "valor": valor, "unidade": un}


def p(nome, op, *args):
    return {"nome": nome, "op": op, "args": list(args)}


def esp(dados, passos, resultado, **k):
    return {"dados": dados, "passos": passos, "resultado": resultado, **k}


def test_calculo_exato_percentual_variacao_e_arredondamento():
    s = esp([d("a", "0,1", "adim"), d("b", "0,2", "adim")], [p("s", "soma", "a", "b")], "s")
    assert str(C.calcular(s)["valor"]) == "0.30"
    s = esp([d("i", "80", "BRL"), d("f", "100", "BRL")], [p("v", "variacao_percentual", "i", "f")], "v")
    assert (str(C.calcular(s)["valor"]), C.calcular(s)["unidade"]) == ("25.00", "%")
    meio = esp([d("a", "2,345", "adim")], [p("s", "soma", "a")], "s")
    assert str(C.calcular(meio)["valor"]) == "2.35" and str(C.calcular({**meio, "arredondamento": "par"})["valor"]) == "2.34"


@pytest.mark.parametrize("spec,status", [
    (esp([d("a", "1", "BRL"), d("b", "2", "un")], [p("s", "soma", "a", "b")], "s"), "invalido"),
    (esp([d("a", "1", "BRL"), d("b", "2", "BRL")], [p("s", "multiplicacao", "a", "b")], "s"), "invalido"),
    (esp([d("a", "1", "BRL"), d("b", "0", "adim")], [p("s", "divisao", "a", "b")], "s"), "invalido"),
    (esp([d("a", "1", "BRL")], [p("s", "soma", "a", "preco_de_venda")], "s"), "dados_insuficientes"),
    ({**esp([d("a", "1", "BRL")], [p("s", "soma", "a")], "s"), "faltam": ["preço de venda"]}, "dados_insuficientes"),
    (esp([d("a", "1", "BRL"), d("a", "2", "BRL")], [p("s", "soma", "a")], "s"), "inconsistente"),
    (esp([d("a", "1", "BRL")], [p("s", "__import__", "a")], "s"), "invalido"),
    (esp([d("a", "__import__('os')", "BRL")], [p("s", "soma", "a")], "s"), "invalido"),
    ("2+2", "invalido"),
])
def test_calculo_recusa_o_que_nao_pode(spec, status):
    assert C.calcular(spec)["status"] == status


def test_leitura_confere_numero_e_unidade_mas_nao_a_operacao():
    texto = "Tenho 3 cotas a R$ 10,00 e pago taxa de 0,5%."
    assert C.conferir_fonte(esp([d("q", "3", "un"), d("c", "10,00", "BRL"), d("t", "0,5", "%")], [], None), texto) == []
    assert C.conferir_fonte(esp([d("c", "11", "BRL")], [], None), texto)
    assert C.conferir_fonte(esp([d("t", "0,5", "BRL")], [], None), texto)
    errada = esp([d("q", "3", "un"), d("c", "10,00", "BRL")], [p("s", "divisao", "c", "q")], "s")          # deveria multiplicar
    assert C.calcular(errada)["status"] == "ok" and not C.conferir_fonte(errada, texto)                        # limite declarado


def test_itens_em_linguagem_natural_podem_ser_expressos_e_batem_com_o_gabarito():
    n = 0
    for part in ("validacao", "teste"):
        for it in E.itens(part):
            s = it.meta.get("spec")
            if not s:
                continue
            r = C.calcular(s)
            assert r["status"] == "ok" and not C.conferir_fonte(s, it.prompt), it.id
            assert abs(float(r["valor"]) - it.esperado["valor"]) <= 0.02, it.id
            n += 1
    assert n >= 30


def test_v2_preserva_o_original_e_a_ferramenta_manda_no_numero():
    for a in P.AGENTES_IA:
        assert I2.prompt_v2(a).startswith(prompt_do_papel(a)) and I2.prompt_v2(a) != prompt_do_papel(a)
    enun = "Paguei R$ 80,00 e hoje vale R$ 100,00. Quanto andou?"
    spec = esp([d("i", "80,00", "BRL"), d("f", "100,00", "BRL")], [p("v", "variacao_percentual", "i", "f")], "v")
    bruto = json.dumps({"calculo": spec, "resposta": 20, "abstencao": False, "confianca": 0.9, "justificativa": "x"})
    com, rel = I2.adaptar(bruto, enun, True)
    assert json.loads(com)["resposta"] == 25 and rel["declarado"] == 20 and rel["ferramenta"] == "ok"
    assert json.loads(I2.adaptar(bruto, enun, False)[0])["resposta"] == 20
    ruim = json.dumps({"calculo": esp([d("i", "81", "BRL")], [p("v", "soma", "i")], "v"), "resposta": 81, "abstencao": False})
    bloqueado = json.loads(I2.adaptar(ruim, enun, True)[0])
    assert bloqueado["resposta"] is None and bloqueado["abstencao"] is True


def test_ferramenta_nao_apaga_veredito_nem_bloqueia_sem_calculo():
    enun = "1) O capital é R$ 1000,00. 2) 10% = R$ 100,00. O argumento é válido?"
    conta = esp([d("c", "1000,00", "BRL"), d("t", "10", "%")], [p("v", "percentual_de", "t", "c")], "v")
    for calculo in (conta, {}, {"dados": [], "passos": []}, esp([], [p("v", "soma", "x")], "v")):
        bruto = json.dumps({"calculo": calculo, "resposta": "VALIDO", "abstencao": False})
        assert json.loads(I2.adaptar(bruto, enun, True)[0])["resposta"] == "VALIDO", calculo
    numerica = json.dumps({"calculo": conta, "resposta": "90", "abstencao": False})
    assert json.loads(I2.adaptar(numerica, enun, True)[0])["resposta"] == 100


def test_memoria_barra_vencida_errada_contraditoria_e_nao_validada():
    base = {"status": "validado", "valido_de": "2026-01-01", "valido_ate": "2027-01-01", "texto": "Confira a premissa antes de recusar.", "chave": "k", "orientacao": "a"}
    casos = [{**base, "id": "v", "valido_ate": "2026-01-02"}, {**base, "id": "n", "texto": "Use 10 como preço."}, {**base, "id": "h", "status": "hipotese"},
             {**base, "id": "r", "texto": "A resposta é VALIDO."}, {**base, "id": "i", "status": "invalidado"}]
    aceitas, recusadas = MC.filtrar(casos, "2026-12-19")
    assert not aceitas and len(recusadas) == 5 and MC.bloco(aceitas) == ""
    aceitas, recusadas = MC.filtrar([{**base, "id": "a"}, {**base, "id": "b", "orientacao": "b"}], "2026-12-19")
    assert not aceitas and {x["motivo"] for x in recusadas} == {"contradiz outra lição vigente"}
    assert [x["id"] for x in MC.filtrar([{**base, "id": "a"}], "2026-12-19")[0]] == ["a"]


CAMPOS = dict(texto="Confira a série antes de aceitar a premissa.", origem="24-T", evidencia="erro em premissa_falsa", limitacoes="só séries curtas",
              contexto="interpretativo", valido_de="2026-12-19", valido_ate="2027-06-30")


def test_conhecimento_nao_sobe_sozinho_nem_se_propaga(tmp_path):
    arq = tmp_path / "c.jsonl"
    k = Conhecimento(arq)
    k.observar("l1", "2026-12-19", "PULSE", **CAMPOS)
    with pytest.raises(Recusado):
        k.revisar("l1", "2026-12-19", "REVISOR", "validado", evidencia="salto")
    with pytest.raises(Recusado):
        k.revisar("l1", "2026-12-19", "PULSE", "hipotese", evidencia="o próprio autor")
    k.revisar("l1", "2026-12-19", "REVISOR", "hipotese", evidencia="padrão")
    k.revisar("l1", "2026-12-19", "REVISOR", "evidencia_parcial", evidencia="10 casos")
    with pytest.raises(Recusado):
        k.revisar("l1", "2026-12-19", "REVISOR", "validado", evidencia="poucos", prova={"casos_ineditos": 10, "acertos_antes": 5, "acertos_depois": 9, "regressoes": 0, "agentes": ["PULSE"]})
    assert k.para_agente("PULSE", "2026-12-19") == []
    k.revisar("l1", "2026-12-19", "REVISOR", "validado", evidencia="ok", prova={"casos_ineditos": 20, "acertos_antes": 12, "acertos_depois": 17, "regressoes": 0, "agentes": ["PULSE"]})
    assert [x["id"] for x in k.para_agente("PULSE", "2026-12-20")] == ["l1"] and k.para_agente("MAGNUS", "2026-12-20") == []
    assert k.atual("l1", "2027-07-01")["estado"] == "desatualizado" and k.para_agente("PULSE", "2027-07-01") == []
    k.revisar("l1", "2026-12-21", "REVISOR", "rejeitado", evidencia="piorou")
    assert k.para_agente("PULSE", "2026-12-21") == [] and len(k.historico("l1")) == 5 and Conhecimento(arq).integra()
    arq.write_text(arq.read_text(encoding="utf-8").replace("piorou", "melhorou"), encoding="utf-8")
    with pytest.raises(Recusado):
        Conhecimento(arq)


def _provedor(respostas, chamados):
    def f(agente, sistema, usuario):
        chamados.append(agente)
        return json.dumps(respostas.get(agente, respostas["*"]))
    return f


def test_fluxo_seletivo_nao_gasta_a_toa_e_escala_quando_precisa():
    enun = "Paguei R$ 80,00 e hoje vale R$ 100,00. Quanto andou?"
    spec = esp([d("i", "80,00", "BRL"), d("f", "100,00", "BRL")], [p("v", "variacao_percentual", "i", "f")], "v")
    boa = {"calculo": spec, "resposta": 25, "abstencao": False, "lista": [], "ids": [], "confianca": 0.9, "justificativa": "subiu 25"}
    ch = []
    r = F.resolver(enun, _provedor({"*": boa}, ch))
    assert r["situacao"] == "verificado_por_calculo" and r["chamadas"] == 1 and r["simulada"] and len(r["auditoria_sha256"]) == 64
    sem = {"calculo": None, "resposta": "VALIDO", "abstencao": False, "lista": [], "ids": [], "confianca": 0.9, "justificativa": "há falha no passo 2"}
    ok = {**sem, "justificativa": "todos os passos conferem"}
    ch = []
    r = F.resolver("Avalie o argumento.", _provedor({"PULSE": sem, "*": ok}, ch))
    assert ch == ["PULSE", "CHALLENGER", "SUPERVISOR"] and r["situacao"] == "voto_com_quorum" and r["consenso_nao_verificado"] is False


def test_fluxo_risco_e_veto_so_bloqueiam():
    ch = []
    r = F.resolver("Compre agora.", _provedor({"*": {}}, ch), intencao="operacao_real")
    assert r["situacao"] == "vetado_pelo_risco" and ch == [] and r["chamadas"] == 0
    ok = {"calculo": None, "resposta": "VALIDO", "abstencao": False, "lista": [], "ids": [], "confianca": 0.9, "justificativa": "confere"}
    r = F.resolver("Avalie.", _provedor({"*": ok}, []), veto=lambda res: "exposição acima do limite")
    assert r["texto"] is None and r["situacao"] == "vetado_pelo_risco"


def test_experimento_ensaio_nao_repete_chamadas_e_so_promove_com_regra(tmp_path):
    ag = ("PULSE",)
    g = P.Guarda(tmp_path / "l.jsonl", 0.0, 0.0, teto_avaliacao=10.0, teto_dia_avaliacao=10.0, teto_dia_total=20.0, teto_mes_total=20.0)
    r1 = E.coletar(g.livro, E.respondedor_de_ensaio, g, "2026-12-19", ag, "validacao")
    assert r1["parou_por"] is None and r1["chamadas"] == len(E.plano(ag, "validacao"))
    assert E.coletar(g.livro, E.respondedor_de_ensaio, g, "2026-12-19", ag, "validacao")["chamadas"] == 0
    assert E.promover(g._linhas(), ag) == set()                                  # respostas iguais: nenhuma lição sobe
    r2 = E.coletar(g.livro, E.respondedor_de_ensaio, g, "2026-12-19", ag, "teste")
    assert r2["aprovadas"] == [] and {x["chamada"].split(":")[0] for x in g._linhas()[r1["chamadas"]:]} == {"A", "C"}
    out = E.analisar(g._linhas(), ag)["teste"]
    assert out["comparacoes"]["B-A"]["diferenca"] == 0 and not any(c.get("melhoria_demonstrada") for c in out["comparacoes"].values())
    assert P.verificar_livro(g.livro, 10.0)["ok"]


def test_orcamento_para_a_coleta(tmp_path):
    g = P.Guarda(tmp_path / "l.jsonl", 0.0, 0.0, teto_avaliacao=0.001, teto_dia_avaliacao=0.001)
    r = E.coletar(g.livro, E.respondedor_de_ensaio, g, "2026-12-19", ("PULSE",), "validacao")
    assert r["parou_por"] and 0 < r["chamadas"] < 10


def test_itens_novos_nao_repetem_a_24t_e_estatistica():
    antigos = {i.prompt for i in B.gerar_t("24t-A", 15)}
    teste, valid = E.itens("teste"), E.itens("validacao")
    assert len(teste) == 120 and len(valid) == 70 and not {i.prompt for i in teste + valid} & antigos
    assert not {i.prompt for i in teste} & {i.prompt for i in valid}
    assert E.p_grupos([1.0]) == 1.0 and E.p_grupos([1.0] * 11) < 0.01 and E.p_grupos([0.0, 0.0]) == 1.0
    assert E.holm({"a": 0.01, "b": 0.04, "c": 0.03}) == {"a": 0.03, "c": 0.06, "b": 0.06}


def _protocolo(tmp_path, monkeypatch, **mudancas):
    d_ = {**json.loads(E.PROTOCOLO.read_text(encoding="utf-8")), **mudancas}
    arq = tmp_path / "protocolo.json"
    arq.write_text(json.dumps(d_), encoding="utf-8")
    monkeypatch.setattr(E, "PROTOCOLO", arq)


def _proibido(*a):
    raise AssertionError("não deveria pedir chave nem chamar")


def test_coleta_paga_recusa_sem_autorizacao(tmp_path, monkeypatch):
    import coletar_ae
    _protocolo(tmp_path, monkeypatch, autorizado_usd=None)
    saida = []
    assert coletar_ae.main(["validacao"], pasta=tmp_path / "x", entrada=_proibido, senha=_proibido, saida=saida.append, transporte_factory=_proibido) == 2
    assert "RECUSADO" in saida[0] and not (tmp_path / "x").exists()


def test_coleta_soma_gasto_de_outras_avaliacoes_e_exige_validacao_completa(tmp_path, monkeypatch):
    import coletar_ae
    from datetime import datetime, timezone
    _protocolo(tmp_path, monkeypatch, autorizado_usd=0.5, parcela_diaria_usd=0.25, agentes=["PULSE"])
    outro = tmp_path / "outro.jsonl"
    outro.write_text(json.dumps({"dia": "2026-12-19", "custo_usd": 0.32}) + "\n", encoding="utf-8")
    agora = lambda: datetime(2026, 12, 19, 13, tzinfo=timezone.utc)
    saida = []
    assert coletar_ae.main(["validacao"], pasta=tmp_path / "x", entrada=lambda *_: "0,1", senha=_proibido, saida=saida.append,
                           transporte_factory=_proibido, outras=(outro,), relogio=agora) == 0
    assert any("Sem folga" in s for s in saida)
    assert coletar_ae.main(["teste"], pasta=tmp_path / "x", entrada=_proibido, senha=_proibido, saida=saida.append, transporte_factory=_proibido) == 2
    assert "faltam" in saida[-1]


def test_coleta_autorizada_roda_com_provedor_de_ensaio(tmp_path, monkeypatch):
    import coletar_ae
    from datetime import datetime, timezone
    _protocolo(tmp_path, monkeypatch, autorizado_usd=0.5, parcela_diaria_usd=0.25, agentes=["PULSE"])
    respostas = iter(["0", "0", "SIM"])
    saida = []
    assert coletar_ae.main(["validacao"], pasta=tmp_path / "x", entrada=lambda *_: next(respostas), senha=lambda *_: "sk-ant-FAKE", saida=saida.append,
                           transporte_factory=lambda chave: E.respondedor_de_ensaio, outras=(), relogio=lambda: datetime(2026, 12, 20, 1, tzinfo=timezone.utc)) == 0
    assert '"parou_por": null' in saida[-2] and "sk-ant" not in (tmp_path / "x" / "livro_ae.jsonl").read_text(encoding="utf-8")


def test_protocolo_registrado_confere():
    assert E.confere_congelado()
