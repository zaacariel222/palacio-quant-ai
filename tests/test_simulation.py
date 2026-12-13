import pytest

from simulation.exchange import PaperExchange


def test_buy_and_sell_roundtrip():
    ex = PaperExchange(initial_cash=100_000.0)
    order = ex.execute("BTCUSDT", "BUY", 0.5, 60_000.0)
    assert order.status == "FILLED"
    assert ex.snapshot().positions[0].quantity == 0.5
    ex.execute("BTCUSDT", "SELL", 0.5, 66_000.0)
    assert ex.snapshot().positions == []
    assert ex.cash > 100_000.0  # lucro líquido mesmo após taxas/slippage


def test_duplicate_order_rejected():
    ex = PaperExchange()
    ex.execute("BTCUSDT", "BUY", 0.1, 60_000.0, client_order_id="abc")
    with pytest.raises(ValueError):
        ex.execute("BTCUSDT", "BUY", 0.1, 60_000.0, client_order_id="abc")


def test_insufficient_cash_rejected():
    ex = PaperExchange(initial_cash=100.0)
    with pytest.raises(ValueError):
        ex.execute("BTCUSDT", "BUY", 1.0, 60_000.0)
