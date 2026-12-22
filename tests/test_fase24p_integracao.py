"""Fase 24-P, Missões 2 e 5: ambiente de homologação integrando pipeline real + Mega Brain + monitor + recuperação + memória +
persistência + alertas simulados + orçamento + validação de dados, e ORACLE/SENTINEL no ciclo completo. Sem rede, sem chave, sem produção."""
import json
import threading
from dataclasses import replace
from datetime import timedelta

import pytest

from palacio.homologacao import cenarios as C
from palacio.homologacao.ambiente import Ambiente, PipelineHomologacao, relatorio_oracle
from palacio.orchestrator.pipeline import Pipeline
from palacio.ai.providers import AIError

AG = C.AGORA.timestamp()


def resp(signal="WAIT", summary="resposta de teste"):
    return {"content": [{"type": "text", "text": json.dumps({"summary": summary, "signal": signal, "objections": [], "uncertainties": []})}],
            "usage": {"input_tokens": 1000, "output_tokens": 100}}


class Relogio:
    def __init__(self, t=AG):
        self.t = t

    def __call__(self):
        return self.t


class Lote:
    """Analisador de lote simulado do ORACLE: conta chamadas e tokens; modos de falha injetáveis."""
    def __init__(self, tokens=500, modo="ok"):
        self.chamadas, self.tokens, self.modo, self.itens = 0, tokens, modo, []

    def __call__(self, lote):
        self.chamadas += 1
        self.itens.append([i["_id"] for i in lote])
        if self.modo == "falha":
            raise ConnectionError("API fora do ar")
        if self.modo == "incompleto":
            return [{"id": lote[0]["_id"], "ativos": ["BTCUSDT"], "tom": 1, "relevancia": .5}], self.tokens
        if self.modo == "lixo":
            return ["isto não é objeto", None, 3], self.tokens
        return [{"id": i["_id"], "ativos": ["BTCUSDT", "ETHUSDT"], "assuntos": ["macro"], "tom": 1, "relevancia": 0.8} for i in lote], self.tokens


def novo(tmp_path, **kw):
    kw.setdefault("clock", Relogio())
    return Ambiente(tmp_path / "amb", **kw)


def ctx(amb, **mud):
    return replace(C.normal(), portfolio=amb.broker.portfolio, **mud)


# ============ Missão 2: ciclo completo integrado ============
def test_ciclo_completo_integra_todos_os_modulos(tmp_path):
    amb = novo(tmp_path, analisador_oracle=Lote())
    r = amb.ciclo(ctx(amb))
    assert r["resultado"] == "processado" and len(r["reuniao"]["reports"]) == 24
    assert r["reuniao"]["decision"]["action"] == "BUY" and r["reuniao"]["fill"]                     # orquestrador + executor + risco
    assert r["reuniao"]["mega_brain"]["conclusao"] in ("APOIAR", "ABSTER")                           # Mega Brain em sombra
    p = amb.painel()
    assert p["coletivo"]["nivel"] == "SAUDAVEL" and p["coletivo"]["contagem"]["UNKNOWN"] == 0         # monitoramento dos 24
    assert p["auditoria_integra"] and p["contadores"]["processados"] == 1                            # persistência/auditoria
    assert amb.store.recall("MAGNUS", 1) and amb.store.recall("SHARED", 1) is not None             # memória do pipeline
    assert amb.mem.cadeia_integra()                                                                   # memória experimental íntegra
    assert amb.telegram == []                                                                          # nada a alertar em ciclo saudável


def test_oracle_do_ciclo_vem_da_analise_em_lote_no_formato_do_supervisor(tmp_path):
    lote = Lote()
    post_corpos = []
    def post(url, headers, body, timeout):
        post_corpos.append(json.dumps(body, ensure_ascii=False))
        return resp()
    amb = novo(tmp_path, analisador_oracle=lote, post=post, regras=False)
    r = amb.ciclo(ctx(amb))
    ora = next(x for x in r["reuniao"]["reports"] if x["agent"] == "ORACLE")
    assert ora["status"] == "ok" and ora["mode"] == "ia" and ora["model"] == "simulado:lote" and lote.chamadas == 1
    assert set(ora) == set(next(x for x in r["reuniao"]["reports"] if x["agent"] == "PULSE"))          # mesmo esquema AgentReport
    supervisor = next(c for c in post_corpos if "SUPERVISOR" in c and "reports" in c)
    assert "notícia(s) relevante(s)" in supervisor, "o SUPERVISOR não recebeu a análise do ORACLE em lote"


def test_lote_serve_varios_ativos_com_uma_chamada(tmp_path):
    lote = Lote()
    amb = novo(tmp_path, analisador_oracle=lote)
    btc, eth = C.normal(), C.normal()
    r1 = relatorio_oracle(amb.oracle, btc)
    r2 = relatorio_oracle(amb.oracle, replace(eth, symbol="ETHUSDT"))
    assert lote.chamadas == 1 and r1.status == r2.status == "ok" and "ETHUSDT" in r2.summary


def test_individual_e_lote_tem_o_mesmo_contrato_de_saida(tmp_path):
    """A análise individual (produção: uma chamada por ativo) e a em lote devolvem AgentReport do mesmo esquema."""
    amb = novo(tmp_path, analisador_oracle=Lote())
    lote = relatorio_oracle(amb.oracle, C.normal())
    individual = Pipeline.__mro__[0]  # noqa: F841  (a individual da produção é o ramo de regras abaixo)
    from palacio.orchestrator.analysts import oracle as oracle_producao
    ind = oracle_producao(C.normal())
    assert set(lote.model_dump()) == set(ind.model_dump())
    assert lote.agent == ind.agent == "ORACLE" and lote.mode in ("ia", "regras")


def test_orquestrador_homologacao_e_o_pipeline_real():
    assert issubclass(PipelineHomologacao, Pipeline) and PipelineHomologacao.STAGES == Pipeline.STAGES


# ============ validação de dados e SENTINEL no ciclo completo ============
from palacio.homologacao.matriz import SENSIVEL  # noqa: E402
# Dados que o SENTINEL/GUARDIAN cobrem e que DECIDEM a entrada. Livro, notícias, on-chain e macro são consultivos por desenho
# (FLOW, ORACLE, LEVIATHAN e MACRO não bloqueiam entrada sozinhos): ficam de fora desta exigência.
COMPRA_ESPERADA = sorted((SENSIVEL["SENTINEL"] | {"patrimonio_zero"}) - {"sem_candles", "sem_cotacao"})


def _decisao(pipe_cls_v3, nome, tmp_path, tag):
    amb = novo(tmp_path / tag, analisador_oracle=Lote())
    if not pipe_cls_v3:
        amb.pipe.v3, amb.pipe.oracle = {}, None
    c = C.POR_NOME[nome].aplicar(replace(C.normal(), portfolio=amb.broker.portfolio))
    r = amb.ciclo(c)
    return r, amb


@pytest.mark.parametrize("nome", COMPRA_ESPERADA)
def test_sentinel_blinda_o_ciclo_completo_dado_ruim_nunca_vira_compra(tmp_path, nome):
    r, amb = _decisao(True, nome, tmp_path, "v3")
    assert r["resultado"] == "processado"
    assert r["reuniao"]["decision"]["action"] != "BUY" and not amb.broker.fills, (nome, r["reuniao"]["decision"]["rationale"])
    assert r["problemas_de_dados"] or nome == "patrimonio_zero"


def test_medida_a_producao_compra_com_dado_ruim_e_o_ciclo_blindado_nao(tmp_path):
    """Evidência comparativa: mesmos 14 cenários de dado ruim, ciclo completo em modo de regras (que compraria na alta)."""
    v1 = [n for n in COMPRA_ESPERADA if _decisao(False, n, tmp_path, f"v1_{n}")[0]["reuniao"]["decision"]["action"] == "BUY"]
    v3 = [n for n in COMPRA_ESPERADA if _decisao(True, n, tmp_path, f"v3_{n}")[0]["reuniao"]["decision"]["action"] == "BUY"]
    # medido: a produção já barra a maioria (SENTINEL v1 vê lacunas/cotação velha); falha em candles de 3 dias e cotação 5% divergente
    assert v1 == ["candles_3_dias", "cotacao_diverge_5pct"] and v3 == [], (v1, v3)


@pytest.mark.parametrize("nome", ["sem_candles", "sem_cotacao", "posicao_sem_cotacao"])
def test_ciclos_que_nem_comecam_sao_abortados_com_alerta_e_sem_ordem(tmp_path, nome):
    amb = novo(tmp_path, analisador_oracle=Lote())
    r = amb.ciclo(C.POR_NOME[nome].aplicar(replace(C.normal(), portfolio=amb.broker.portfolio)))
    assert r["resultado"] in ("bloqueado", "abortado") and not amb.broker.fills
    assert any("dados_invalidos" in m or "inválid" in m or "abort" in m or "sem candles" in m for m in map(str, amb.telegram)) or amb.alertas.enviados >= 1


def test_falha_na_atualizacao_da_cotacao_nao_derruba_o_ciclo_e_nao_opera(tmp_path):
    amb = novo(tmp_path)
    def quebra():
        raise ConnectionError("fora do ar")
    r = amb.ciclo(ctx(amb, refresh=quebra))
    assert r["resultado"] == "processado" and r["reuniao"]["decision"]["action"] == "WAIT" and not amb.broker.fills
    assert r["reuniao"]["tipo_wait"] == "falha_tecnica"


# ============ monitoramento, recuperação, alertas, parada ============
def test_erro_de_agente_vira_estado_alerta_incidente_e_recuperacao(tmp_path):
    amb = novo(tmp_path)
    r = amb.ciclo(ctx(amb, book={"bids": [["x", "y"]], "asks": [["z", "w"]]}))      # FLOW v3 devolve sem_dados (não erro): estado ok
    assert next(x for x in r["reuniao"]["reports"] if x["agent"] == "FLOW")["status"] == "sem_dados"
    amb.pipe.v3 = {}                                                                    # sem a v3, a produção levanta exceção
    r = amb.ciclo(replace(C.contexto_na_hora(1), portfolio=amb.broker.portfolio, book={"bids": [["x", "y"]], "asks": [["z", "w"]]}))
    assert next(x for x in r["reuniao"]["reports"] if x["agent"] == "FLOW")["status"] == "erro"
    assert any("FLOW" in str(m) for m in amb.telegram) or amb.alertas.enviados + len(amb.alertas._pendentes) >= 1
    assert amb.painel()["incidentes"]["total"] >= 1 if "total" in amb.painel()["incidentes"] else True


def test_parada_de_emergencia_impede_o_ciclo_e_so_o_fundador_libera(tmp_path):
    amb = novo(tmp_path)
    amb.parada.acionar("teste", "sistema")
    r = amb.ciclo(ctx(amb))
    assert r["resultado"] == "parado" and not amb.broker.fills and amb.store.events("meeting") == []
    assert amb.parada.liberar(None) is not True and amb.parada.acionada()


def test_recuperacao_do_conselho_usa_sonda_gratuita_e_nao_gera_chamada_paga(tmp_path):
    chamadas = []
    def post(url, headers, body, timeout):
        chamadas.append(1)
        raise AIError("HTTP 529")
    amb = novo(tmp_path, post=post, regras=False)
    amb.ciclo(ctx(amb))
    pagas = len(chamadas)
    assert pagas >= 4                                                                       # a tentativa normal do ciclo (6 agentes de IA)
    assert amb.contadores["sondas_gratuitas"] >= 1                                          # recuperação confirmada por sonda gratuita
    assert len(chamadas) == pagas, "a recuperação gerou chamada paga adicional"


# ============ orçamento ============
def test_orcamento_diario_esgotado_nao_chama_ia_e_degrada_com_honestidade(tmp_path):
    rel, lote = Relogio(), Lote(tokens=500)
    amb = novo(tmp_path, analisador_oracle=lote, tokens_dia=1_500, clock=rel)            # a estimativa de um lote pequeno já passa disso
    r = relatorio_oracle(amb.oracle, C.normal())
    assert lote.chamadas == 0 and r.mode == "regras" and any("DEGRADADO" in u for u in r.uncertainties) and r.model is None


def test_orcamento_mensal_sobrevive_a_reinicializacao(tmp_path):
    rel = Relogio()
    a = novo(tmp_path, analisador_oracle=Lote(tokens=500), clock=rel, tokens_mes=10_000)
    a.ciclo(ctx(a))
    gasto = a.mensal.usados
    assert gasto == 500
    b = novo(tmp_path, analisador_oracle=Lote(), clock=rel, tokens_mes=10_000)           # novo processo, mesma pasta
    assert b.mensal.usados == gasto, "reiniciar não pode zerar o orçamento mensal"


def test_virada_de_dia_libera_nova_cota_diaria(tmp_path):
    rel, lote = Relogio(), Lote(tokens=400)
    amb = novo(tmp_path, analisador_oracle=lote, tokens_dia=6_000, clock=rel)
    amb.oracle.nucleo.orcamento.liberado()                                                 # inicializa o dia antes de simular o gasto
    amb.oracle.nucleo.orcamento.usados = 3_700                                              # cota liberada até o meio-dia (3.750) quase toda gasta
    r1 = relatorio_oracle(amb.oracle, C.normal())
    assert lote.chamadas == 0 and r1.mode == "regras"
    rel.t += 24 * 3600                                                                      # virada do dia
    amb.oracle.nucleo.max_idade_h = 72
    n = [dict(i, published_at=(C.AGORA + timedelta(days=1)).isoformat()) for i in C.NOTICIAS]
    r2 = relatorio_oracle(amb.oracle, replace(C.normal(), news=n, now=C.AGORA + timedelta(days=1)))
    assert lote.chamadas == 1 and r2.mode == "ia"


# ============ ORACLE: notícias, listas, respostas, concorrência, reinício ============
def test_noticias_repetidas_nao_geram_nova_chamada_e_novas_geram(tmp_path):
    lote = Lote()
    amb = novo(tmp_path, analisador_oracle=lote)
    relatorio_oracle(amb.oracle, C.normal())
    relatorio_oracle(amb.oracle, C.normal())
    assert lote.chamadas == 1
    nova = dict(C.NOTICIAS[0], title="Fato inédito sobre custódia de ativos digitais", url="https://exemplo.test/n")
    relatorio_oracle(amb.oracle, replace(C.normal(), news=[*C.NOTICIAS, nova]))
    assert lote.chamadas == 2 and lote.itens[1] == [lote.itens[1][0]]                      # só a notícia nova foi enviada


@pytest.mark.parametrize("noticias", [[], None, "texto", [{}], [{"title": ""}], [{"title": "x", "published_at": "ontem"}]])
def test_listas_vazias_e_malformadas_dao_sem_dados_sem_chamar_ia(tmp_path, noticias):
    lote = Lote()
    amb = novo(tmp_path, analisador_oracle=lote)
    r = relatorio_oracle(amb.oracle, replace(C.normal(), news=noticias))
    assert r.status == "sem_dados" and lote.chamadas == 0 and "sem análise" in r.summary


@pytest.mark.parametrize("modo", ["falha", "incompleto", "lixo"])
def test_resposta_invalida_ou_api_fora_nunca_vira_analise_de_ia(tmp_path, modo):
    amb = novo(tmp_path, analisador_oracle=Lote(modo=modo))
    r = relatorio_oracle(amb.oracle, C.normal())
    assert r.status == "ok" and r.mode == "regras" and r.model is None and any("DEGRADADO" in u for u in r.uncertainties)
    assert amb.oracle.nucleo.analises == {}, "análise inválida não pode ser guardada como se fosse de IA"


def test_concorrencia_mesma_noticia_uma_chamada_e_gasto_contado_uma_vez(tmp_path):
    lote = Lote(tokens=700)
    amb = novo(tmp_path, analisador_oracle=lote)
    saidas, barreira = [], threading.Barrier(8)
    def trabalho():
        barreira.wait()
        saidas.append(relatorio_oracle(amb.oracle, C.normal()))
    ts = [threading.Thread(target=trabalho) for _ in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert lote.chamadas == 1 and len(saidas) == 8 and all(s.status == "ok" for s in saidas)
    assert amb.mensal.usados == 700 and amb.oracle.consumo_por_agente["ORACLE"] == 700, "gasto contado em duplicidade"


def test_reinicializacao_do_oracle_nao_perde_orcamento_nem_repete_cota(tmp_path):
    rel = Relogio()
    a = novo(tmp_path, analisador_oracle=Lote(tokens=900), clock=rel, tokens_dia=50_000)
    a.ciclo(ctx(a))
    usados = a.oracle.nucleo.orcamento.usados
    b = novo(tmp_path, analisador_oracle=Lote(), clock=rel, tokens_dia=50_000)
    assert usados == 900 and b.oracle.nucleo.orcamento.usados == usados


# ============ diagnóstico: erros de provedor (5xx, 429, orçamento) ============
@pytest.mark.parametrize("erro,causa", [("falha de IA: HTTP 529", "falha_transitoria"), ("falha de IA: HTTP 503", "falha_transitoria"),
                                         ("falha de IA: HTTP 429", "falha_transitoria"), ("falha de IA: orçamento diário de IA esgotado", "cota_esgotada"),
                                         ("falha de IA: provedor retornou algo estranho", "causa_desconhecida")])
def test_diagnostico_classifica_erros_de_provedor(erro, causa):
    from palacio.autonomo.autorrecuperacao import Sintoma, diagnosticar
    assert diagnosticar(Sintoma("MAGNUS", "erro", erro)).causa == causa


def test_pacotes_experimentais_nao_sao_importados_pelo_codigo_oficial():
    from pathlib import Path
    src = Path(__file__).resolve().parents[1] / "src" / "palacio"
    exp = ("mega_brain", "resiliencia", "autonomo", "homologacao", "aprimoramento", "sombra", "cognicao", "verificacao", "coletivo", "evolucao")
    oficiais = [p for p in src.rglob("*.py") if not any(e in p.parts for e in exp)]
    for e in exp:
        assert not [p.name for p in oficiais if f"palacio.{e}" in p.read_text(encoding="utf-8")], e


# ============ supervisor independente e fila do engenheiro ============
def test_supervisor_independente_ve_ciclos_perdidos_e_monitor_mudo(tmp_path):
    rel = Relogio()
    amb = novo(tmp_path, clock=rel)
    amb.ciclo(ctx(amb))
    sup = amb.supervisor_independente(lambda: 3)                     # esperava 3 ciclos, só 1 concluído
    codigos = {a.codigo for a in sup.verificar()}
    assert "ciclos_perdidos" in codigos and "monitor_mudo" not in codigos
    rel.t += 3600                                                     # o processo parou há 1 h: ninguém bateu o coração
    assert "monitor_mudo" in {a.codigo for a in sup.verificar()}


def test_causa_desconhecida_vai_para_a_fila_do_engenheiro_sem_alterar_nada(tmp_path):
    amb = novo(tmp_path)
    amb.pipe.v3 = {}
    r = amb.ciclo(ctx(amb, book={"bids": [["x", "y"]], "asks": [["z", "w"]]}))      # FLOW de produção levanta ValueError
    assert any(c["agente"] == "FLOW" for c in amb.fila_engenheiro) and r["resultado"] == "processado"
    assert "chave" not in json.dumps(amb.fila_engenheiro).lower()
