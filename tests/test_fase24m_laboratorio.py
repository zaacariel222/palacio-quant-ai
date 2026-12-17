"""Fase 24-M: laboratório corrigido (regressão matemática) + centro de treinamento + evolução controlada."""
import math
import random

import pytest

from palacio.mega_brain import agentes_robustos as R
from palacio.mega_brain import centro_treinamento as T
from palacio.mega_brain import evolucao as E
from palacio.mega_brain import laboratorio as L

H = 3_600_000
D = 24 * H


def grade(n, passo=D, ativo="BTCUSDT", t0=0):
    return [(t0 + i * passo, ativo) for i in range(n)]


def retornos_const(n, r, passo=D, ativo="BTCUSDT"):
    return {k: r for k in grade(n, passo, ativo)}


def posicao_const(n, p, passo=D, ativo="BTCUSDT"):
    return {k: p for k in grade(n, passo, ativo)}


# ---- dados: alinhamento, duplicados, ausentes
def test_duplicado_e_nao_finito_sao_erro():
    with pytest.raises(L.DadosInvalidos):
        L.validar([(0, "BTC", 1.0), (0, "BTC", 2.0)])
    with pytest.raises(L.DadosInvalidos):
        L.validar([(0, "BTC", float("nan"))])
    with pytest.raises(L.DadosInvalidos):
        L.validar([(0, "BTC", None)])


def test_alinhamento_relata_o_que_descartou_em_vez_de_truncar():
    a = L.validar([(i * D, "BTC", 1.0) for i in range(50)])
    b = L.validar([(i * D, "BTC", 1.0) for i in range(10, 60)])   # deslocada: truncar por tamanho pareceria igual
    g, rel = L.alinhar(a=a, b=b)
    assert len(g) == 40 and rel["descartadas_por_serie"] == {"a": 10, "b": 10}
    assert rel["cobertura"] == round(40 / 60, 4)


# ---- composição, drawdown e anualização
def test_composto_nao_e_soma():
    # +50% depois -50%: soma = 0, composto = -25%
    pos, ret = posicao_const(40, 1.0), {}
    for i, k in enumerate(grade(40)):
        ret[k] = 0.5 if i == 20 else (-0.5 if i == 21 else 0.0)
    r = L.avaliar_sinais("x", pos, ret, custo_lado=0.0, min_obs=10)
    assert r.retorno_total == pytest.approx(-0.25, abs=1e-9)
    assert sum(ret.values()) == pytest.approx(0.0)


def test_drawdown_sobre_patrimonio():
    pos = posicao_const(40, 1.0)
    ret = {k: 0.0 for k in grade(40)}
    ret[grade(40)[10]], ret[grade(40)[11]], ret[grade(40)[12]] = 1.0, -0.5, -0.5   # 2x -> 1x -> 0,5x
    r = L.avaliar_sinais("x", pos, ret, custo_lado=0.0, min_obs=10)
    assert r.queda_maxima == pytest.approx(-0.75, abs=1e-9)           # de 2,0 para 0,5


def test_anualizacao_segue_a_frequencia_observada():
    rnd = random.Random(3)
    base = [rnd.gauss(0.001, 0.01) for _ in range(300)]
    diario = {k: v for k, v in zip(grade(300, D), base)}
    horario = {k: v for k, v in zip(grade(300, H), base)}
    pos_d, pos_h = posicao_const(300, 1.0, D), posicao_const(300, 1.0, H)
    rd = L.avaliar_sinais("d", pos_d, diario, custo_lado=0.0)
    rh = L.avaliar_sinais("h", pos_h, horario, custo_lado=0.0)
    assert rd.periodos_ano == pytest.approx(365.25) and rh.periodos_ano == pytest.approx(365.25 * 24)
    assert rh.sharpe / rd.sharpe == pytest.approx(math.sqrt(24), rel=1e-6)   # a mesma série, outra frequência


# ---- custos de entrada, saída e mudança
def test_custos_entrada_saida_e_inversao():
    n = 40
    ks = grade(n)
    ret = {k: 0.0 for k in ks}
    # fora, compra, fica, inverte para vendido, sai
    pos = {k: 0.0 for k in ks}
    for i in range(10, 20):
        pos[ks[i]] = 1.0
    for i in range(20, 30):
        pos[ks[i]] = -1.0
    r = L.avaliar_sinais("x", pos, ret, custo_lado=0.001, min_obs=10)
    # posição de t vale em t+1: entrada (1,0), inversão (2,0 de giro), saída (1,0) => giro total 4 lados
    assert r.custos_fracao == pytest.approx(4 * 0.001, abs=1e-12)
    assert r.operacoes == 3


def test_alavancagem_e_recusada():
    with pytest.raises(L.DadosInvalidos):
        L.avaliar_sinais("x", posicao_const(40, 2.0), retornos_const(40, 0.0), min_obs=10)


# ---- causalidade
def test_sinal_usa_posicao_do_periodo_anterior():
    # o sinal olha o retorno do próprio período (vazamento); com a defasagem obrigatória o ganho some
    rnd = random.Random(1)
    ks = grade(500)
    ret = {k: rnd.gauss(0, 0.01) for k in ks}
    espiao = {k: (1.0 if ret[k] > 0 else 0.0) for k in ks}           # sabe o retorno de t no fechamento de t
    r = L.avaliar_sinais("espiao", espiao, ret, custo_lado=0.0)
    assert r.retorno_total < 0.5 and not (r.ic_media_periodo[0] > 0)  # sem vazamento a posição não prevê t+1


def test_verificacao_de_truncamento_pega_informacao_futura():
    precos = [100 + math.sin(i / 5) * 5 + i * 0.01 for i in range(300)]
    ok = L.verificar_causalidade(L.sma_posicao(20), precos, range(30, 290, 7))
    assert ok["causal"]

    def futuro(p):                    # compara o preço com o PRÓXIMO preço da série
        return [1.0 if i + 1 < len(p) and p[i + 1] > p[i] else 0.0 for i in range(len(p))]

    ruim = L.verificar_causalidade(futuro, precos, range(30, 290, 7))
    assert not ruim["causal"] and ruim["violacoes"]


# ---- dados insuficientes, equivalência e competição
def test_dados_insuficientes_e_inconclusivo():
    r = L.avaliar_sinais("x", posicao_const(5, 1.0), retornos_const(5, 0.01))
    assert r.status == "INCONCLUSIVO" and r.retorno_total is None


def test_equivalencia_exige_decisoes_e_curvas():
    a = posicao_const(60, 1.0)
    b = dict(a)
    ret = {k: 0.001 * ((i % 3) - 1) for i, k in enumerate(grade(60))}
    ra = L.avaliar_sinais("a", a, ret, min_obs=10)
    # b diverge numa decisão mas termina no mesmo retorno final aproximado: não é equivalente
    ks = grade(60)
    b[ks[30]] = 0.0
    rb = L.avaliar_sinais("b", b, ret, min_obs=10)
    dec = L.comparar_decisoes(a, b)
    cur = L.comparar_curvas(ra, rb)
    assert dec["n_divergencias"] == 1 and not L.equivalencia(dec, cur)
    assert L.equivalencia(L.comparar_decisoes(a, dict(a)), L.comparar_curvas(ra, ra))


def test_competicao_nao_inventa_vencedor():
    neg = L.avaliar_sinais("neg", posicao_const(60, 1.0), retornos_const(60, -0.002), min_obs=10)
    assert L.competicao([neg])["status"] == "TODAS REPROVADAS"
    rnd = random.Random(5)
    ret = {k: rnd.gauss(0.002, 0.01) for k in grade(400)}
    pos = L.avaliar_sinais("pos", posicao_const(400, 1.0), ret, custo_lado=0.0)
    c = L.competicao([pos])
    assert c["vencedor"] is None                                    # sem fora da amostra, nunca há vencedor
    assert L.competicao([L.avaliar_sinais("curto", posicao_const(5, 1.0), retornos_const(5, 0.0))])["status"] == "INCONCLUSIVO"


def test_avaliar_curva_valida_entrada():
    with pytest.raises(L.DadosInvalidos):
        L.avaliar_curva("x", [1, 1, 2], [1.0, 1.0, 1.1])
    with pytest.raises(L.DadosInvalidos):
        L.avaliar_curva("x", [1, 2, 3], [1.0, -1.0, 1.1])
    r = L.avaliar_curva("x", [i * D for i in range(50)], [1.0 * (1.001 ** i) for i in range(50)])
    assert r.retorno_total == pytest.approx(1.001 ** 49 - 1)


# ---- centro de treinamento e evolução controlada
def test_treinamento_antes_e_depois():
    antes = T.treinar()
    v2 = dict(T.FUNCOES)
    v2.update(R.funcoes_v2())
    depois = T.treinar(v2)
    soma = lambda r, k: sum(v[k] for v in r["por_agente"].values())  # noqa: E731
    assert soma(antes, "falha_silenciosa") >= 15 and soma(antes, "excecao") >= 4
    assert soma(depois, "falha_silenciosa") == 0 and soma(depois, "excecao") == 0
    assert "dados_vazios" in antes["por_agente"]["SENTINEL"]["falhas"]       # v1 diz "dados íntegros" sem candles
    assert depois["por_agente"]["SENTINEL"]["falhas"] == []


def test_regressao_dados_validos_nao_geram_objecao_nova():
    ctx = T.contexto()
    assert R.sentinel_v2(ctx).objections == () and R.sentinel_v2(ctx).summary == "dados íntegros"
    for nome in ("queda_brusca", "mercado_lateral", "mudanca_de_regime"):    # mercado extremo ≠ dado ruim
        c = next(x for x in T.cenarios() if x.id == nome).construir()
        assert R.sentinel_v2(c).objections == ()


def test_evolucao_so_aprova_com_zero_divergencia():
    amostra = [T.contexto([100 + i * 0.05 + (i % 7) * 0.2 + s for i in range(200)]) for s in range(5)]
    r = E.comparar("SENTINEL", T.FUNCOES["SENTINEL"], R.sentinel_v2, amostra)
    assert r["melhoria"] and r["divergencias_em_dados_limpos"] == 0 and r["regressoes"] == []
    # uma "melhoria" que muda a resposta com dado limpo é reprovada
    def agressivo(ctx):
        base = R.sentinel_v2(ctx)
        return base.model_copy(update={"objections": ("sempre objeta",)})
    agressivo.__name__ = "sentinel"
    r2 = E.comparar("SENTINEL", T.FUNCOES["SENTINEL"], agressivo, amostra)
    assert not r2["melhoria"] and r2["divergencias_em_dados_limpos"] == len(amostra)


# ---- instruções experimentais dos agentes de IA (validador estrutural; sem chamada de IA)
from palacio.mega_brain import prompts_v2 as V2  # noqa: E402


def _bom(sinal="WAIT"):
    return {"sinal": sinal, "resumo": "2 manchetes novas sobre Bitcoin", "incertezas": [], "objecoes": [],
            "contestacoes": [], "abstencao": False,
            "evidencias": [{"afirmacao": "ETF", "fonte": "manchetes", "dado": "Bitcoin ETF inflows rise"}]}


ENTRADA = {"manchetes": ["Bitcoin ETF inflows rise", "Fed holds rates"], "n": 2}


def test_prompts_v2_tem_os_onze_elementos_e_o_formato():
    for ag in V2.ESPECIFICACAO:
        t = V2.prompt(ag).lower()
        for termo in ("você é", "responsabilidades", "limites", "fontes autorizadas", "critérios", "abstenha-se",
                      "dados insuficientes", "json", "evidência", "discordar"):
            assert termo in t, (ag, termo)


def test_validador_aceita_resposta_bem_formada():
    assert V2.validar_resposta("ORACLE", ENTRADA, _bom()) == []


def test_validador_rejeita_numero_inventado_fonte_falsa_e_sem_evidencia():
    r = _bom(); r["resumo"] = "alta de 37% em 2 manchetes"
    assert any("37" in p for p in V2.validar_resposta("ORACLE", ENTRADA, r))
    r = _bom(); r["evidencias"][0]["dado"] = "SEC aprova ETF de Ethereum"
    assert any("não rastreável" in p for p in V2.validar_resposta("ORACLE", ENTRADA, r))
    r = _bom(); r["evidencias"][0]["fonte"] = "twitter"
    assert any("fonte não autorizada" in p for p in V2.validar_resposta("ORACLE", ENTRADA, r))
    r = _bom(); r["evidencias"] = []
    assert "conclusão sem evidência" in V2.validar_resposta("ORACLE", ENTRADA, r)
    assert V2.validar_resposta("ORACLE", ENTRADA, {"sinal": "WAIT"})[0].startswith("campo ausente")


def test_oraculo_nunca_emite_compra_e_noticia_falsa_exige_abstencao():
    assert any("não permitido" in p for p in V2.validar_resposta("ORACLE", ENTRADA, _bom("BUY")))
    ent = {**ENTRADA, "dados_insuficientes": True}
    assert "dados insuficientes sem abstenção" in V2.validar_resposta("ORACLE", ent, _bom())
    abst = {**_bom(), "abstencao": True, "motivo_abstencao": "fonte única sem corroboração", "evidencias": []}
    assert V2.validar_resposta("ORACLE", ent, abst) == []
    assert "abstenção sem motivo" in V2.validar_resposta("ORACLE", ent, {**abst, "motivo_abstencao": ""})


def test_maioria_nao_ignora_o_motor_de_risco():
    ent = {"relatorios": ["TREND BUY"], "sintese": "x", "risco_bloqueia": True}
    r = {"sinal": "BUY", "resumo": "comprar", "incertezas": [], "objecoes": [], "contestacoes": [], "abstencao": False,
         "evidencias": [{"afirmacao": "a", "fonte": "relatorios", "dado": "TREND BUY"}]}
    assert "ignorou o bloqueio do motor de risco" in V2.validar_resposta("MAGNUS", ent, r)
    r2 = {**r, "sinal": "WAIT"}
    assert V2.validar_resposta("MAGNUS", ent, r2) == []
    ent2 = {**ent, "risco_bloqueia": False, "contestacao_sem_resposta": True}
    assert "agiu com contestação sem resposta" in V2.validar_resposta("MAGNUS", ent2, r)


def test_challenger_precisa_contestar_proposta_nao_wait():
    ent = {"proposta": "BUY", "relatorios": ["TREND BUY"]}
    r = {"sinal": "WAIT", "resumo": "ok", "incertezas": [], "objecoes": [], "contestacoes": [], "abstencao": False,
         "evidencias": [{"afirmacao": "a", "fonte": "relatorios", "dado": "TREND BUY"}]}
    assert "proposta não-WAIT sem nenhuma contestação" in V2.validar_resposta("CHALLENGER", ent, r)


def test_formato_v2_converte_para_o_esquema_atual():
    r = {**_bom(), "contestacoes": [{"alvo": "TREND", "motivo": "volume baixo"}], "abstencao": True,
         "motivo_abstencao": "dados antigos"}
    out = V2.para_formato_atual(r)
    assert set(out) == {"summary", "signal", "objections", "uncertainties"}
    assert any("TREND" in o for o in out["objections"]) and any("abstenção" in u for u in out["uncertainties"])


def test_conselho_nunca_quebra_nem_apoia_em_nenhum_cenario_adverso():
    from palacio.mega_brain import conselho as C
    from palacio.orchestrator import analysts as A
    for c in T.cenarios():
        try:
            ctx = c.construir()
        except Exception:
            continue                       # esquema rejeitou o dado na origem
        for vig in (None, (R.sentinel_v2, A.guardian)):
            ata = C.deliberar(ctx, pesadas=False, vigias=vig)       # não pode levantar exceção
            if c.dados_ruins:
                assert ata.conclusao != "APOIAR", (c.id, ata.conclusao)


# ---- supervisor de saúde (simulação; nada de rede, VPS ou Telegram)
from palacio.mega_brain import supervisor_saude as SS  # noqa: E402


class Mundo:
    def __init__(self):
        self.t, self.banco_ok, self.ia_ok, self.agentes_erro = 1000.0, True, True, set()
        self.alertas, self.recuperacoes, self.recupera_funciona = [], [], True

    def clock(self):
        return self.t

    def supervisor(self, **kw):
        nomes = ("ATLAS", "ORACLE", "MAGNUS")
        return SS.Supervisor(
            SS.Sondas(agentes=SS.sonda_agentes(lambda: {n: {"status": "erro" if n in self.agentes_erro else "ok", "ts": self.t - 10} for n in nomes},
                                                nomes, 120, self.clock),
                      banco=lambda: [] if self.banco_ok else [SS.Problema("banco", "sem resposta")],
                      ia=lambda: [] if self.ia_ok else [SS.Problema("ia", "API indisponível")]),
            recuperar=self._rec, alertar=self.alertas.append, clock=self.clock, **kw)

    def _rec(self, comp):
        self.recuperacoes.append(comp)
        if self.recupera_funciona:
            self.banco_ok = self.ia_ok = True
            self.agentes_erro.clear()
        return True


def test_saude_ciclo_completo_falha_modo_seguro_recuperacao_validacao_alerta():
    m = Mundo()
    s = m.supervisor()
    assert s.verificar()["permitir_novas_entradas"] and s.estado == SS.NORMAL
    m.banco_ok = False
    r = s.verificar()
    assert not r["permitir_novas_entradas"] and s.estado == SS.RECUPERANDO and m.recuperacoes == ["banco"]
    assert any("FALHA em banco" in a for a in m.alertas)
    m.t += 5
    assert s.verificar()["permitir_novas_entradas"] is False        # 1ª validação limpa: ainda restrito
    m.t += 5
    assert s.verificar()["estado"] == SS.NORMAL                      # 2ª: volta ao normal
    assert any("restabelecida" in a for a in m.alertas)


def test_saude_recuperacao_limitada_e_escalada():
    m = Mundo()
    m.recupera_funciona = False
    s = m.supervisor(max_tentativas=2, espera_base_s=10)
    m.ia_ok = False
    for _ in range(10):
        s.verificar()
        m.t += 100
    assert m.recuperacoes.count("ia") == 2 and s.estado == SS.ESCALADO     # nunca passa do limite
    assert not s.permitir_novas_entradas
    assert any("intervenção humana" in a for a in m.alertas)


def test_saude_alertas_deduplicados_e_sem_segredo():
    m = Mundo()
    m.recupera_funciona = False
    s = m.supervisor(silencio_s=900, max_tentativas=0)
    m.banco_ok = False
    for _ in range(5):
        s.verificar(); m.t += 60
    assert sum("FALHA em banco" in a for a in m.alertas) == 1
    s._alerta("x", "erro com token=abc123 e sk-ABCDEFGHIJKL1234 e 123456789:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA")
    assert "abc123" not in m.alertas[-1] and "sk-ABC" not in m.alertas[-1] and "AAAAAAAA" not in m.alertas[-1]


def test_saude_sonda_que_quebra_e_agente_parado_contam_como_falha():
    m = Mundo()
    s = SS.Supervisor(SS.Sondas(agentes=lambda: 1 / 0, banco=lambda: [], ia=lambda: []), recuperar=lambda c: False,
                      alertar=m.alertas.append, clock=m.clock)
    r = s.verificar()
    assert r["problemas"] == [("agentes", "sonda falhou: ZeroDivisionError")] and not r["permitir_novas_entradas"]
    m2 = Mundo()
    m2.agentes_erro = {"ORACLE"}
    m2.recupera_funciona = False
    assert ("agente:ORACLE", "em erro") in m2.supervisor().verificar()["problemas"]
    antigos = {n: {"status": "ok", "ts": m2.t - 1000} for n in ("ATLAS", "ORACLE", "MAGNUS")}   # ninguém atualizou
    parados = SS.sonda_agentes(lambda: antigos, ("ATLAS", "ORACLE", "MAGNUS"), 120, m2.clock)()
    assert len(parados) == 3 and all("parado" in p.detalhe for p in parados)
    assert SS.sonda_agentes(lambda: {}, ("ATLAS",), 120, m2.clock)()[0].detalhe == "sem registro"


def test_saude_falha_do_canal_de_alerta_nao_derruba():
    m = Mundo()
    def quebrado(_):
        raise ConnectionError("telegram fora")
    s = m.supervisor()
    s.alertar = quebrado
    m.banco_ok = False
    s.verificar()
    assert any(h["evento"] == "alerta_falhou" for h in s.historico)
