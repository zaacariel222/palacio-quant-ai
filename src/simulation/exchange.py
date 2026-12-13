"""Simulador financeiro (paper trading) e adaptador Binance Spot Testnet.

O simulador é o ambiente padrão. O adaptador de testnet implementa a
assinatura HMAC da Binance, mas só opera com credenciais de testnet
definidas no ambiente — nunca com chaves reais nesta fase.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from core.schemas import PortfolioSnapshot, Position


@dataclass
class Order:
    order_id: str
    symbol: str
    side: str  # BUY | SELL
    quantity: float
    price: float
    status: str = "FILLED"
    fee: float = 0.0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class PaperExchange:
    """Corretora simulada com taxas, slippage e conciliação de ordens."""

    def __init__(self, initial_cash: float = 100_000.0, fee_pct: float = 0.1, slippage_pct: float = 0.05) -> None:
        self.cash = initial_cash
        self.fee_pct = fee_pct
        self.slippage_pct = slippage_pct
        self.positions: dict[str, Position] = {}
        self.orders: list[Order] = []
        self.equity_peak = initial_cash
        self.daily_pnl = 0.0
        self.last_trade_at: dict[str, datetime] = {}
        self._seen_client_ids: set[str] = set()

    def execute(self, symbol: str, side: str, quantity: float, reference_price: float, client_order_id: Optional[str] = None) -> Order:
        if client_order_id and client_order_id in self._seen_client_ids:
            raise ValueError(f"Ordem duplicada detectada: {client_order_id}")
        if client_order_id:
            self._seen_client_ids.add(client_order_id)
        slip = self.slippage_pct / 100.0
        fill_price = reference_price * (1 + slip) if side == "BUY" else reference_price * (1 - slip)
        notional = quantity * fill_price
        fee = notional * self.fee_pct / 100.0
        if side == "BUY":
            if notional + fee > self.cash:
                raise ValueError("Saldo insuficiente na simulação.")
            self.cash -= notional + fee
            pos = self.positions.get(symbol)
            if pos:
                total_qty = pos.quantity + quantity
                avg = (pos.quantity * pos.entry_price + quantity * fill_price) / total_qty
                self.positions[symbol] = Position(symbol=symbol, quantity=total_qty, entry_price=avg, current_price=fill_price)
            else:
                self.positions[symbol] = Position(symbol=symbol, quantity=quantity, entry_price=fill_price, current_price=fill_price)
        elif side == "SELL":
            pos = self.positions.get(symbol)
            if not pos or pos.quantity < quantity:
                raise ValueError("Posição insuficiente para venda na simulação.")
            self.cash += notional - fee
            realized = (fill_price - pos.entry_price) * quantity - fee
            self.daily_pnl += realized
            remaining = pos.quantity - quantity
            if remaining <= 1e-12:
                del self.positions[symbol]
            else:
                self.positions[symbol] = Position(symbol=symbol, quantity=remaining, entry_price=pos.entry_price, current_price=fill_price)
        else:
            raise ValueError(f"Lado inválido: {side}")
        order = Order(order_id=uuid4().hex, symbol=symbol, side=side, quantity=quantity, price=fill_price, fee=fee)
        self.orders.append(order)
        self.last_trade_at[symbol] = order.created_at
        self._update_peak()
        return order

    def mark_to_market(self, prices: dict[str, float]) -> None:
        for symbol, price in prices.items():
            if symbol in self.positions:
                p = self.positions[symbol]
                self.positions[symbol] = Position(symbol=symbol, quantity=p.quantity, entry_price=p.entry_price, current_price=price)
        self._update_peak()

    def _update_peak(self) -> None:
        equity = self.cash + sum(p.market_value for p in self.positions.values())
        self.equity_peak = max(self.equity_peak, equity)

    def snapshot(self) -> PortfolioSnapshot:
        return PortfolioSnapshot(
            cash=self.cash,
            positions=list(self.positions.values()),
            equity_peak=self.equity_peak,
            daily_pnl=self.daily_pnl,
            last_trade_at=dict(self.last_trade_at),
        )


class BinanceTestnetAdapter:
    """Adaptador Binance Spot Testnet (assinatura HMAC-SHA256).

    Não é usado por padrão. Exige BINANCE_TESTNET_API_KEY/SECRET no ambiente.
    """

    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None, base_url: Optional[str] = None) -> None:
        self.api_key = api_key or os.environ.get("BINANCE_TESTNET_API_KEY")
        self.api_secret = api_secret or os.environ.get("BINANCE_TESTNET_API_SECRET")
        self.base_url = (base_url or os.environ.get("BINANCE_TESTNET_BASE_URL", "https://testnet.binance.vision")).rstrip("/")

    def _sign(self, query: str) -> str:
        if not self.api_secret:
            raise RuntimeError("Credenciais de testnet ausentes.")
        return hmac.new(self.api_secret.encode(), query.encode(), hashlib.sha256).hexdigest()

    def place_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> dict:
        if not self.api_key:
            raise RuntimeError("BINANCE_TESTNET_API_KEY não definida.")
        import httpx

        params = {
            "symbol": symbol, "side": side, "type": "LIMIT", "timeInForce": "GTC",
            "quantity": f"{quantity}", "price": f"{price}", "timestamp": int(time.time() * 1000),
        }
        query = "&".join(f"{k}={v}" for k, v in params.items())
        signed = f"{query}&signature={self._sign(query)}"
        resp = httpx.post(f"{self.base_url}/api/v3/order?{signed}", headers={"X-MBX-APIKEY": self.api_key}, timeout=30.0)
        resp.raise_for_status()
        return resp.json()
