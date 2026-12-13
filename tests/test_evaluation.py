from evaluation.reports import all_windows, window_report
from simulation.wallet import VirtualWallet


def test_window_report_structure(tmp_path):
    w = VirtualWallet(tmp_path / "w.db")
    w.execute("BTCUSDT", "BUY", 0.1, 50_000.0)
    w.execute("BTCUSDT", "SELL", 0.1, 52_000.0)
    w.record_equity({"BTCUSDT": 52_000.0})
    report = window_report(w, "24h")
    assert report["trades"] == 2
    assert report["net_profit"] > 0
    assert report["fees"] > 0
    assert "benchmarks" in report
    assert report["by_asset"][0]["key"] == "BTCUSDT"
    assert "profit_factor" in report and "expectancy_usd" in report
    assert report["initial_capital"] == 10_000.0


def test_all_windows(tmp_path):
    w = VirtualWallet(tmp_path / "w.db")
    reports = all_windows(w)
    assert set(reports) == {"1h", "24h", "7d", "30d", "90d"}
