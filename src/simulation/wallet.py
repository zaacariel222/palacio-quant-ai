"""Carteira virtual de 10.000 USDT com ledger completo e persistência.

Registra: saldo inicial/atualizado, capital comprometido, lucro realizado
e não realizado, taxas, slippage, drawdown, histórico de operações,
desempenho por ativo e por estratégia, e custos de IA.
Estado persiste em SQLite: reiniciar o serviço não perde o histórico.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from uuid import uuid4

from core.schemas import PortfolioSnapshot, Position

INITIAL_BALANCE = 10_000.0


class VirtualWallet:
    def __init__(self, db_path: str | Path = "data/wallet.db", initial_balance: float = INITIAL_BALANCE,
                 fee_pct: float = 0.1, slippage_pct: float = 0.05) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.fee_pct = fee_pct
        self.slippage_pct = slippage_pct
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._init_schema(initial_balance)

    def _init_schema(self, initial_balance: float) -> None:
        c = self._conn
        c.execute("CREATE TABLE IF NOT EXISTS wallet_state (id INTEGER PRIMARY KEY CHECK (id=1), cash REAL, initial_balance REAL, equity_peak REAL, ai_cost_usd REAL DEFAULT 0)")
        c.execute("""CREATE TABLE IF NOT EXISTS trades (
            trade_id TEXT PRIMARY KEY, client_order_id TEXT UNIQUE, symbol TEXT, side TEXT,
            quantity REAL, reference_price REAL, fill_price REAL, fee REAL, slippage_usd REAL,
            realized_pnl REAL, strategy TEXT, cycle_id TEXT, created_at TEXT, status TEXT)""")
        c.execute("CREATE TABLE IF NOT EXISTS positions (symbol TEXT PRIMARY KEY, quantity REAL, entry_price REAL)")
        c.execute("CREATE TABLE IF NOT EXISTS equity_history (ts TEXT, equity REAL, cash REAL, drawdown_pct REAL)")
        row = c.execute("SELECT cash FROM wallet_state WHERE id=1").fetchone()
        if row is None:
            c.execute("INSERT INTO wallet_state VALUES (1, ?, ?, ?, 0)", (initial_balance, initial_balance, initial_balance))
        c.commit()

    # -- estado ---------------------------------------------------------------
    @property
    def cash(self) -> float:
        return float(self._conn.execute("SELECT cash FROM wallet_state WHERE id=1").fetchone()[0])

    @property
    def initial_balance(self) -> float:
        return float(self._conn.execute("SELECT initial_balance FROM wallet_state WHERE id=1").fetchone()[0])

    def positions(self, prices: Optional[dict[str, float]] = None) -> list[Position]:
        prices = prices or {}
        rows = self._conn.execute("SELECT symbol, quantity, entry_price FROM positions").fetchall()
        return [
            Position(symbol=s, quantity=q, entry_price=e, current_price=prices.get(s, e))
            for s, q, e in rows
        ]

    def snapshot(self, prices: Optional[dict[str, float]] = None) -> PortfolioSnapshot:
        positions = self.positions(prices)
        equity = self.cash + sum(p.market_value for p in positions)
        peak = float(self._conn.execute("SELECT equity_peak FROM wallet_state WHERE id=1").fetchone()[0])
        if equity > peak:
            peak = equity
            self._conn.execute("UPDATE wallet_state SET equity_peak=? WHERE id=1", (peak,))
            self._conn.commit()
        today = datetime.now(timezone.utc).date().isoformat()
        daily = self._conn.execute(
            "SELECT COALESCE(SUM(realized_pnl),0) FROM trades WHERE substr(created_at,1,10)=?", (today,)
        ).fetchone()[0]
        last_trade = {
            s: datetime.fromisoformat(ts)
            for s, ts in self._conn.execute("SELECT symbol, MAX(created_at) FROM trades GROUP BY symbol").fetchall() if ts
        }
        return PortfolioSnapshot(cash=self.cash, positions=positions, equity_peak=peak,
                                 daily_pnl=float(daily), last_trade_at=last_trade)

    # -- operações --------------------------------------------------------------
    def execute(self, symbol: str, side: str, quantity: float, reference_price: float,
                strategy: str = "conselho_executivo", cycle_id: str = "", client_order_id: Optional[str] = None,
                available_liquidity_usd: Optional[float] = None) -> dict:
        if client_order_id and self._conn.execute(
            "SELECT 1 FROM trades WHERE client_order_id=?", (client_order_id,)
        ).fetchone():
            raise ValueError(f"Ordem duplicada: {client_order_id}")
        status = "FILLED"
        if available_liquidity_usd is not None and quantity * reference_price > available_liquidity_usd:
            quantity = round(available_liquidity_usd / reference_price, 8)
            status = "PARTIALLY_FILLED"
            if quantity <= 0:
                raise ValueError("Liquidez insuficiente para qualquer preenchimento.")
        slip = self.slippage_pct / 100.0
        fill = reference_price * (1 + slip) if side == "BUY" else reference_price * (1 - slip)
        notional = quantity * fill
        fee = notional * self.fee_pct / 100.0
        slippage_usd = abs(fill - reference_price) * quantity
        realized = 0.0
        cash = self.cash
        pos_row = self._conn.execute("SELECT quantity, entry_price FROM positions WHERE symbol=?", (symbol,)).fetchone()
        if side == "BUY":
            if notional + fee > cash:
                raise ValueError("Saldo insuficiente na carteira virtual.")
            cash -= notional + fee
            if pos_row:
                total = pos_row[0] + quantity
                avg = (pos_row[0] * pos_row[1] + quantity * fill) / total
                self._conn.execute("UPDATE positions SET quantity=?, entry_price=? WHERE symbol=?", (total, avg, symbol))
            else:
                self._conn.execute("INSERT INTO positions VALUES (?,?,?)", (symbol, quantity, fill))
        elif side == "SELL":
            if not pos_row or pos_row[0] < quantity:
                raise ValueError("Posição insuficiente para venda.")
            cash += notional - fee
            realized = (fill - pos_row[1]) * quantity - fee
            remaining = pos_row[0] - quantity
            if remaining <= 1e-12:
                self._conn.execute("DELETE FROM positions WHERE symbol=?", (symbol,))
            else:
                self._conn.execute("UPDATE positions SET quantity=? WHERE symbol=?", (remaining, symbol))
        else:
            raise ValueError(f"Lado inválido: {side}")
        trade = {
            "trade_id": uuid4().hex, "client_order_id": client_order_id, "symbol": symbol, "side": side,
            "quantity": quantity, "reference_price": reference_price, "fill_price": fill,
            "fee": fee, "slippage_usd": slippage_usd, "realized_pnl": realized,
            "strategy": strategy, "cycle_id": cycle_id,
            "created_at": datetime.now(timezone.utc).isoformat(), "status": status,
        }
        self._conn.execute("UPDATE wallet_state SET cash=? WHERE id=1", (cash,))
        self._conn.execute(
            "INSERT INTO trades VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (trade["trade_id"], client_order_id, symbol, side, quantity, reference_price, fill, fee,
             slippage_usd, realized, strategy, cycle_id, trade["created_at"], status),
        )
        self._conn.commit()
        return trade

    def reconcile(self) -> dict:
        """Recomputa o caixa a partir do ledger e detecta divergência de saldo."""
        rows = self._conn.execute(
            "SELECT side, quantity, fill_price, fee FROM trades ORDER BY created_at"
        ).fetchall()
        recomputed = self.initial_balance
        for side, qty, price, fee in rows:
            notional = qty * price
            recomputed += (-notional - fee) if side == "BUY" else (notional - fee)
        stored = self.cash
        divergence = round(stored - recomputed, 8)
        return {
            "stored_cash": stored,
            "recomputed_cash": round(recomputed, 8),
            "divergence": divergence,
            "consistent": abs(divergence) < 1e-6,
            "trades_checked": len(rows),
        }

    def add_ai_cost(self, usd: float) -> None:
        self._conn.execute("UPDATE wallet_state SET ai_cost_usd = ai_cost_usd + ? WHERE id=1", (usd,))
        self._conn.commit()

    def record_equity(self, prices: Optional[dict[str, float]] = None) -> dict:
        snap = self.snapshot(prices)
        self._conn.execute(
            "INSERT INTO equity_history VALUES (?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), snap.equity, snap.cash, snap.drawdown_pct),
        )
        self._conn.commit()
        return {"equity": snap.equity, "cash": snap.cash, "drawdown_pct": snap.drawdown_pct}

    # -- relatórios ---------------------------------------------------------------
    def summary(self, prices: Optional[dict[str, float]] = None) -> dict:
        snap = self.snapshot(prices)
        totals = self._conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(fee),0), COALESCE(SUM(slippage_usd),0), COALESCE(SUM(realized_pnl),0) FROM trades"
        ).fetchone()
        ai_cost = float(self._conn.execute("SELECT ai_cost_usd FROM wallet_state WHERE id=1").fetchone()[0])
        unrealized = sum(p.unrealized_pnl for p in snap.positions)
        committed = sum(p.market_value for p in snap.positions)
        return {
            "initial_balance": self.initial_balance,
            "cash": snap.cash,
            "equity": snap.equity,
            "committed_capital": committed,
            "realized_pnl": float(totals[3]),
            "unrealized_pnl": unrealized,
            "total_pnl": snap.equity - self.initial_balance,
            "total_pnl_pct": (snap.equity / self.initial_balance - 1) * 100,
            "fees_paid": float(totals[1]),
            "slippage_paid": float(totals[2]),
            "ai_cost_usd": ai_cost,
            "net_pnl_after_ai_costs": snap.equity - self.initial_balance - ai_cost,
            "drawdown_pct": snap.drawdown_pct,
            "trades": int(totals[0]),
            "open_positions": [
                {"symbol": p.symbol, "quantity": p.quantity, "entry_price": p.entry_price,
                 "current_price": p.current_price, "unrealized_pnl": p.unrealized_pnl}
                for p in snap.positions
            ],
        }

    def performance_by(self, dimension: str) -> list[dict]:
        if dimension not in ("symbol", "strategy"):
            raise ValueError("dimensão deve ser symbol ou strategy")
        rows = self._conn.execute(
            f"SELECT {dimension}, COUNT(*), COALESCE(SUM(realized_pnl),0), COALESCE(SUM(fee),0) FROM trades GROUP BY {dimension}"
        ).fetchall()
        return [{"key": r[0], "trades": r[1], "realized_pnl": float(r[2]), "fees": float(r[3])} for r in rows]

    def trades_since(self, since_iso: str) -> list[dict]:
        cols = ["trade_id", "symbol", "side", "quantity", "fill_price", "fee", "slippage_usd", "realized_pnl", "strategy", "created_at"]
        rows = self._conn.execute(
            f"SELECT {', '.join(cols)} FROM trades WHERE created_at>=? ORDER BY created_at", (since_iso,)
        ).fetchall()
        return [dict(zip(cols, r)) for r in rows]

    def equity_since(self, since_iso: str) -> list[dict]:
        rows = self._conn.execute(
            "SELECT ts, equity, drawdown_pct FROM equity_history WHERE ts>=? ORDER BY ts", (since_iso,)
        ).fetchall()
        return [{"ts": r[0], "equity": r[1], "drawdown_pct": r[2]} for r in rows]
