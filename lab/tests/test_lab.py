"""Testes do laboratório (dados sintéticos determinísticos)."""
import numpy as np
import pandas as pd
import pytest

from lab import metrics
from lab.arena import run_arena, run_strategy
from lab.audit import GateVariant, ablation_report
from lab.data import validate_frame
from lab.specialists import Argus, Cost, Darwin, Judge, Regime, Tempest, Validator
from lab.strategies import ALL_STRATEGIES, BuyAndHold, EmaCrossover


@pytest.fixture
def frame():
    rng = np.random.default_rng(3)
    n = 500
    close = 100 * np.cumprod(1 + rng.normal(0.0005, 0.01, n))
    return pd.DataFrame({
        "ts": np.arange(n) * 3_600_000, "open": close, "high": close * 1.01,
        "low": close * 0.99, "close": close, "volume": rng.uniform(1, 10, n),
    })


def test_metrics_basics():
    assert metrics.max_drawdown(np.array([100.0, 110.0, 99.0])) == pytest.approx(0.1)
    assert metrics.profit_factor([10.0, -5.0, 5.0]) == pytest.approx(3.0)
    assert metrics.binomial_pvalue(10, 10) < 0.01
    assert metrics.binomial_pvalue(5, 10) > 0.5
    lo, hi = metrics.bootstrap_ci(np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0]))
    assert lo < 3.5 < hi
    assert metrics.bonferroni([0.001, 0.04], 0.05) == [True, False]


def test_validate_frame(frame):
    assert validate_frame(frame) == []
    dup = pd.concat([frame, frame.iloc[[0]]]).sort_values("ts")
    assert any("duplicados" in p for p in validate_frame(dup))


def test_strategies_positions(frame):
    for strat in ALL_STRATEGIES:
        pos = strat.positions(frame)
        assert len(pos) == len(frame)
        assert set(np.unique(pos)).issubset({0.0, 1.0, -1.0})


def test_buy_and_hold_matches_price(frame):
    r = run_strategy(BuyAndHold(), frame, "TEST")
    expected = (frame["close"].iloc[-1] / frame["close"].iloc[0] - 1) * 100
    assert r.net_return_pct == pytest.approx(expected, abs=0.5)  # menos custos
    assert r.n_trades == 1


def test_arena_ranking_and_holdout(frame):
    rows = run_arena([BuyAndHold(), EmaCrossover()], frame.iloc[:375], frame.iloc[375:], "TEST")
    assert len(rows) == 2
    assert all("composite_score" in r and "holdout" in r for r in rows)
    assert rows[0]["composite_score"] >= rows[1]["composite_score"]


def test_ablation(frame):
    rows = ablation_report(frame, "TEST")
    assert rows[0]["variant"] == "porta_completa"
    assert rows[0]["decisions_changed_vs_base"] == 0
    sem_trend = next(r for r in rows if r["variant"] == "sem_trend")
    assert sem_trend["buy_candles"] >= rows[0]["buy_candles"]


def test_specialists(frame):
    assert Argus().audit({"t": frame}).findings["t"] == []
    assert "regime_share" in Regime().classify(frame).findings
    assert "shocks" in Tempest().stress(frame).findings
    rows = run_arena([BuyAndHold()], frame.iloc[:375], frame.iloc[375:], "TEST")
    assert Darwin().evaluate_generations(rows).specialist == "26_DARWIN"
    assert Validator().validate(rows).findings["bonferroni_significant"]
    assert Cost().analyze(rows).findings["buy_and_hold"]["trades"] == 1
    assert GateVariant("x").positions(frame).shape == (len(frame),)


def test_judge_empty_db(tmp_path):
    import sqlite3
    db = tmp_path / "h.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE agent_history (agent_id TEXT, cycle_id TEXT, signal INTEGER, correct INTEGER)")
    con.execute("INSERT INTO agent_history VALUES ('07_trend','c1',1,1)")
    con.execute("INSERT INTO agent_history VALUES ('07_trend','c2',-1,0)")
    con.commit(); con.close()
    rep = Judge().judge(db)
    assert rep.findings["agents"]["07_trend"]["accuracy"] == 0.5
