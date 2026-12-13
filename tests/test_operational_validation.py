"""Validação operacional (Etapa 06): 12 cenários controlados e reproduzíveis."""
import pytest

from audit.logger import AuditLogger
from core.memory import InMemoryStore
from core.schemas import DecisionType, PortfolioSnapshot, Position
from data.market_store import MarketStore
from orchestrator.cycle import Orchestrator
from risk.engine import RiskEngine
from risk.limits import RiskLimits
from simulation.wallet import VirtualWallet


def make_orch(tmp_path, **kw):
    return Orchestrator(memory=InMemoryStore(), audit=AuditLogger(tmp_path / "a.jsonl"),
                        data_source="simulated", wallet=VirtualWallet(tmp_path / "w.db"),
                        market_store=MarketStore(tmp_path / "m.db"), **kw)


def test_01_compra_simulada(tmp_path):
    w = VirtualWallet(tmp_path / "w.db")
    trade = w.execute("BTCUSDT", "BUY", 0.1, 50_000.0)
    assert trade["status"] == "FILLED"
    assert w.summary()["open_positions"][0]["quantity"] == 0.1


def test_02_venda_simulada(tmp_path):
    w = VirtualWallet(tmp_path / "w.db")
    w.execute("BTCUSDT", "BUY", 0.1, 50_000.0)
    trade = w.execute("BTCUSDT", "SELL", 0.1, 52_000.0)
    assert trade["realized_pnl"] > 0
    assert w.summary()["open_positions"] == []


def test_03_ordem_recusada_pelo_risco():
    engine = RiskEngine(RiskLimits())
    poor = PortfolioSnapshot(cash=8_000.0, positions=[], equity_peak=10_000.0)
    result = engine.check_proposal(DecisionType.BUY, "BTCUSDT", poor,
                                   proposed_quantity=0.1, proposed_price=50_000.0)
    assert not result.approved  # drawdown de 20% bloqueia


def test_04_fechamento_de_posicao(tmp_path):
    w = VirtualWallet(tmp_path / "w.db")
    w.execute("ETHUSDT", "BUY", 1.0, 3_000.0)
    w.execute("ETHUSDT", "SELL", 1.0, 2_900.0)
    s = w.summary()
    assert s["open_positions"] == []
    assert s["realized_pnl"] < 0  # perda registrada com taxas


def test_05_execucao_parcial(tmp_path):
    w = VirtualWallet(tmp_path / "w.db")
    trade = w.execute("BTCUSDT", "BUY", 0.2, 50_000.0, available_liquidity_usd=2_500.0)
    assert trade["status"] == "PARTIALLY_FILLED"
    assert trade["quantity"] == pytest.approx(0.05)


def test_06_ordem_duplicada(tmp_path):
    w = VirtualWallet(tmp_path / "w.db")
    w.execute("BTCUSDT", "BUY", 0.05, 50_000.0, client_order_id="dup-1")
    with pytest.raises(ValueError):
        w.execute("BTCUSDT", "BUY", 0.05, 50_000.0, client_order_id="dup-1")


def test_07_perda_de_conexao_bloqueia(tmp_path):
    orch = make_orch(tmp_path)
    orch.data_source = "binance"
    orch.rest = None
    meeting = orch.run_cycle("BTCUSDT")
    assert meeting.final_decision.decision.value == "WAIT"
    assert orch.wallet.summary()["trades"] == 0


def test_08_reinicializacao_preserva_estado(tmp_path):
    db = tmp_path / "w.db"
    w = VirtualWallet(db)
    w.execute("BTCUSDT", "BUY", 0.05, 50_000.0)
    w.record_equity({"BTCUSDT": 51_000.0})
    w2 = VirtualWallet(db)
    assert w2.summary()["trades"] == 1
    assert w2.summary()["open_positions"][0]["quantity"] == 0.05
    assert w2.reconcile()["consistent"]


def test_09_stop_de_emergencia(tmp_path, monkeypatch):
    orch = make_orch(tmp_path)
    monkeypatch.setattr(Orchestrator, "EMERGENCY_FILE", str(tmp_path / "EMERGENCY_STOP"))
    orch.set_emergency_stop(True)
    assert orch.emergency_stopped()
    meeting = orch.run_cycle("BTCUSDT")
    assert meeting.final_decision.decision.value == "WAIT"
    assert "emergência" in meeting.final_decision.rationale
    orch.set_emergency_stop(False)
    assert not orch.emergency_stopped()


def test_10_dados_desatualizados(tmp_path):
    from datetime import datetime, timedelta, timezone

    from core.schemas import Candle, MarketSnapshot
    from data.verification import check_freshness

    old = datetime.now(timezone.utc) - timedelta(hours=5)
    snap = MarketSnapshot(symbol="BTCUSDT", candles=[
        Candle(timestamp=old, open=1, high=1, low=1, close=1, volume=1)])
    assert check_freshness(snap, "1h")


def test_11_falha_do_modelo_de_ia():
    from core.llm_providers import LLMGateway

    gateway = LLMGateway(daily_budget_usd=0)
    result, record = gateway.complete_structured("claude", "claude-sonnet-4-5", "22_magnus", "sys", "contexto")
    assert result is None
    assert record.blocked
    assert "credencial" in record.block_reason or "orçamento" in record.block_reason


def test_12_divergencia_de_saldo(tmp_path):
    w = VirtualWallet(tmp_path / "w.db")
    w.execute("BTCUSDT", "BUY", 0.05, 50_000.0)
    assert w.reconcile()["consistent"]
    # Adultera o saldo armazenado para simular divergência.
    w._conn.execute("UPDATE wallet_state SET cash = cash + 100 WHERE id=1")
    w._conn.commit()
    rec = w.reconcile()
    assert not rec["consistent"]
    assert rec["divergence"] == pytest.approx(100.0)
