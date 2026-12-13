from core.schemas import DecisionType, PortfolioSnapshot, Position
from risk.engine import RiskEngine
from risk.limits import RiskLimits


def portfolio(cash=100_000.0, positions=None, peak=100_000.0, daily=0.0):
    return PortfolioSnapshot(cash=cash, positions=positions or [], equity_peak=peak, daily_pnl=daily)


def test_buy_approved_within_limits():
    engine = RiskEngine(RiskLimits())
    r = engine.check_proposal(DecisionType.BUY, "BTCUSDT", portfolio(),
                              asset_volatility_pct=2.0, proposed_quantity=0.1, proposed_price=65_000.0)
    assert r.approved


def test_buy_blocked_by_drawdown():
    engine = RiskEngine(RiskLimits())
    p = portfolio(cash=80_000.0, peak=100_000.0)
    r = engine.check_proposal(DecisionType.BUY, "BTCUSDT", p, proposed_quantity=0.1, proposed_price=65_000.0)
    assert not r.approved
    assert r.checks["drawdown"] is False


def test_buy_blocked_by_per_asset_exposure():
    engine = RiskEngine(RiskLimits())
    r = engine.check_proposal(DecisionType.BUY, "BTCUSDT", portfolio(),
                              proposed_quantity=1.0, proposed_price=65_000.0)
    assert not r.approved
    assert r.checks["per_asset_exposure"] is False


def test_close_always_approved():
    engine = RiskEngine(RiskLimits())
    p = portfolio(cash=10_000.0, positions=[Position(symbol="BTCUSDT", quantity=1, entry_price=60_000, current_price=50_000)], peak=200_000.0)
    r = engine.check_proposal(DecisionType.CLOSE, "BTCUSDT", p)
    assert r.approved


def test_circuit_breaker_blocks_after_losses():
    engine = RiskEngine(RiskLimits())
    for _ in range(4):
        engine.breaker.record_trade_result(-1.0, 100_000.0)
    r = engine.check_proposal(DecisionType.BUY, "BTCUSDT", portfolio(), proposed_quantity=0.1, proposed_price=65_000.0)
    assert not r.approved
    assert r.checks["circuit_breaker"] is False
