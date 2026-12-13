"""Componentes portados da implementação do Muse e correções da auditoria."""
import json
from datetime import timedelta
from decimal import Decimal as D

import pytest

from conftest import NOW, order, quote
from palacio.data.binance import Candle
from palacio.orchestrator.analysts import flow, neural
from palacio.quant.indicators import (adx, bollinger, fibonacci, macd, obv, rsi, volume_profile,
                                      vwap)
from palacio.quant.monte_carlo import market_scenarios
from palacio.quant.neural import logistic_baseline
from test_pipeline import answer, build, by_agent, context, ENV


def wave(n):
    return [100 + (i % 13) - (i % 7) * 0.5 + i * 0.01 for i in range(n)]


def test_indicators_on_known_values():
    up = [float(i) for i in range(1, 61)]
    assert rsi(up) == 100                      # o original devolvia NaN
    assert macd(up)["macd"] == pytest.approx(7.0) and macd(up)["histogram"] == pytest.approx(0)
    assert macd(up[:10]) is None
    assert bollinger([5.0] * 20) == {"lower": 5.0, "middle": 5.0, "upper": 5.0}
    assert obv([1, 2, 1, 1], [9, 4, 3, 2]) == 1
    assert vwap([2, 4], [2, 4], [2, 4], [1, 3], period=2) == 3.5
    assert adx([h + 1 for h in up], [h - 1 for h in up], up) == pytest.approx(100)
    assert fibonacci(100, 0)["0.500"] == 50
    assert sum(v for _, v in volume_profile(wave(50), [1.0] * 50)) == 50


def test_neural_does_not_use_test_data_to_fit_and_predicts_next_candle():
    closes = wave(300)
    base = logistic_baseline(closes)
    assert base == logistic_baseline(closes) and 0 <= base["next_up_probability"] <= 1
    # mudar só o último fechamento precisa mudar a previsão (o original previa o candle anterior)
    moved = logistic_baseline(closes[:-1] + [closes[-1] * 1.05])
    assert moved["next_up_probability"] != base["next_up_probability"]
    with pytest.raises(ValueError):
        logistic_baseline(wave(100))


def test_market_scenarios_reproducible():
    assert market_scenarios(wave(100)) == market_scenarios(wave(100))


def test_flow_uses_only_a_consistent_book(broker):
    ctx = context(broker)
    assert flow(ctx).status == "sem_dados"
    ctx.book = {"bids": [["100", "3"]], "asks": [["101", "1"]]}
    assert "+0.50" in flow(ctx).summary
    ctx.book = {"bids": [["102", "1"]], "asks": [["101", "1"]]}
    assert flow(ctx).status == "sem_dados"
    assert neural(ctx).status == "ok"


def test_slow_ai_is_validated_against_fresh_quote_and_clock(engine):
    """A cotação do início do ciclo não pode autorizar uma ordem minutos depois."""
    pipeline, broker, _ = build(engine, __import__("palacio.store").store.Store(),
                                lambda *a: answer("BUY"), env=ENV)
    ctx = context(broker)
    start_price = str(ctx.quotes["BTCUSDT"].price)
    later = NOW + timedelta(seconds=400)
    ctx.refresh = lambda: (quote(start_price, at=later), later)
    meeting = pipeline.run(ctx)
    assert meeting["risk_reasons"] == ["decisão expirada"] and not broker.fills

    pipeline, broker, _ = build(engine, __import__("palacio.store").store.Store(),
                                lambda *a: answer("BUY"), env=ENV)
    ctx = context(broker)
    soon = NOW + timedelta(seconds=90)
    ctx.refresh = lambda: (quote("200", at=soon), soon)  # preço disparou durante a análise
    meeting = pipeline.run(ctx)
    assert "distante" in meeting["risk_reasons"][0] and not broker.fills


# Cenários dos testes do Muse, expressos contra o motor integrado.
def test_round_trip_is_profitable_after_costs(broker):
    broker.execute(order(qty="5"), quote(), NOW)
    later = NOW + timedelta(seconds=10)
    result, fill = broker.execute(order("CLOSE", price="110", now=later), quote("110", at=later), later)
    assert result.approved and fill and broker.portfolio.cash > D("10000")


def test_order_above_total_exposure_is_blocked(broker):
    """Falha encontrada na auditoria: o limite total ignorava o valor da própria ordem."""
    broker.portfolio.positions = {"ETHUSDT": D("29")}
    broker.portfolio.avg_cost = {"ETHUSDT": D("100")}
    broker.portfolio.cash = D("7100")
    quotes = {**quote(), **quote(symbol="ETHUSDT")}
    result, _ = broker.execute(order(qty="2"), quotes, NOW)
    assert "exposição total" in " ".join(result.reasons)
