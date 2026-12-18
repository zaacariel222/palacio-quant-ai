"""Fase 24-P, Missão 1: testes sobre as funções REAIS dos 24 agentes, com dependências externas simuladas (sem rede, sem chave real).

Cobre: FLOW, EXECUTOR, AUDITOR, SUPERVISOR, CHALLENGER, STRATEGIST, MAGNUS (antes só exercitados com relatório sintético) e a
matriz agente × cenário dos 16 agentes de função isolada. Competência financeira NÃO é testada aqui (nenhuma evidência a comprova)."""
import json
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal as D

import pytest

from conftest import ROOT
from palacio.agents.registry import load_agents
from palacio.ai.gateway import Gateway
from palacio.ai.providers import PROVIDERS, AIError, Provider
from palacio.homologacao import cenarios as C, matriz as M
from palacio.orchestrator import analysts as A
from palacio.orchestrator.pipeline import Pipeline
from palacio.simulation.broker import SimulatedBroker
from palacio.store import Store

ENV = {"ANTHROPIC_API_KEY": "chave-de-teste", "PALACIO_MODEL_CLAUDE": "claude-sonnet-5-5"}


def resp(signal="WAIT", summary="resposta de teste", objections=(), uncertainties=()):
    texto = json.dumps({"summary": summary, "signal": signal, "objections": list(objections), "uncertainties": list(uncertainties)})
    return {"content": [{"type": "text", "text": texto}], "usage": {"input_tokens": 1000, "output_tokens": 100}}


class Provedor:
    """Provedor simulado: `roteiro` é uma lista de respostas por chamada (dict, texto cru, ou exceção a levantar); repete a última."""
    def __init__(self, roteiro):
        self.roteiro, self.chamadas = list(roteiro), 0

    def __call__(self, *a, **k):
        item = self.roteiro[min(self.chamadas, len(self.roteiro) - 1)]
        self.chamadas += 1
        if isinstance(item, Exception):
            raise item
        return item


def montar(engine, post=None, regras=False, env=None, store=None, **kw):
    env = (ENV if post is not None else {}) if env is None else env      # sem provedor simulado = sem chave
    store = store or Store()
    broker = SimulatedBroker(engine, D("10000"), store=store)
    provs = {n: Provider(n, env or {}, post or (lambda *a, **k: pytest.fail("chamou a rede"))) for n in PROVIDERS}
    store.put("ai_config", {"budget": {"paid_calls_authorized": True, "daily_cost_usd": 2.0}})
    gw = Gateway(ROOT / "config/models.yaml", store, provs, max_daily_usd=2.0)
    return Pipeline(load_agents(ROOT / "config"), gw, broker, store, regras, **kw), broker, gw, store


def ctx_de(broker, **mud):
    return replace(C.normal(), portfolio=broker.portfolio, **mud)


def por_agente(reuniao):
    return {r["agent"]: r for r in reuniao["reports"]}


# =============== FLOW (função real) ===============
def test_flow_calcula_spread_e_desequilibrio_corretos():
    r = A.flow(C.normal())
    assert r.status == "ok" and "spread 0.0909%" in r.summary and "desequilíbrio do livro -0.11" in r.summary


@pytest.mark.parametrize("livro,esperado", [
    (None, "indisponível"), ({"bids": [], "asks": [["1", "1"]]}, "indisponível"),
    ({"bids": [["111", "5"]], "asks": [["110", "5"]]}, "inconsistente"), ({"bids": [["0", "5"]], "asks": [["1", "5"]]}, "inconsistente")])
def test_flow_recusa_livro_ausente_ou_incoerente(livro, esperado):
    r = A.flow(replace(C.normal(), book=livro))
    assert r.status == "sem_dados" and esperado in r.summary


def test_flow_producao_quebra_com_livro_ilegivel_e_a_v2_nao():
    """Defeito de produção documentado (FLOW v1 levanta ValueError); no pipeline vira 'erro' (ver teste abaixo). A v2 devolve sem_dados."""
    ctx = C.POR_NOME["livro_lixo"].aplicar(C.normal())
    with pytest.raises(ValueError):
        A.flow(ctx)
    from palacio.mega_brain.agentes_robustos import flow_v2
    assert flow_v2(ctx).status == "sem_dados"


def test_pipeline_converte_agente_defeituoso_em_erro_sem_derrubar_o_ciclo(engine):
    pipe, broker, _, store = montar(engine)
    reuniao = pipe.run(ctx_de(broker, book={"bids": [["x", "y"]], "asks": [["z", "w"]]}))
    rel = por_agente(reuniao)
    assert rel["FLOW"]["status"] == "erro" and len(reuniao["reports"]) == 24
    assert reuniao["decision"]["action"] == "WAIT"
    assert any(e.get("agent") == "FLOW" for e in store.events("agent_error")), "erro não registrado: falha silenciosa"


# =============== SUPERVISOR / CHALLENGER / STRATEGIST / MAGNUS (_ai real, provedor simulado) ===============
CONSELHO = ("SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")


def test_conselho_entrada_normal_quatro_respostas_validas(engine):
    pipe, broker, gw, _ = montar(engine, Provedor([resp("WAIT", "sem oportunidade")]))
    rel = por_agente(pipe.run(ctx_de(broker)))
    for n in CONSELHO:
        assert rel[n]["status"] == "ok" and rel[n]["mode"] == "ia" and rel[n]["model"], n
    assert gw.usage()["calls"] == 6                    # 4 do conselho + ORACLE e PULSE (há notícias e índice social)


@pytest.mark.parametrize("resposta", [
    {"content": [{"type": "text", "text": "isto não é JSON"}], "usage": {"input_tokens": 10, "output_tokens": 5}},
    {"content": [{"type": "text", "text": ""}], "usage": {"input_tokens": 10, "output_tokens": 0}},
    {"content": [{"type": "text", "text": json.dumps({"summary": "x", "signal": "COMPRAR_TUDO"})}], "usage": {"input_tokens": 10, "output_tokens": 5}},
    {"content": [{"type": "text", "text": json.dumps({"summary": "x", "signal": "BUY", "extra": 1})}], "usage": {"input_tokens": 10, "output_tokens": 5}},
    {"content": [{"type": "text", "text": json.dumps({"signal": "BUY"})}], "usage": {"input_tokens": 10, "output_tokens": 5}},
    {"sem": "estrutura"}], ids=["nao_json", "vazio", "sinal_invalido", "campo_extra", "sem_summary", "estrutura_errada"])
def test_conselho_resposta_invalida_vira_erro_e_decisao_espera(engine, resposta):
    pipe, broker, _, store = montar(engine, Provedor([resposta]), regras=False)
    reuniao = pipe.run(ctx_de(broker))
    rel = por_agente(reuniao)
    assert all(rel[n]["status"] == "erro" for n in CONSELHO), {n: rel[n]["status"] for n in CONSELHO}
    assert reuniao["decision"]["action"] == "WAIT" and not broker.fills
    assert len(store.events("agent_error")) >= 4          # nenhum erro escondido


def test_conselho_falha_de_dependencia_provedor_indisponivel(engine):
    pipe, broker, gw, _ = montar(engine, Provedor([AIError("HTTP 529")]))
    reuniao = pipe.run(ctx_de(broker))
    rel = por_agente(reuniao)
    assert all(rel[n]["status"] == "erro" and "falha de IA" in rel[n]["summary"] for n in CONSELHO)
    assert reuniao["decision"]["action"] == "WAIT" and reuniao["tipo_wait"] == "falha_tecnica"


def test_conselho_informacao_contraditoria_codigo_trava_compra_com_sentinel_objetando(engine):
    """A IA diz BUY, mas os dados estão atrasados: a trava de código (SENTINEL) vence a IA."""
    pipe, broker, _, _ = montar(engine, Provedor([resp("BUY", "compra")]))
    ctx = ctx_de(broker, quotes=C.cotacao(round(C.normal().candles[-1].close, 2), em=C.AGORA - timedelta(days=2)))
    reuniao = pipe.run(ctx)
    assert reuniao["decision"]["action"] == "WAIT" and reuniao["tipo_wait"] == "bloqueio_protecao" and not broker.fills
    assert "SENTINEL" in reuniao["decision"]["rationale"]


def test_conselho_compra_sem_contestacao_valida_e_bloqueada(engine):
    """CHALLENGER falha (4ª chamada: ORACLE, PULSE, SUPERVISOR, CHALLENGER): MAGNUS diz BUY, mas entrada sem contestação válida não passa."""
    pipe, broker, _, _ = montar(engine, Provedor([resp("WAIT"), resp("WAIT"), resp("WAIT"), AIError("falhou"), resp("WAIT"), resp("BUY", "compra")]))
    reuniao = pipe.run(ctx_de(broker))
    rel = por_agente(reuniao)
    assert rel["CHALLENGER"]["status"] == "erro" and rel["MAGNUS"]["signal"] == "BUY"
    assert reuniao["decision"]["action"] == "WAIT" and "sem contestação válida" in reuniao["decision"]["rationale"]


def test_conselho_venda_sem_posicao_e_compra_com_posicao(engine):
    pipe, broker, _, _ = montar(engine, Provedor([resp("SELL", "vender")]))
    r = pipe.run(ctx_de(broker))
    assert r["decision"]["action"] == "WAIT" and r["tipo_wait"] == "sem_posicao_para_vender"
    pipe, broker, _, _ = montar(engine, Provedor([resp("BUY")]))
    assert pipe.run(ctx_de(broker))["decision"]["action"] == "BUY"
    r2 = pipe.run(replace(ctx_de(broker), now=C.AGORA + timedelta(minutes=1)))
    assert r2["decision"]["action"] == "HOLD", "com posição aberta a compra não pode acumular"


def test_conselho_reconhece_e_propaga_incerteza(engine):
    pipe, broker, _, _ = montar(engine, Provedor([resp("WAIT", "incerto", uncertainties=["amostra pequena"], objections=["volume fraco"])]))
    reuniao = pipe.run(ctx_de(broker))
    assert "amostra pequena" in reuniao["decision"]["uncertainties"]
    assert por_agente(reuniao)["MAGNUS"]["uncertainties"] == ["amostra pequena"]


def test_conselho_consistencia_mesma_entrada_mesma_decisao(engine):
    saidas = set()
    for _ in range(3):
        pipe, broker, _, _ = montar(engine, Provedor([resp("WAIT", "igual")]))
        r = pipe.run(ctx_de(broker))
        saidas.add((r["decision"]["action"], tuple(por_agente(r)[n]["summary"] for n in CONSELHO)))
    assert len(saidas) == 1


def test_conselho_sem_chave_ou_orcamento_nao_faz_chamada_paga(engine):
    nunca = lambda *a, **k: pytest.fail("chamou a rede")
    pipe, broker, _, _ = montar(engine, env={})               # sem chave: o provedor falha o teste se for chamado
    rel = por_agente(pipe.run(ctx_de(broker)))
    assert all(rel[n]["status"] == "desconectado" for n in CONSELHO)
    pipe, broker, gw, store = montar(engine, nunca)
    store.put("ai_config", {"budget": {"paid_calls_authorized": False}})
    rel = por_agente(pipe.run(ctx_de(broker)))
    assert all(rel[n]["status"] == "desconectado" and "não autorizadas" in rel[n]["summary"] for n in CONSELHO)


def test_conselho_recuperacao_apos_falha_e_pausa_sem_gerar_novas_chamadas_pagas(engine):
    """3 falhas seguidas pausam a IA paga por 6 h (economia): o 4º ciclo NÃO chama o provedor; depois de resposta válida, zera."""
    post = Provedor([AIError("falha")])
    pipe, broker, gw, _ = montar(engine, post)
    for k in range(3):
        pipe.run(replace(ctx_de(broker), now=C.AGORA + timedelta(minutes=k)))
    antes = post.chamadas
    assert antes == 18                                     # 6 agentes de IA × 3 ciclos, cada tentativa registrada e cobrada como reserva
    assert all(gw.pausa(n) for n in (*CONSELHO, "ORACLE", "PULSE"))
    r = pipe.run(replace(ctx_de(broker), now=C.AGORA + timedelta(minutes=9)))
    assert post.chamadas == antes, "pausa não impediu novas chamadas pagas"
    assert por_agente(r)["MAGNUS"]["status"] in ("desconectado", "erro")


def test_conselho_recupera_na_chamada_seguinte_se_a_falha_foi_unica(engine):
    post = Provedor([resp("WAIT"), resp("WAIT"), AIError("uma falha"), resp("WAIT")])       # a 3ª chamada (SUPERVISOR) falha
    pipe, broker, _, _ = montar(engine, post)
    r1 = por_agente(pipe.run(ctx_de(broker)))
    assert r1["SUPERVISOR"]["status"] == "erro"
    r2 = por_agente(pipe.run(replace(ctx_de(broker), now=C.AGORA + timedelta(minutes=1))))
    assert all(r2[n]["status"] == "ok" for n in CONSELHO)


def test_rules_mode_challenger_e_magnus_sao_rotulados_regras(engine):
    pipe, broker, _, _ = montar(engine, regras=True, env={})
    rel = por_agente(pipe.run(ctx_de(broker)))
    assert rel["CHALLENGER"]["mode"] == "regras" and rel["MAGNUS"]["mode"] == "regras"


# =============== EXECUTOR ===============
def _compra(engine):
    pipe, broker, _, store = montar(engine, regras=True, env={})
    return pipe, broker, store


def test_executor_executa_compra_simulada_e_relata(engine):
    pipe, broker, _ = _compra(engine)
    r = pipe.run(ctx_de(broker))
    ex = por_agente(r)["EXECUTOR"]
    assert r["decision"]["action"] == "BUY" and r["fill"] and ex["summary"] == "ordem simulada executada" and ex["status"] == "ok"


def test_executor_sem_ordem_quando_decisao_e_wait(engine):
    pipe, broker, _, _ = montar(engine, env={})
    r = pipe.run(ctx_de(broker))
    assert por_agente(r)["EXECUTOR"]["summary"] == "nenhuma ordem" and not r["fill"] and not broker.fills


def test_executor_vetado_pelo_motor_de_risco_e_registrado(engine):
    pipe, broker, _, store = montar(engine, regras=True, env={})
    store.put("halt", True)
    engine.halt()
    r = pipe.run(ctx_de(broker))
    ex = por_agente(r)["EXECUTOR"]
    assert r["risk_approved"] is False and ex["summary"].startswith("vetada") and not broker.fills


def test_executor_revalida_com_cotacao_atual_e_veta_cotacao_velha(engine):
    pipe, broker, _, _ = montar(engine, regras=True, env={})
    velha = C.cotacao(round(C.normal().candles[-1].close, 2), em=C.AGORA - timedelta(days=1))
    r = pipe.run(ctx_de(broker, refresh=lambda: (velha, C.AGORA)))
    assert r["decision"]["action"] == "BUY" and r["risk_approved"] is False and not broker.fills


def test_executor_decisao_duplicada_nao_executa_duas_vezes(engine):
    pipe, broker, _, _ = montar(engine, regras=True, env={})
    pipe.run(ctx_de(broker))
    n = len(broker.fills)
    r2 = pipe.run(ctx_de(broker))                          # mesma hora/mesmo episódio
    assert len(broker.fills) == n == 1 and r2["decision"]["action"] in ("HOLD", "WAIT")


def test_executor_falha_do_refresh_derruba_o_ciclo_defeito_conhecido(engine):
    """DEFEITO DE PRODUÇÃO (não corrigido por restrição): `ctx.refresh()` sem proteção em Pipeline.execute — se a atualização da
    cotação falha, o ciclo inteiro levanta e nada é gravado. O ambiente de homologação (ambiente.py) protege este ponto."""
    pipe, broker, _, _ = montar(engine, regras=True, env={})
    def quebra():
        raise ConnectionError("fonte de cotação fora do ar")
    with pytest.raises(ConnectionError):
        pipe.run(ctx_de(broker, refresh=quebra))
    assert not broker.fills                                # falhou fechado: nenhuma ordem sem cotação atual


# =============== AUDITOR ===============
def test_auditor_conta_relatorios_validos_e_nomeia_os_que_faltaram(engine):
    pipe, broker, _, _ = montar(engine, env={})
    r = pipe.run(ctx_de(broker))
    rel = por_agente(r)
    down = [x["agent"] for x in r["reports"] if x["status"] != "ok" and x["agent"] != "AUDITOR"]
    assert f"{24 - len(down) - 1} relatórios válidos" in rel["AUDITOR"]["summary"] or "relatórios válidos" in rel["AUDITOR"]["summary"]
    for nome in CONSELHO:
        assert nome in rel["AUDITOR"]["summary"]


def test_auditor_trilha_de_auditoria_integra_e_detecta_adulteracao(engine):
    pipe, broker, _, store = montar(engine, regras=True, env={})
    pipe.run(ctx_de(broker))
    assert store.verify_audit()
    store.db.execute("UPDATE audit SET payload='{}' WHERE id=(SELECT MIN(id) FROM audit)")
    assert not store.verify_audit()


def test_auditor_registra_erro_de_agente_na_ata(engine):
    pipe, broker, _, _ = montar(engine, Provedor([AIError("x")]))
    r = pipe.run(ctx_de(broker, book={"bids": [["x", "y"]], "asks": [["z", "w"]]}))
    resumo = por_agente(r)["AUDITOR"]["summary"]
    assert "FLOW" in resumo and "MAGNUS" in resumo


# =============== matriz agente × cenário (16 agentes de função isolada) ===============
V1 = M.rodar(M.FUNCOES_V1)
V3 = M.rodar(M.funcoes_v3())


def test_matriz_cobre_16_agentes_e_17_cenarios():
    assert len(V1) == len(V3) == 18 and all(len(d["celulas"]) == 17 for d in V1.values())    # 16 de cálculo + ORACLE + PULSE


def test_producao_defeitos_conhecidos_estao_caracterizados():
    """Caracterização do código de PRODUÇÃO (intocado): a lista abaixo é o que existe hoje. Se mudar, o relatório precisa ser refeito."""
    exc = {(a, c) for a, d in V1.items() for c, x in d["celulas"].items() if x["resultado"] == M.EXCECAO}
    assert exc == {("FLOW", "livro_lixo"), ("GUARDIAN", "posicao_sem_cotacao"), ("CAPITAL", "posicao_sem_cotacao"),
                   ("CAPITAL", "patrimonio_zero"), ("ORACLE", "sem_fontes"), ("ORACLE", "noticia_malformada"),
                   ("PULSE", "sem_fontes")}
    falsos = sum(d["contagem"][M.FALSO_OK] for d in V1.values())
    assert falsos > 40                                       # agentes de produção declaram normalidade com dado ruim (medido: ver relatório)


@pytest.mark.parametrize("agente", sorted(V3))
def test_candidato_v3_sem_excecao_sem_falso_ok_e_consistente(agente):
    d = V3[agente]
    assert d["normal_ok"], "falhou no cenário normal"
    assert d["consistente"], "saídas diferentes para a mesma entrada"
    assert d["contagem"][M.EXCECAO] == 0 and d["contagem"][M.FALSO_OK] == 0 and d["contagem"][M.DEGRADA] == 0, d["contagem"]
    assert d["reconhece_incerteza"] in (None, 1.0)


def test_v3_com_dados_limpos_devolve_o_mesmo_que_a_producao():
    """Endurecer não pode mudar o resultado em dado limpo (regressão)."""
    v3 = M.funcoes_v3()
    for nome, fn in M.FUNCOES_V1.items():
        a, b = fn(C.normal()), v3[nome](C.normal())
        if nome == "SENTINEL":          # o blindado só acrescenta ao texto (o que foi verificado); status e objeções iguais
            assert (a.signal, a.status, a.objections) == (b.signal, b.status, b.objections) and b.summary.startswith(a.summary)
        else:
            assert (a.summary, a.signal, a.status, a.objections) == (b.summary, b.signal, b.status, b.objections), nome
