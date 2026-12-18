"""24-S Missão 3: regressão da checagem de grade temporal (fraqueza real achada pela validação: candles desalinhados de 30 min passavam em v1/v3/v4)
e das lacunas, dados atrasados e inconsistências temporais no detector v4."""
from dataclasses import replace

import pytest
from datetime import timedelta

from palacio.aprimoramento import agentes_q as Q
from palacio.data.binance import Candle
from palacio.homologacao.cenarios import normal

H = 3_600_000


def _mexer(v, fn):
    return [fn(i, c) for i, c in enumerate(v)]


def _desloca(v, ms, a=-60):
    return [Candle(open_time=c.open_time + (ms if i >= len(v) + a else 0), open=c.open, high=c.high, low=c.low, close=c.close, volume=c.volume) for i, c in enumerate(v)]


def test_serie_alinhada_nao_gera_alerta_de_grade():
    assert not any("grade" in p for p in Q.validar_candles_q(normal()))


def test_candles_desalinhados_30min_sao_recusados_e_segundos_tambem():
    v = list(normal().candles)
    assert any("fora da grade" in p for p in Q.validar_candles_q(replace(normal(), candles=_desloca(v, 30 * 60_000))))
    seg = [Candle(open_time=c.open_time // 1000, open=c.open, high=c.high, low=c.low, close=c.close, volume=c.volume) for c in v]
    assert Q.validar_candles_q(replace(normal(), candles=seg))                       # unidade errada: algum alarme (grade e/ou futuro/regressão)


def test_lacuna_real_e_detectada():
    v = list(normal().candles)
    sem = v[:-30] + v[-27:]                                                          # remove 3 candles: lacuna real de 3 h
    assert any("lacuna" in p.lower() or "intervalo" in p.lower() or "buraco" in p.lower() for p in Q.validar_candles_q(replace(normal(), candles=sem)))


def test_candle_repetido_ou_voltando_no_tempo_e_detectado():
    v = list(normal().candles)
    assert Q.validar_candles_q(replace(normal(), candles=v + [v[-1]]))
    assert Q.validar_candles_q(replace(normal(), candles=v[:-5] + v[-8:-5] + v[-5:]))


@pytest.mark.parametrize("h", [3, 6, 24])
def test_dado_atrasado_acima_do_limite_e_barrado_e_1h_nao(h):
    ctx = normal()
    # o atraso é modelado empurrando o relógio do contexto para frente em relação ao último candle
    novo = replace(ctx, now=ctx.now + timedelta(hours=h))
    assert Q.validar_candles_q(novo), f"atraso de {h} h deveria ser recusado"
    assert not Q.validar_candles_q(replace(ctx, now=ctx.now + timedelta(minutes=30)))
