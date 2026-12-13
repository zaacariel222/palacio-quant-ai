"""Avaliação: acerto dos sinais de cada agente e desempenho da carteira por janela.

Um sinal só é julgado quando passa o horizonte fixo (24 candles), contra o fechamento daquele
momento. A versão original julgava pelo preço do ciclo seguinte, qualquer que fosse o intervalo.
"""
from datetime import timedelta

from palacio.data.binance import INTERVAL_MS
from palacio.schemas import utcnow

HORIZON_CANDLES = 24
MIN_SAMPLES = 30
WINDOWS = {"1h": timedelta(hours=1), "24h": timedelta(hours=24), "7d": timedelta(days=7), "30d": timedelta(days=30),
           "90d": timedelta(days=90)}


def record_signals(store, meeting: dict, candles, interval: str) -> None:
    step = INTERVAL_MS[interval]
    closed_at, price = candles[-1].open_time + step, candles[-1].close
    for r in meeting["reports"]:
        if r["status"] == "ok" and r["signal"] in ("BUY", "SELL"):
            store.db.execute(
                "INSERT INTO predictions(meeting_id,agent,mode,model,symbol,interval,signal,price,created_ms,due_ms) "
                "VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(meeting_id, agent) DO NOTHING",
                (meeting["id"], r["agent"], r["mode"], r.get("model"), meeting["symbol"], interval, r["signal"],
                 price, closed_at, closed_at + HORIZON_CANDLES * step))


def resolve_signals(store, cache) -> int:
    done = 0
    for id_, symbol, interval, signal, price, due in store.db.execute(
            "SELECT id,symbol,interval,signal,price,due_ms FROM predictions WHERE correct IS NULL AND due_ms<=?",
            (int(utcnow().timestamp() * 1000),)):
        row = cache.db.execute("SELECT close FROM candles WHERE symbol=? AND interval=? AND open_time=?",
                               (symbol, interval, due - INTERVAL_MS[interval]))
        if not row:
            continue
        change = (row[0][0] / price - 1) * 100
        correct = change > 0 if signal == "BUY" else change < 0
        store.db.execute("UPDATE predictions SET return_pct=?, correct=? WHERE id=?", (change, int(correct), id_))
        done += 1
    return done


def scorecard(store) -> dict:
    agents = []
    for agent, mode, model, total, judged, hits, average in store.db.execute(
            "SELECT agent, mode, model, COUNT(*), COUNT(correct), COALESCE(SUM(correct),0), "
            "AVG(CASE WHEN signal='BUY' THEN return_pct ELSE -return_pct END) "
            "FROM predictions GROUP BY agent, mode, model ORDER BY agent"):
        judged, hits = int(judged), int(hits)
        agents.append({"agent": agent, "mode": mode, "model": model, "signals": int(total), "judged": judged,
                       "accuracy_pct": round(hits / judged * 100, 1) if judged else None,
                       "average_return_pct": round(float(average), 4) if judged else None,
                       "conclusive": judged >= MIN_SAMPLES})
    calls = [{"agent": a, "model": m, "calls": int(n), "failures": int(f), "tokens": int(t or 0),
              "cost_usd": round(float(c or 0), 6), "average_latency_ms": round(float(l or 0))}
             for a, m, n, f, t, c, l in store.db.execute(
                 "SELECT agent, model, COUNT(*), SUM(CASE WHEN status<>'ok' THEN 1 ELSE 0 END), SUM(tokens), "
                 "SUM(cost_usd), AVG(latency_ms) FROM ai_calls GROUP BY agent, model ORDER BY agent")]
    return {"horizon_candles": HORIZON_CANDLES, "minimum_samples": MIN_SAMPLES, "signals": agents, "ai_calls": calls,
            "note": "Retorno bruto, sem custos. Com menos de 30 sinais julgados o acerto não é conclusivo."}


def window_report(store, cache, window: str, symbols, interval: str) -> dict:
    since = utcnow() - WINDOWS[window]
    start = since.isoformat()
    fills = store.fills(start)
    equity = [float(e["equity"]) for e in reversed(store.events("equity", since=start))]
    closed = [float(f["realized_pnl"]) for f in fills if f["realized_pnl"] is not None]
    gains, losses = sum(p for p in closed if p > 0), -sum(p for p in closed if p < 0)
    peak, drawdown = 0.0, 0.0
    for value in equity:
        peak = max(peak, value)
        drawdown = max(drawdown, (peak - value) / peak * 100 if peak else 0)
    hold = {}
    for symbol in symbols:
        closes = [r[0] for r in cache.db.execute(
            "SELECT close FROM candles WHERE symbol=? AND interval=? AND open_time>=? ORDER BY open_time",
            (symbol, interval, int(since.timestamp() * 1000)))]
        hold[symbol] = round((closes[-1] / closes[0] - 1) * 100, 4) if len(closes) > 1 else None
    by_asset: dict[str, float] = {}
    for f in fills:
        by_asset[f["symbol"]] = by_asset.get(f["symbol"], 0.0) + float(f["realized_pnl"] or 0)
    return {
        "window": window, "since": start, "fills": len(fills), "closed_trades": len(closed),
        "win_rate_pct": round(sum(p > 0 for p in closed) / len(closed) * 100, 1) if closed else None,
        "expectancy": round(sum(closed) / len(closed), 6) if closed else None,
        "gross_profit": round(gains, 6), "gross_loss": round(losses, 6),
        "profit_factor": round(gains / losses, 4) if losses else None,
        "realized_pnl": round(sum(closed), 6), "fees": round(sum(float(f["fee"]) for f in fills), 6),
        "slippage": round(sum(float(f["slippage"]) for f in fills), 6),
        "equity_points": len(equity),
        "net_return_pct": round((equity[-1] / equity[0] - 1) * 100, 4) if len(equity) > 1 else None,
        "max_drawdown_pct": round(drawdown, 4) if equity else None,
        "buy_and_hold_pct": hold, "realized_by_asset": by_asset,
        "exits": {k: sum(f["origin"] == k for f in fills) for k in ("stop_loss", "take_profit", "liquidacao")},
    }
