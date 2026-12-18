"""Fase 24-Q: EXECUTOR e a atualização de cotação (`refresh`) — defeito de produção: `ctx.refresh()` sem proteção derruba o ciclo.
Aqui, no pipeline experimental, TODA falha do refresh resulta em WAIT/falha_tecnica, sem ordem e sem exceção."""
import time
from dataclasses import replace

import pytest

from palacio.homologacao import cenarios as C
from palacio.homologacao.ambiente import Ambiente
from palacio.schemas import Quote
from decimal import Decimal as D


def _amb(tmp_path):
    amb = Ambiente(tmp_path / "a", clock=lambda: C.AGORA.timestamp())
    amb.pipe.refresh_timeout_s = 0.4
    return amb


def _rodar(amb, refresh):
    ctx = replace(C.normal(), portfolio=amb.broker.portfolio, refresh=refresh)
    return amb.ciclo(ctx)


def _ok(ctx_quote=None):
    q = ctx_quote or C.cotacao(round(C.normal().candles[-1].close, 2))
    return lambda: (q, C.AGORA)


def _levanta(exc):
    def f():
        raise exc
    return f


def _trava():
    time.sleep(5)
    return C.cotacao(100), C.AGORA


CASOS = {
    "excecao_de_rede": _levanta(ConnectionError("fora do ar")),
    "excecao_inesperada": _levanta(KeyError("x")),
    "base_exception": _levanta(SystemExit(1)),
    "demora_demais": _trava,
    "devolve_none": lambda: None,
    "devolve_tupla_curta": lambda: (C.cotacao(100),),
    "devolve_dict_vazio": lambda: ({}, C.AGORA),
    "cotacao_de_outro_ativo": lambda: (C.cotacao(100, simbolo="ETHUSDT"), C.AGORA),
    "horario_sem_fuso": lambda: (C.cotacao(100), C.AGORA.replace(tzinfo=None)),
    "horario_texto": lambda: (C.cotacao(100), "agora"),
}


@pytest.mark.parametrize("caso", sorted(CASOS))
def test_falha_do_refresh_nunca_derruba_o_ciclo_e_nunca_envia_ordem(tmp_path, caso):
    amb = _amb(tmp_path)
    r = _rodar(amb, CASOS[caso])
    assert r["resultado"] == "processado"
    d = r["reuniao"]["decision"]
    assert d["action"] == "WAIT" and not amb.broker.fills and r["reuniao"].get("fill") in (None, {})
    assert any(e.get("agent") == "EXECUTOR" for e in amb.store.events("agent_error"))      # a falha ficou registrada, não silenciosa


def test_refresh_saudavel_continua_executando_a_ordem(tmp_path):
    amb = _amb(tmp_path)
    r = _rodar(amb, _ok())
    assert r["reuniao"]["decision"]["action"] == "BUY" and amb.broker.fills


def test_producao_original_continua_derrubando_o_ciclo_caracterizacao(tmp_path):
    """Linha de base ANTES: a produção não protege o refresh (não foi alterada)."""
    from palacio.orchestrator.pipeline import Pipeline
    import inspect
    assert "try:" not in inspect.getsource(Pipeline.execute)
