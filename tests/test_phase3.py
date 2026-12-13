"""Testes da Fase 03: verificação, inteligência real, IA e memória."""
from datetime import datetime, timedelta, timezone

from agents.history import AgentHistoryStore, extract_signal
from core.llm_providers import LLMGateway
from core.schemas import Candle, MarketSnapshot
from data.intelligence import classify_news, headline_sentiment
from data.verification import check_candle_continuity, check_price_consistency


def snap(candles):
    return MarketSnapshot(symbol="BTCUSDT", candles=candles)


def candle(ts, close):
    return Candle(timestamp=ts, open=close, high=close, low=close, close=close, volume=1)


def test_continuity_detects_gap():
    t0 = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    s = snap([candle(t0, 100), candle(t0 + timedelta(hours=2), 101)])
    assert check_candle_continuity(s, "1h")


def test_continuity_ok_and_jump_detected():
    t0 = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    ok = snap([candle(t0, 100), candle(t0 + timedelta(hours=1), 101)])
    assert check_candle_continuity(ok, "1h") == []
    jump = snap([candle(t0, 100), candle(t0 + timedelta(hours=1), 200)])
    assert check_candle_continuity(jump, "1h")


def test_price_consistency():
    t0 = datetime.now(timezone.utc)
    s = snap([candle(t0, 100)])
    assert check_price_consistency(s, ticker_price=100.2) == []
    assert check_price_consistency(s, ticker_price=105.0)


def test_news_classification():
    category, relevance = classify_news("SEC approves Bitcoin ETF after court ruling")
    assert category in ("regulação", "mercado")
    assert relevance >= 0.7
    category, relevance = classify_news("Local bakery opens new store")
    assert category == "geral" and relevance == 0.3


def test_headline_sentiment():
    assert headline_sentiment(["Bitcoin rally hits record", "Market surge continues"]) > 0
    assert headline_sentiment(["Crypto crash and liquidation wave"]) < 0


def test_llm_gateway_blocks_without_budget():
    gateway = LLMGateway(daily_budget_usd=5.0)
    available, reason = gateway.provider_available("claude")
    assert not available  # sem credencial no ambiente de teste


def test_llm_grounding_blocks_invented_numbers():
    gateway = LLMGateway()
    reason = gateway._grounding_check('{"summary_refined": "preço alvo 98765.43"}', "preço atual 47840.04")
    assert reason is not None
    assert gateway._grounding_check('{"summary_refined": "preço 47840.04"}', "preço atual 47840.04") is None


def test_history_scorecard(tmp_path):
    from core.schemas import AgentReport

    store = AgentHistoryStore(tmp_path / "h.db")

    def report(agent_id, findings):
        return AgentReport(agent_id=agent_id, agent_name=agent_id, department="03_inteligencia_quantitativa", cycle_id="c1",
                           summary="s", findings=findings)

    store.record_cycle("c1", [report("14_neural", {"next_up_probability": 0.8})], 100.0, {"14_neural": 5.0})
    store.resolve_outcomes(110.0)
    card = store.scorecard()[0]
    assert card["directional_accuracy"] == 1.0
    assert extract_signal(report("14_neural", {"next_up_probability": 0.3})) == -1
