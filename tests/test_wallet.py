import pytest

from simulation.wallet import VirtualWallet


def test_initial_balance_10000(tmp_path):
    w = VirtualWallet(tmp_path / "w.db")
    s = w.summary()
    assert s["initial_balance"] == 10_000.0
    assert s["cash"] == 10_000.0
    assert s["trades"] == 0


def test_buy_sell_ledger_and_persistence(tmp_path):
    db = tmp_path / "w.db"
    w = VirtualWallet(db)
    trade = w.execute("BTCUSDT", "BUY", 0.1, 50_000.0, client_order_id="o1")
    assert trade["fee"] > 0 and trade["slippage_usd"] > 0
    w.execute("BTCUSDT", "SELL", 0.1, 55_000.0, client_order_id="o2")
    s = w.summary()
    assert s["realized_pnl"] > 0
    assert s["fees_paid"] > 0
    assert s["open_positions"] == []
    # Persistência: nova instância enxerga o histórico.
    w2 = VirtualWallet(db)
    assert w2.summary()["trades"] == 2
    assert w2.performance_by("symbol")[0]["key"] == "BTCUSDT"


def test_duplicate_order_rejected(tmp_path):
    w = VirtualWallet(tmp_path / "w.db")
    w.execute("ETHUSDT", "BUY", 0.5, 3_000.0, client_order_id="dup")
    with pytest.raises(ValueError):
        w.execute("ETHUSDT", "BUY", 0.5, 3_000.0, client_order_id="dup")


def test_insufficient_balance_rejected(tmp_path):
    w = VirtualWallet(tmp_path / "w.db")
    with pytest.raises(ValueError):
        w.execute("BTCUSDT", "BUY", 1.0, 50_000.0)


def test_ai_cost_tracking(tmp_path):
    w = VirtualWallet(tmp_path / "w.db")
    w.add_ai_cost(1.25)
    assert w.summary()["ai_cost_usd"] == 1.25
