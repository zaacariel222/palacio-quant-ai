"""Fase 23: IA do conselho só por oportunidade (uma consulta por nova alta do TREND sem posição)."""
from test_fase09 import DOWN, ENV, UP, answer, build, ctx
from palacio.store import Store


def _chamadas(engine, sinal, **kw):
    calls = []
    pipeline, broker, gateway = build(engine, Store(), lambda *a: calls.append(1) or answer(sinal), ENV, **kw)
    return pipeline, broker, calls


def test_tendencia_de_baixa_sem_posicao_nao_paga_ia(engine):
    pipeline, broker, calls = _chamadas(engine, "BUY", por_evento=True, ia_so_oportunidade=True)
    m = pipeline.run(ctx(broker, DOWN))                     # DOWN tem evento (nova mínima), mas TREND não é alta
    assert m["evento"] and not calls
    assert m["decision"]["action"] == "WAIT" and m["tipo_wait"] == "sem_evento"


def test_uma_consulta_por_nova_alta(engine):
    pipeline, broker, calls = _chamadas(engine, "WAIT", por_evento=True, ia_so_oportunidade=True)
    pipeline.run(ctx(broker, UP))
    primeira = len(calls)
    assert primeira > 0                                      # nova alta do TREND: o conselho é consultado
    m = pipeline.run(ctx(broker, UP))                        # mesma alta, conselho já disse WAIT: não paga de novo
    assert len(calls) == primeira and m["decision"]["action"] == "WAIT"
    pipeline.run(ctx(broker, DOWN))
    pipeline.run(ctx(broker, UP))                            # nova alta depois de sair dela: consulta outra vez
    assert len(calls) > primeira


def test_com_posicao_aberta_continua_por_evento_e_compra_segue_as_travas(engine):
    pipeline, broker, calls = _chamadas(engine, "BUY", por_evento=True, ia_so_oportunidade=True)
    m = pipeline.run(ctx(broker, UP))
    assert m["decision"]["action"] == "BUY"                  # a entrada continua possível e passa pelas travas
    n = len(calls)
    pipeline.run(ctx(broker, UP))                            # com posição e evento: conselho consultado (como antes)
    assert len(calls) > n


def test_desligado_mantem_o_comportamento_anterior(engine):
    pipeline, broker, calls = _chamadas(engine, "WAIT", por_evento=True)
    pipeline.run(ctx(broker, UP))
    n = len(calls)
    pipeline.run(ctx(broker, UP))
    assert len(calls) == 2 * n                               # sem a Fase 23, toda hora com evento paga
