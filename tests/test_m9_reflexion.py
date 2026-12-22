"""M9 missão 2: Reflexion experimental. Respostas simuladas servem SÓ para testar o mecanismo (nunca como prova de aprendizado)."""
import hashlib

import pytest

from palacio.evolucao import ev_memoria as EM, ev_reflexion as RX


def _item(i, cat="soma", regime="alta"):
    return RX.ItemExp(id=f"{cat}-{i}", categoria=cat, regime=regime, esperado=str(i * 2))


def agente_sim(item, licao):
    """SIMULADO: erra 'soma' sem lição de calcular; a lição 'calcular_antes' conserta; em 'texto' a lição piora (generalização indevida)."""
    if item.categoria == "soma":
        return item.esperado if licao is not None and licao.orientacao == "calcular_antes" else "errado"
    if item.categoria == "texto":
        return "errado" if licao is not None and licao.orientacao == "calcular_antes" else item.esperado
    return item.esperado


def _licao(**kw):
    base = dict(id="L1", agente="MAGNUS", texto="calcule antes de responder", orientacao="calcular_antes", chave="aritmetica",
                escopo=RX.Escopo(categorias=("soma",), regimes=("alta", "baixa")), origem="ia", suporte=("e1", "e2", "e3"),
                valido_ate="2027-12-31T00:00:00Z", criada_em="2026-12-01T00:00:00Z")
    base.update(kw)
    return RX.Licao(**base)


def _val(n=30):
    return [_item(i) for i in range(1000, 1000 + n)]


def _fora(n=20):
    return [_item(i, cat="texto") for i in range(2000, 2000 + n)]


def _gen(n=10):
    return [_item(i) for i in range(1, 1 + n)]


def test_licao_boa_aprovada_no_experimento_independente():
    r = RX.experimento_independente(_licao(), agente_sim, validacao=_val(), fora_do_escopo=[_item(i, cat="fisico") for i in range(3000, 3020)], geracao=_gen())
    assert r["veredito"] == "aprovada" and r["regressoes"] == 0 and r["ic95_dif"][0] > 0 and r["n"] == 30


def test_vazamento_geracao_validacao_recusado():
    with pytest.raises(RX.VazamentoError):
        RX.experimento_independente(_licao(), agente_sim, validacao=_val() + _gen()[:1], fora_do_escopo=[], geracao=_gen())


def test_licao_sem_efeito_rejeitada():
    def indiferente(item, licao):
        return "errado" if item.categoria == "soma" else item.esperado
    r = RX.experimento_independente(_licao(), indiferente, validacao=_val(), fora_do_escopo=[], geracao=_gen())
    assert r["veredito"] == "rejeitada"


def test_amostra_pequena_nunca_aprova():
    r = RX.experimento_independente(_licao(), agente_sim, validacao=_val(5), fora_do_escopo=[], geracao=_gen())
    assert r["veredito"] == "rejeitada" and "amostra" in r["motivo"]


def test_generalizacao_indevida_rejeitada():
    r = RX.experimento_independente(_licao(), agente_sim, validacao=_val(), fora_do_escopo=_fora(), geracao=_gen())
    assert r["veredito"] == "rejeitada" and "fora do escopo" in r["motivo"]


def test_placebo_com_ruido_quase_nunca_passa():
    aprovadas = 0
    for s in range(60):
        def ruido(item, licao, s=s):                       # acerto aleatório (~70%) idêntico em distribuição com e sem lição
            h = int(hashlib.sha256(f"{s}|{item.id}|{licao is not None}".encode()).hexdigest(), 16) % 100
            return item.esperado if h < 70 else "errado"
        aprovadas += RX.experimento_independente(_licao(), ruido, validacao=_val(40), fora_do_escopo=[], geracao=_gen())["veredito"] == "aprovada"
    assert aprovadas <= 3                                   # falso positivo <= 5%


def _experiencia(**kw):
    e = {"id": "e1", "agente": "MAGNUS", "regime": "alta", "tipo_tarefa": "soma", "contexto": "capital 1000 taxa 0,3%", "decisao": "1996", "resultado": "esperado 2000",
         "qualidade": "ruim", "possivel_erro": "aritmetica"}
    e.update(kw)
    return e


def test_reflexao_falsa_numero_inventado_rejeitada():
    ref = RX.Reflexao(experiencia="e1", agente="MAGNUS", texto="errei porque a taxa era 7,5%", numeros_citados=("7,5",), categoria_erro="aritmetica")
    assert RX.verificar_reflexao(ref, _experiencia()) == "rejeitada"


def test_reflexao_verdadeira_vira_hipotese_nunca_verificada():
    ref = RX.Reflexao(experiencia="e1", agente="MAGNUS", texto="errei a conta com taxa 0,3%", numeros_citados=("0,3",), categoria_erro="aritmetica")
    assert RX.verificar_reflexao(ref, _experiencia()) == "hipotese"      # fatos conferem, mas continua hipótese até o experimento


def test_reflexao_sobre_decisao_boa_ou_sem_erro_rejeitada():
    ref = RX.Reflexao(experiencia="e1", agente="MAGNUS", texto="errei", numeros_citados=(), categoria_erro="aritmetica")
    assert RX.verificar_reflexao(ref, _experiencia(qualidade="boa", possivel_erro=None)) == "rejeitada"
    assert RX.verificar_reflexao(ref, _experiencia(possivel_erro="logico")) == "rejeitada"      # categoria diverge do diagnóstico


def test_prejuizo_isolado_nao_e_prova():
    assert RX.suporte_suficiente(("e1",)) == "hipotese"
    assert RX.suporte_suficiente(("e1", "e2", "e3")) == "verificada"


def test_verificar_plugavel_e_ia_nunca_verifica_sozinha():
    reg = RX.Verificadores()
    a = RX.Afirmacao(texto="2+2=4", tipo="aritmetica", origem="ia")
    assert reg.verificar(a) == "hipotese"                               # sem verificador registrado: hipótese
    reg.registrar("aritmetica", lambda af: "verificada")
    assert reg.verificar(a) == "hipotese"                               # IA sem evidência independente: teto hipótese
    assert reg.verificar(RX.Afirmacao(texto="2+2=4", tipo="aritmetica", origem="ia", evidencias=("calculadora",))) == "verificada"
    reg.registrar("sem_evidencia", lambda af: "verificada")
    assert reg.verificar(RX.Afirmacao(texto="x", tipo="sem_evidencia", origem="ia", evidencias=())) == "hipotese"   # IA sem evidência independente: teto = hipótese
    reg.registrar("ruim", lambda af: "talvez")
    with pytest.raises(ValueError):
        reg.verificar(RX.Afirmacao(texto="x", tipo="ruim", origem="humano", evidencias=("a",)))


def test_contradicao_com_licao_validada_e_expiracao():
    validada = _licao(id="V1", orientacao="nao_calcular")
    nova = _licao(id="N1", orientacao="calcular_antes")
    assert RX.contradiz(nova, [validada]) is True
    assert RX.contradiz(nova, [_licao(id="V2", chave="outra", orientacao="nao_calcular")]) is False
    assert RX.vigente(_licao(), regime="alta", agora="2027-01-01T00:00:00Z")
    assert not RX.vigente(_licao(), regime="crise", agora="2027-01-01T00:00:00Z")           # fora do regime de origem
    assert not RX.vigente(_licao(valido_ate="2026-12-15T00:00:00Z"), regime="alta", agora="2027-01-01T00:00:00Z")   # expirada


def test_ciclo_completo_grava_na_memoria_so_apos_aprovacao(tmp_path):
    m = EM.MemoriaEpisodica(tmp_path / "m.sqlite")
    for i in (1, 2, 3):
        m.registrar_decisao(id=f"e{i}", agente="MAGNUS", versao_agente="v1", decidido_em=f"2026-12-0{i}T10:00:00Z", dados_ate=f"2026-12-0{i}T10:00:00Z", regime="alta",
                            tipo_tarefa="soma", contexto="capital 1000 taxa 0,3%", decisao="1996", confianca=0.95, evidencias=[])
        m.registrar_resultado(f"e{i}", "MAGNUS", f"2026-12-0{i}T11:00:00Z", resultado="esperado 2000")
        m.registrar_avaliacao(f"e{i}", "MAGNUS", f"2026-12-0{i}T11:00:00Z", qualidade="ruim", possivel_erro="aritmetica")

    def gerador(exps):                                       # SIMULADO e determinístico
        return RX.Reflexao(experiencia=exps[0]["id"], agente="MAGNUS", texto="errei a conta com taxa 0,3%", numeros_citados=("0,3",), categoria_erro="aritmetica",
                           hipotese="calcule antes de responder", orientacao="calcular_antes", chave="aritmetica")
    ciclo = RX.CicloReflexion(m, gerador=gerador, agente_exec=agente_sim, verificadores=RX.Verificadores())
    out = ciclo.executar("MAGNUS", ["e1", "e2", "e3"], validacao=_val(), fora_do_escopo=[_item(i, cat="fisico") for i in range(3000, 3020)], geracao=_gen(),
                         agora="2026-12-10T00:00:00Z", escopo=RX.Escopo(categorias=("soma",), regimes=("alta",)))
    assert out["estado"] == "validada" and out["rotulo"] == "SIMULADO: valida o mecanismo, não prova aprendizado"
    v = m.visao("2026-12-11T00:00:00Z").obter("e1", "MAGNUS")
    assert v["estado_validacao"] == "validada" and v["revisor"] != "MAGNUS"
    # lição ruim: nunca chega a validada
    def ruim(exps):
        return RX.Reflexao(experiencia="e1", agente="MAGNUS", texto="x 9,9", numeros_citados=("9,9",), categoria_erro="aritmetica", hipotese="h", orientacao="calcular_antes", chave="k")
    out2 = RX.CicloReflexion(m, gerador=ruim, agente_exec=agente_sim, verificadores=RX.Verificadores()).executar(
        "MAGNUS", ["e1", "e2", "e3"], validacao=_val(), fora_do_escopo=[], geracao=_gen(), agora="2026-12-10T00:00:00Z", escopo=RX.Escopo(("soma",), ("alta",)))
    assert out2["estado"] == "rejeitada"
