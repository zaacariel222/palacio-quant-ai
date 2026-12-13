"""Corretora simulada (paper trading). Não há conexão com corretora real.

O simulador consulta o motor de risco por conta própria antes de executar,
então nenhum agente consegue "apresentar" uma aprovação.
"""
from dataclasses import asdict
from datetime import date, datetime
from decimal import Decimal
from typing import Mapping

from palacio.risk.engine import Portfolio, RiskEngine
from palacio.schemas import Action, Decision, Frozen, Quote, RiskResult
from palacio.store import Store


def _load_portfolio(d: dict) -> Portfolio:
    money = lambda m: {k: Decimal(v) for k, v in m.items()}
    moment = lambda v: datetime.fromisoformat(v) if v else None
    return Portfolio(
        cash=Decimal(d["cash"]), positions=money(d["positions"]), avg_cost=money(d["avg_cost"]),
        peak_equity=Decimal(d["peak_equity"]), day_start_equity=Decimal(d["day_start_equity"]),
        day=date.fromisoformat(d["day"]) if d["day"] else None,
        consecutive_losses=d["consecutive_losses"], last_loss_at=moment(d["last_loss_at"]),
        last_buy_at={k: moment(v) for k, v in d["last_buy_at"].items()})


class Fill(Frozen):
    decision_id: str
    symbol: str
    side: str
    quantity: Decimal
    price: Decimal
    fee: Decimal


class SimulatedBroker:
    def __init__(self, engine: RiskEngine, cash: Decimal,
                 fee_pct=Decimal("0.1"), slippage_pct=Decimal("0.05"), store: Store | None = None):
        self._engine = engine
        self._fee = fee_pct / 100
        self._slippage = slippage_pct / 100
        self.portfolio = Portfolio(cash=cash, peak_equity=cash, day_start_equity=cash)
        self.fills: list[Fill] = []
        self._executed: set[str] = set()
        self._store = store
        if store and (saved := store.get("broker")):
            self.portfolio = _load_portfolio(saved["portfolio"])
            self._executed = set(saved["executed"])
            self.fills = [Fill.model_validate(f) for f in saved["fills"]]

    def _save(self) -> None:
        if self._store:
            self._store.put("broker", {
                "portfolio": asdict(self.portfolio), "executed": sorted(self._executed),
                "fills": [f.model_dump(mode="json") for f in self.fills]})

    def sync_halt(self) -> None:
        """Lê a parada de emergência persistida (sobrevive a reinícios)."""
        if self._store:
            self._engine.halt() if self._store.get("halt", False) else self._engine.resume()

    @property
    def halted(self) -> bool:
        return self._engine.halted

    @property
    def max_position_fraction(self) -> Decimal:
        return self._engine.limits.max_position_pct / 100

    def mark(self, quotes: Mapping[str, Quote], now: datetime) -> Decimal:
        """Atualiza patrimônio, pico e referência diária."""
        p = self.portfolio
        equity = p.cash + sum(q * quotes[s].price for s, q in p.positions.items())
        if p.day != now.date():
            p.day, p.day_start_equity = now.date(), equity
        p.peak_equity = max(p.peak_equity, equity)
        self._save()
        return equity

    def execute(self, decision: Decision, quotes: Mapping[str, Quote],
                now: datetime) -> tuple[RiskResult, Fill | None]:
        self.sync_halt()
        if decision.id in self._executed:
            return RiskResult(decision_id=decision.id, approved=False,
                              reasons=("ordem duplicada",), checked_at=now), None
        if decision.action is Action.HALT:
            self._engine.halt()
            if self._store:
                self._store.put("halt", True)
        result = self._engine.check(decision, self.portfolio, quotes, now)
        if not result.approved:
            return result, None

        self.mark(quotes, now)
        p, symbol, qty = self.portfolio, decision.symbol, decision.quantity
        buying = decision.action is Action.BUY
        price = quotes[symbol].price * (1 + self._slippage if buying else 1 - self._slippage)
        fee = qty * price * self._fee
        held = p.positions.get(symbol, Decimal(0))

        if buying:
            total = qty * price + fee
            if total > p.cash:
                return RiskResult(decision_id=decision.id, approved=False,
                                  reasons=("saldo insuficiente com taxas",), checked_at=now), None
            p.cash -= total
            p.avg_cost[symbol] = (held * p.avg_cost.get(symbol, Decimal(0)) + total) / (held + qty)
            p.positions[symbol] = held + qty
            p.last_buy_at[symbol] = now
        else:
            proceeds = qty * price - fee
            p.cash += proceeds
            if proceeds < qty * p.avg_cost[symbol]:
                p.consecutive_losses += 1
                p.last_loss_at = now
            else:
                p.consecutive_losses = 0
            if held == qty:
                del p.positions[symbol], p.avg_cost[symbol]
            else:
                p.positions[symbol] = held - qty

        fill = Fill(decision_id=decision.id, symbol=symbol, side="BUY" if buying else "SELL",
                    quantity=qty, price=price, fee=fee)
        self._executed.add(decision.id)
        self.fills.append(fill)
        self._save()
        return result, fill
