"""Fase 24-J: correções operacionais (portão, PULSE/regras, reinício, custos, texto corrompido, cache, duplicidade)."""
import json
from datetime import timedelta
from decimal import Decimal as D

from test_fase09 import ENV, UP, DOWN, answer, build, ctx
from conftest import NOW
from palacio import custos
from palacio.ai.gateway import reparar_texto
from palacio.orchestrator.pipeline import bloqueantes, condicoes_favoraveis, inicio_da_alta
from palacio.schemas import Action, AgentReport, Decision
from palacio.store import Store

# Queda longa e depois alta: o TREND vira BUY ainda abaixo da média de 100 (objeção calculada) e, horas depois,
# o preço passa da média de 100 (todas as condições favoráveis) dentro da MESMA alta.
QUEDA_E_ALTA = [130 - 0.3 * i for i in range(110)] + [97.3 + 0.35 * k for k in range(1, 61)]


def _conselho_chamado(m) -> bool:
    return {r["agent"]: r["status"] for r in m["reports"]}["MAGNUS"] != "sem_evento"


def _percorrer(pipeline, broker, serie, desde=60):
    return [(t, pipeline.run(ctx(broker, serie[:t + 1]))) for t in range(desde, len(serie))]


def test_portao_avalia_quando_as_condicoes_ficam_favoraveis_na_mesma_alta(engine):
    pipeline, broker, _ = build(engine, Store(), lambda *a: answer("WAIT"), ENV, por_evento=True, ia_so_oportunidade=True)
    reunioes = _percorrer(pipeline, broker, QUEDA_E_ALTA)
    buy = [t for t, m in reunioes if next(r for r in m["reports"] if r["agent"] == "TREND")["signal"] == "BUY"]
    chamadas = [t for t, m in reunioes if _conselho_chamado(m)]
    favoravel = [t for t, m in reunioes if condicoes_favoraveis([AgentReport(**r) for r in m["reports"][:16]])]
    assert buy and favoravel and favoravel[0] > buy[0]          # a alta começou com objeção; resolveu depois
    assert chamadas == [buy[0], favoravel[0]]                    # antes da 24-J: só buy[0]


def test_reinicio_nao_cria_oportunidade_nova(engine):
    store = Store()
    calls = []
    post = lambda *a: calls.append(1) or answer("WAIT")
    p1, broker, _ = build(engine, store, post, ENV, por_evento=True, ia_so_oportunidade=True)
    assert _conselho_chamado(p1.run(ctx(broker, UP)))
    n = len(calls)
    p2, broker2, _ = build(engine, store, post, ENV, por_evento=True, ia_so_oportunidade=True)   # worker reiniciado
    m = p2.run(ctx(broker2, UP))
    assert not _conselho_chamado(m) and len(calls) == n and m["tipo_wait"] == "sem_evento"


def test_primeira_execucao_sem_registro_reconstroi_o_inicio_da_alta():
    from test_fase09 import candles
    assert inicio_da_alta(candles(UP)) <= candles(UP)[40].open_time
    assert inicio_da_alta(candles(DOWN)) == candles(DOWN)[-1].open_time


def test_uma_alta_gera_no_maximo_uma_entrada(engine):
    sinal = ["BUY"]
    pipeline, broker, _ = build(engine, Store(), lambda *a: answer(sinal[0]), ENV)
    m = pipeline.run(ctx(broker, UP))
    assert m["decision"]["action"] == "BUY" and m["fill"]
    sinal[0] = "CLOSE"
    m = pipeline.run(ctx(broker, UP))
    assert m["decision"]["action"] == "CLOSE" and m["fill"] and "BTCUSDT" not in broker.portfolio.positions
    sinal[0] = "BUY"
    m = pipeline.run(ctx(broker, UP))                                             # mesma alta, MAGNUS pede BUY de novo
    assert m["decision"]["action"] == "BUY" and not m["fill"] and "ordem duplicada" in m["risk_reasons"]
    assert m["decision"]["dedupe_key"].startswith("BTCUSDT:1h:entrada:")


def test_regras_nao_travam_por_objecao_consultiva():
    def rep(agent, mode, objs=(), signal=Action.WAIT):
        return AgentReport(agent=agent, summary="x", mode=mode, objections=objs, signal=signal, created_at=NOW)
    reports = [rep("TREND", "calculo", signal=Action.BUY), rep("SENTINEL", "calculo"),
               rep("PULSE", "ia", ("medo extremo",)), rep("ORACLE", "ia", ("notícia negativa",))]
    assert bloqueantes(reports) == () and condicoes_favoraveis(reports)
    reports.append(rep("VOLUME", "calculo", ("volume abaixo da média",)))
    assert bloqueantes(reports) == ("volume abaixo da média",) and not condicoes_favoraveis(reports)


def test_challenger_por_regras_registra_consultivas_sem_bloquear(engine):
    pipeline, broker, _ = build(engine, Store(), rules_fallback=True)
    ctx_ = ctx(broker, UP)
    ctx_ = ctx_.model_copy(update={"social": [{"indicator": "Fear & Greed", "value": 7, "classification": "Extreme Fear",
                                                "source": "teste"}]}) if hasattr(ctx_, "model_copy") else ctx_
    m = pipeline.run(ctx_)
    ch = next(r for r in m["reports"] if r["agent"] == "CHALLENGER")
    assert ch["mode"] == "regras" and "bloqueante" in ch["summary"]
    assert m["decision"]["action"] == "BUY"


def test_texto_corrompido_e_reparado():
    assert reparar_texto("frĂĄgil") == ("frágil", False)
    assert reparar_texto("posiÃ§Ã£o") == ("posição", False)
    assert reparar_texto("texto normal, já correto") == ("texto normal, já correto", False)


def test_resposta_corrompida_da_ia_chega_reparada_na_ata(engine):
    corrompida = {"content": [{"type": "text", "text": json.dumps(
        {"summary": "cenário frĂĄgil", "signal": "WAIT", "objections": ["tendĂŞncia fraca"]})}],
        "usage": {"input_tokens": 10, "output_tokens": 10}}
    pipeline, broker, _ = build(engine, Store(), lambda *a: corrompida, ENV)
    m = pipeline.run(ctx(broker, UP))
    magnus = next(r for r in m["reports"] if r["agent"] == "MAGNUS")
    assert magnus["summary"] == "cenário frágil" and "tendência fraca" in magnus["objections"]


def test_resposta_reaproveitada_e_identificada(engine):
    calls = []
    pipeline, broker, gateway = build(engine, Store(), lambda *a: calls.append(1) or answer("WAIT"), ENV)
    a = gateway.ask("PULSE", "sistema", {"items": [1, 2]})
    b = gateway.ask("PULSE", "sistema", {"items": [1, 2]})
    assert len(calls) == 1 and not a._reaproveitada and b._reaproveitada and b._model.endswith("(cache)")


def test_custos_tem_uma_fonte_unica(engine):
    from palacio.backtest.engine import Costs
    from palacio.exchange import contas_testnet
    from palacio.orchestrator import dossie
    from palacio import prospectivo
    from palacio.simulation.broker import SimulatedBroker
    b = SimulatedBroker(engine, D("1000"))
    assert b._fee == custos.TAXA_PCT / 100 and b._slippage == custos.DERRAPAGEM_PCT / 100
    assert Costs().fee_pct == 0.1 and Costs().slippage_pct == 0.05
    assert dossie.TAXA + dossie.DERRAPAGEM == D("0.0015") and prospectivo.CUSTO_LADO == 0.0015
    assert contas_testnet.TAXA_PCT == D("0.15")                 # projeção do risco agora inclui o deslizamento
