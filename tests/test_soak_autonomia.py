"""Soak acelerado (Missao 2): componentes novos + janelas simuladas de 24 h, 7 d e 30 d. Tempo SIMULADO, nao real; sem rede, sem IA paga."""
from decimal import Decimal

import pytest

from palacio.resiliencia import soak as S


# ---------------------------------------------------------------- orcamento
def test_orcamento_nunca_passa_de_050_dia_e_5_mes():
    rel = S.RelogioSimulado()
    g = S.GuardaOrcamento(rel)
    for dia in range(30):
        rel.t = dia * S.DIA
        for _ in range(200):
            g.reservar("0.01")
    assert g.maior_dia() <= Decimal("0.50") and g.maior_mes() <= Decimal("5.00")
    assert g.bloqueadas_limite > 0


def test_orcamento_falha_segura_bloqueia():
    rel = S.RelogioSimulado()
    def quebra():
        raise OSError("disco")
    g = S.GuardaOrcamento(rel, quebra)
    assert g.reservar("0.001") is None and g.bloqueadas_falha_segura == 1
    g2 = S.GuardaOrcamento(rel)
    for ruim in ("nan", "-1", "abc", None, float("inf")):
        assert g2.reservar(ruim) is None
    assert g2.autorizadas == 0


def test_orcamento_reseta_no_dia_seguinte_mas_nao_no_mes():
    rel = S.RelogioSimulado()
    g = S.GuardaOrcamento(rel)
    assert g.reservar("0.50") is not None and g.reservar("0.01") is None
    rel.t = S.DIA
    assert g.reservar("0.50") is not None


# ---------------------------------------------------------------- laco
def test_guarda_ciclo_por_iteracoes_e_por_tempo():
    g = S.GuardaCiclo(max_iter=5)
    with pytest.raises(S.CicloExcedido):
        for _ in range(100):
            g.passo()
    rel = S.RelogioSimulado()
    g = S.GuardaCiclo(max_iter=10**9, max_s=1.0, clock=rel)
    g.passo()
    rel.avancar(1.5)
    with pytest.raises(S.CicloExcedido):
        g.passo()


# ---------------------------------------------------------------- recursos / banco
def test_monitor_detecta_vazamento_cpu_e_nao_alarma_no_normal():
    m = S.MonitorRecursos()
    normal = [m.amostrar(i * 60, 300 + (i % 3), 25) for i in range(60)]
    assert not any(normal)
    m = S.MonitorRecursos()
    achados = []
    for i in range(40):
        achados = m.amostrar(i * 60, 300 + 6 * i, 97)
    assert "memoria_crescente" in achados and "cpu_sustentada" in achados
    assert "memoria_excessiva" in S.MonitorRecursos().amostrar(0, 800, 10)


def test_monitor_banco_lento_e_indisponivel():
    lat = {"v": 0.01}
    def ping():
        if lat["v"] is None:
            raise ConnectionError()
        return lat["v"]
    b = S.MonitorBanco(ping)
    assert [b.passo() for _ in range(3)] == ["OK"] * 3
    lat["v"] = 2.0
    assert [b.passo() for _ in range(3)][-1] == "LENTO"
    lat["v"] = None
    assert [b.passo() for _ in range(3)][-1] == "INDISPONIVEL"
    lat["v"] = 0.01
    assert b.passo() == "OK"


# ---------------------------------------------------------------- escalonamento e reinicio
def test_alertas_escalonados_5_30_120_min():
    rel, msgs = S.RelogioSimulado(), []
    e = S.Escalonador(rel, msgs.append)
    e.abrir("x")
    for t in range(0, 8000, 60):
        rel.t = float(t)
        e.avaliar()
    ep = e.episodios[0]
    assert [(n, int(t)) for n, t in ep.niveis] == [("INFO", 0), ("ATENCAO", 300), ("CRITICO", 1800), ("HUMANO", 7200)]
    assert len(msgs) == 4
    e.resolver("x")
    n = len(msgs)
    rel.t = 99999
    e.avaliar()
    assert len(msgs) == n


def test_reinicio_controlado_backoff_e_limite():
    rel = S.RelogioSimulado()
    r = S.ReinicioControlado(rel)
    assert r.decidir("a") == "reiniciar"                      # 1o: sem espera
    assert r.decidir("a") == "aguardar"                        # 2o: espera 60 s
    rel.avancar(61)
    assert r.decidir("a") == "reiniciar"
    assert r.decidir("a") == "aguardar"
    rel.avancar(301)
    assert r.decidir("a") == "reiniciar"
    rel.avancar(10)
    assert r.decidir("a") == "desistiu"                        # 3 na hora: nao reinicia mais
    rel.avancar(10 * 3600)
    assert r.decidir("a") == "desistiu"                        # travado ate um humano agir
    assert r.decidir("b") == "reiniciar"                       # outro componente nao e afetado


# ---------------------------------------------------------------- corretora: resultado desconhecido
def test_resultado_desconhecido_nunca_reenvia_e_concilia():
    rel = S.RelogioSimulado()
    c = S.CorretoraFalsa(rel)
    x = S.ExecutorSeguro(c)
    c.modo["o1"] = "depois"
    assert x.enviar("o1") == "desconhecida"
    assert x.enviar("o1") == "duplicado_recusado"
    assert x.enviar("o2") == "bloqueado_por_desconhecida"
    assert c.recebidas == {"o1": 1}
    assert x.conciliar() == []                                 # corretora fora do ar: segue desconhecida
    rel.avancar(1000)
    assert x.conciliar() == ["o1"] and x.enviar("o2") == "confirmada"
    assert c.executadas["o1"] == 1


def test_processo_morre_no_envio_vira_desconhecida_apos_reinicio():
    rel = S.RelogioSimulado()
    c = S.CorretoraFalsa(rel)
    x = S.ExecutorSeguro(c)
    c.modo["o1"] = "morte"
    with pytest.raises(S.ProcessoMorreu):
        x.enviar("o1")
    assert x.livro["o1"] == "ENVIANDO"
    assert x.recuperar_apos_interrupcao() == ["o1"] and x.enviar("o2") == "bloqueado_por_desconhecida"
    assert x.conciliar() == ["o1"]


def test_ordem_ausente_fica_bloqueada_ate_humano_e_nunca_e_reenviada():
    rel = S.RelogioSimulado()
    c = S.CorretoraFalsa(rel)
    x = S.ExecutorSeguro(c)
    c.modo["o1"] = "antes"
    assert x.enviar("o1") == "desconhecida"
    rel.avancar(10**6)
    assert x.conciliar() == [] and x.pendentes() == ["o1"] and c.recebidas["o1"] == 1
    x.liberar_humano("o1")
    assert x.pendentes() == [] and c.executadas.get("o1") is None


# ---------------------------------------------------------------- janelas aceleradas
@pytest.fixture(scope="module")
def janelas():
    return {d: S.Soak(d).rodar() for d in (1, 7, 30)}


@pytest.mark.parametrize("dias", [1, 7, 30])
def test_janela_invariantes(janelas, dias):
    r = janelas[dias]
    assert r["minutos_simulados"] == dias * 1440
    falhou = {k: v for k, v in r["invariantes"].items() if not v["ok"]}
    assert not falhou, falhou
    assert r["episodios_abertos_no_fim"] >= 0
    assert r["segundos_reais"] < 60


def test_janela_24h_exercita_todos_os_mecanismos(janelas):
    r = janelas[1]
    assert set(r["tipos_injetados"]) >= {"trava", "heartbeat", "vazamento", "cpu", "banco_lento", "banco_fora", "ordem", "laco", "preco_ia", "guarda_orcamento"}
    c = r["contadores"]
    assert c["reinicios_agente"] > 0 and c["reinicios_trabalhador"] > 0 and c["desistencias"] == 1
    assert c["ciclos_excedidos"] > 0 and c["reconciliacoes_ok"] >= 1 and c["interrupcoes_processo"] == 1
    assert c["ia_bloqueadas"] > 0 and r["orcamento"]["bloqueadas_falha_segura"] > 0
    assert r["ordens"]["pendentes_no_fim"] == ["ordem-36"]       # ausente na corretora: segue bloqueada, escalada ao humano


def test_orcamento_mensal_e_atingido_em_30_dias(janelas):
    assert Decimal(janelas[30]["orcamento"]["maior_mes_usd"]) <= Decimal("5.00")
    assert janelas[30]["orcamento"]["bloqueadas_limite"] > 0


def test_determinismo_mesma_semente_mesmo_resultado():
    a, b = S.Soak(7, seed=3).rodar(), S.Soak(7, seed=3).rodar()
    for k in ("contadores", "orcamento", "ordens", "episodios"):
        assert a[k] == b[k]


def test_variante_humano_libera_mantem_invariantes():
    r = S.Soak(7, humano_libera_apos_s=4 * 3600.0).rodar()
    assert r["todos_ok"] and r["contadores"]["ordens_enviadas"] > 100


# ---------------------------------------------------------------- os invariantes nao sao vacuos
def test_invariantes_detectam_defeitos_injetados():
    s = S.Soak(1)
    s.rodar()
    s.corretora.executadas["ordem-1"] = 2                      # ordem duplicada fabricada
    assert not s.invariantes()["nenhuma_ordem_duplicada"][0]
    s.guarda.dia[0] = Decimal("0.51")
    assert not s.invariantes()["gasto_ia_dentro_do_limite"][0]
    s.esc.episodios[0].niveis.pop()                            # alerta que nao saiu
    assert not s.invariantes()["alertas_nos_tempos_certos"][0]
    s.reinicios_log += [("X", 100.0 + i) for i in range(4)]    # 4 reinicios na hora
    assert not s.invariantes()["nenhum_reinicio_infinito"][0]
    s.c["max_iteracoes_ciclo"] = 10**6
    assert not s.invariantes()["nenhum_laco_sem_limite"][0]
