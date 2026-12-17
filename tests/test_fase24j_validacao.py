"""Fase 24-J: validação operacional das duas arquiteturas (24 agentes corrigida e núcleo de 6 módulos).

Cenários pedidos: oportunidade legítima, mercado adverso, falha de conexão, reinício, dados atrasados, ordem
duplicada, API indisponível, divergência contábil e mecanismos de segurança.
"""
from datetime import timedelta
from decimal import Decimal as D

import pytest

from conftest import NOW, quote
from test_fase09 import DOWN, ENV, UP, answer, build, candles, ctx
from test_fase24j_correcoes import QUEDA_E_ALTA
from palacio.ai.providers import AIError
from palacio.nucleo import Nucleo
from palacio.orchestrator.analysts import Context
from palacio.simulation.broker import SimulatedBroker
from palacio.store import Store


def _nucleo(engine, store=None, parecer=None):
    store = store or Store()
    broker = SimulatedBroker(engine, D("10000"), store=store)
    return Nucleo(broker, store, parecer), broker, store


def _serie(sistema, broker, serie, desde=60):
    return [sistema.run(ctx(broker, serie[:t + 1])) for t in range(desde, len(serie))]


def _compras(reunioes):
    return [m for m in reunioes if m.get("fill") and m["fill"]["side"] == "BUY"]


# ---- oportunidade legítima ----
def test_oportunidade_legitima_entra_uma_vez_nas_duas_arquiteturas(engine):
    nucleo, bn, _ = _nucleo(engine)
    atual, ba, _ = build(engine, Store(), rules_fallback=True)
    rn, ra = _serie(nucleo, bn, QUEDA_E_ALTA), _serie(atual, ba, QUEDA_E_ALTA)
    assert len(_compras(rn)) == 1 and len(_compras(ra)) == 1
    assert [m["decision"]["action"] for m in rn] == [m["decision"]["action"] for m in ra]


# ---- mercado adverso ----
def test_mercado_em_queda_nao_compra(engine):
    nucleo, bn, _ = _nucleo(engine)
    atual, ba, _ = build(engine, Store(), rules_fallback=True)
    assert not _compras(_serie(nucleo, bn, DOWN)) and not _compras(_serie(atual, ba, DOWN))


# ---- falha de conexão / API indisponível ----
def test_ia_fora_do_ar_na_atual_vira_wait_tecnico_sem_ordem(engine):
    def cai(*a):
        raise AIError("falha de rede ou resposta inválida: URLError")
    atual, ba, _ = build(engine, Store(), cai, ENV)
    m = atual.run(ctx(ba, UP))
    assert m["decision"]["action"] == "WAIT" and m["tipo_wait"] == "falha_tecnica" and not m["fill"]


def test_ia_auxiliar_fora_do_ar_no_nucleo_nao_cria_nem_impede_a_regra(engine):
    def cai(_):
        raise TimeoutError("sem resposta")
    nucleo, bn, _ = _nucleo(engine, parecer=cai)
    m = nucleo.run(ctx(bn, UP))
    assert m["ia"]["chamada"] and "indisponível" in m["ia"]["nota"] and m["decision"]["action"] == "BUY"


def test_sem_chave_de_ia_a_atual_fica_em_wait_e_o_nucleo_segue_as_regras(engine):
    atual, ba, _ = build(engine, Store())                                  # sem chave: conselho desconectado
    assert atual.run(ctx(ba, UP))["tipo_wait"] == "falha_tecnica"
    nucleo, bn, _ = _nucleo(engine)
    assert nucleo.run(ctx(bn, UP))["decision"]["action"] == "BUY"


def test_dados_de_mercado_indisponiveis(engine):
    atual, ba, _ = build(engine, Store(), rules_fallback=True)
    vazio = Context(symbol="BTCUSDT", interval="1h", candles=[], quotes={}, source="teste", now=NOW,
                    portfolio=ba.portfolio, limits=ba._engine.limits)
    with pytest.raises(ValueError):
        atual.run(vazio)                                                   # o ciclo registra a falha e não opera
    nucleo, bn, _ = _nucleo(engine)
    curto = ctx(bn, UP[:20])                                               # histórico insuficiente
    m = nucleo.run(curto)
    assert m["decision"]["action"] == "WAIT" and not m["fill"]


# ---- reinício ----
def test_reinicio_nao_duplica_entrada_nem_reavalia(engine):
    store = Store()
    n1, b1, _ = _nucleo(engine, store)
    assert n1.run(ctx(b1, UP))["fill"]
    n2, b2, _ = _nucleo(engine, store)                                     # processo reiniciado, mesmo banco
    assert "BTCUSDT" in b2.portfolio.positions and b2.reconcile() is None
    m = n2.run(ctx(b2, UP))
    assert m["decision"]["action"] == "HOLD" and not m["fill"] and not m["oportunidade"]["nova"]


# ---- dados atrasados ----
@pytest.mark.parametrize("arquitetura", ["atual", "nucleo"])
def test_cotacao_atrasada_bloqueia_entrada(engine, arquitetura):
    if arquitetura == "atual":
        sistema, broker, _ = build(engine, Store(), rules_fallback=True)
    else:
        sistema, broker, _ = _nucleo(engine)
    velha = quote(str(round(UP[-1], 2)), at=NOW - timedelta(hours=2))
    c = Context(symbol="BTCUSDT", interval="1h", candles=candles(UP), quotes=velha, source="teste", now=NOW,
                portfolio=broker.portfolio, limits=broker._engine.limits)
    m = sistema.run(c)
    assert m["decision"]["action"] == "WAIT" and not m["fill"]


# ---- ordem duplicada ----
def test_mesma_decisao_executada_duas_vezes_e_recusada(engine):
    nucleo, bn, _ = _nucleo(engine)
    m = nucleo.run(ctx(bn, UP))
    from palacio.schemas import Decision
    d = Decision.model_validate(m["decision"])
    r, fill = bn.execute(d, quote(str(round(UP[-1], 2))), NOW)
    assert not fill and "ordem duplicada" in r.reasons


def test_nova_entrada_na_mesma_alta_depois_do_stop_e_recusada(engine):
    nucleo, bn, store = _nucleo(engine)
    assert nucleo.run(ctx(bn, UP))["fill"]
    preco = round(UP[-1], 2)
    saidas = bn.protect(quote(str(round(preco * 0.9, 2))), NOW)            # queda de 10%: stop-loss automático
    assert saidas and saidas[0][0] == "stop_loss" and "BTCUSDT" not in bn.portfolio.positions
    m = nucleo.run(ctx(bn, UP))                                            # a mesma alta continua favorável
    assert m["decision"]["action"] == "BUY" and not m["fill"] and "ordem duplicada" in m["risk_reasons"]


# ---- divergência contábil ----
def test_divergencia_contabil_para_o_nucleo_e_bloqueia_entradas(engine):
    nucleo, bn, store = _nucleo(engine)
    bn.portfolio.cash += D("500")                                          # caixa diferente do livro de execuções
    m = nucleo.run(ctx(bn, UP))
    assert m["reconciliacao"] and store.get("halt") and m["decision"]["action"] == "WAIT" and not m["fill"]
    assert any(e.get("origem") == "nucleo" for e in store.events("reconciliation_failed"))


def test_divergencia_contabil_na_atual_e_detectada_no_reinicio(engine):
    store = Store()
    atual, ba, _ = build(engine, store, rules_fallback=True)
    assert atual.run(ctx(ba, UP))["fill"]
    salvo = store.get("broker")
    salvo["portfolio"]["cash"] = str(D(salvo["portfolio"]["cash"]) + 500)
    store.put("broker", salvo)
    SimulatedBroker(engine, D("10000"), store=store)                       # reinício
    assert store.get("halt") is True


# ---- mecanismos de segurança ----
@pytest.mark.parametrize("arquitetura", ["atual", "nucleo"])
def test_parada_de_emergencia_impede_compra(engine, arquitetura):
    store = Store()
    store.put("halt", True)
    if arquitetura == "atual":
        sistema, broker, _ = build(engine, store, rules_fallback=True)
    else:
        sistema, broker, _ = _nucleo(engine, store)
    m = sistema.run(ctx(broker, UP))
    assert not m["fill"]


def test_ia_auxiliar_so_veta_nunca_cria_ordem(engine):
    nucleo, bn, _ = _nucleo(engine, parecer=lambda d: {"signal": "BUY", "summary": "compre"})
    assert not _compras(_serie(nucleo, bn, DOWN))                          # pedido de compra em queda: ignorado
    nucleo, bn, _ = _nucleo(engine, parecer=lambda d: {"signal": "WAIT", "summary": "notícia ruim"})
    m = nucleo.run(ctx(bn, UP))
    assert m["decision"]["action"] == "WAIT" and "vetou" in m["decision"]["rationale"]


def test_orcamento_de_ia_esgotado_nao_gera_ordem_na_atual(engine):
    store = Store()
    atual, ba, gw = build(engine, store, lambda *a: answer("BUY"), ENV)
    store.put("ai_config", {"budget": {"paid_calls_authorized": True, "daily_cost_usd": 0.0}})
    m = atual.run(ctx(ba, UP))
    assert not m["fill"] and m["decision"]["action"] == "WAIT"


def test_trilha_do_nucleo_fica_encadeada(engine):
    nucleo, bn, store = _nucleo(engine)
    _serie(nucleo, bn, QUEDA_E_ALTA)
    assert store.verify_audit() and len(store.events("reuniao_nucleo")) == len(QUEDA_E_ALTA) - 60
