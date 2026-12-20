"""Corretora simulada (paper trading). Não há conexão com corretora real.

Ordem de cada execução: duplicidade → motor de risco → projeção da carteira → verificação
independente → gravação atômica (ordem, execução e carteira) → só então a memória é atualizada.
"""
import copy
import threading
from dataclasses import asdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Callable, Mapping

from palacio import custos
from palacio.risk.engine import Portfolio, RiskEngine
from palacio.risk.verifier import verify
from palacio.schemas import ORDER_ACTIONS, Action, Decision, Evidence, Frozen, Kind, Quote, RiskResult
from palacio.store import Store

ZERO = Decimal(0)
EXIT_LABELS = {"stop_loss": "stop-loss", "take_profit": "take profit", "liquidacao": "liquidação de emergência"}


def _load_portfolio(d: dict) -> Portfolio:
    money = lambda m: {k: Decimal(v) for k, v in m.items()}
    moment = lambda v: datetime.fromisoformat(v) if v else None
    return Portfolio(
        cash=Decimal(d["cash"]), positions=money(d["positions"]), avg_cost=money(d["avg_cost"]),
        peak_equity=Decimal(d["peak_equity"]), day_start_equity=Decimal(d["day_start_equity"]),
        day=date.fromisoformat(d["day"]) if d["day"] else None,
        consecutive_losses=d["consecutive_losses"], last_loss_at=moment(d["last_loss_at"]),
        last_buy_at={k: moment(v) for k, v in d["last_buy_at"].items()},
        protection={s: money(v) for s, v in d.get("protection", {}).items()},
        entry_id=d.get("entry_id", {}))


class Fill(Frozen):
    decision_id: str
    symbol: str
    side: str
    quantity: Decimal
    price: Decimal
    fee: Decimal
    slippage: Decimal = ZERO
    realized_pnl: Decimal | None = None
    origin: str = "conselho"
    created_at: str = ""


class LeaseLost(RuntimeError):
    pass


class SimulatedBroker:
    def __init__(self, engine: RiskEngine, cash: Decimal, fee_pct=custos.TAXA_PCT,
                 slippage_pct=custos.DERRAPAGEM_PCT, store: Store | None = None,
                 guard: Callable[[], bool] | None = None, on_order: Callable | None = None):
        self._engine = engine
        self._fee = fee_pct / 100
        self._slippage = slippage_pct / 100
        self._store = store or Store()
        self._capital, self._guard, self._on_order = cash, guard, on_order
        self._lock = threading.RLock()
        self.parada_externa: Callable[[], bool] = lambda: False  # parada do sistema, para carteiras de conta
        self.reload()

    # ---- estado ----
    def reload(self) -> None:
        """Recupera a carteira gravada e a confere contra o histórico de execuções."""
        with self._lock:
            saved = self._store.get("broker")
            self.initial_cash = Decimal(self._store.get("initial_cash", str(self._capital)))
            if saved is None:
                cash = self.initial_cash
                self.portfolio = Portfolio(cash=cash, peak_equity=cash, day_start_equity=cash)
                self._store.put("initial_cash", str(cash))
                return
            self._import_legacy(saved)
            self.portfolio = _load_portfolio(saved["portfolio"])
            for symbol in set(self.portfolio.positions) - set(self.portfolio.protection):
                self.portfolio.protection[symbol] = self._levels(self.portfolio.avg_cost[symbol])
            problem = self.reconcile()
            if problem:
                self._store.put("halt", True)
                self._store.log("reconciliation_failed", {"problem": problem})

    def _import_legacy(self, saved: dict) -> None:
        """Versões até 0.3 guardavam execuções dentro do estado da carteira."""
        if "fills" not in saved:
            return
        with self._store.db.transaction():
            known = {f["decision_id"] for f in self._store.fills()}
            for raw in saved.pop("fills"):
                fill = Fill.model_validate(raw)
                if fill.decision_id not in known:
                    self._store.add_fill(fill.model_dump(mode="json"))
                    self._store.db.execute(
                        "INSERT INTO orders(decision_id,dedupe_key,symbol,action,quantity,price,status,reasons,"
                        "origin,created_at) VALUES (?,?,?,?,?,?,'executada','[]','legado','')",
                        (fill.decision_id, fill.decision_id, fill.symbol, fill.side, str(fill.quantity), str(fill.price)))
            saved.pop("executed", None)
            self._store.put("broker", saved)

    def reconcile(self) -> str | None:
        """Refaz caixa e posições a partir das execuções. Diferença = sistema parado."""
        cash, positions = self.initial_cash, {}
        for fill in self.fills:
            sign = 1 if fill.side == "BUY" else -1
            cash -= sign * fill.quantity * fill.price + fill.fee
            positions[fill.symbol] = positions.get(fill.symbol, ZERO) + sign * fill.quantity
        positions = {s: q for s, q in positions.items() if q}
        if positions != self.portfolio.positions:
            return f"posições não conferem com as execuções: {sorted(set(positions) | set(self.portfolio.positions))}"
        if abs(cash - self.portfolio.cash) > Decimal("0.000001"):
            return "caixa não confere com as execuções"
        return None

    @property
    def fills(self) -> list[Fill]:
        return [Fill.model_validate(f) for f in self._store.fills()]

    def _save(self, portfolio: Portfolio) -> None:
        if self._guard and not self._guard():
            raise LeaseLost("outro processo assumiu a carteira")
        self._store.put("broker", {"portfolio": asdict(portfolio)})

    def sync_halt(self) -> None:
        """Lê a parada de emergência persistida (sobrevive a reinícios)."""
        self._engine.halt() if self._store.get("halt", False) else self._engine.resume()

    @property
    def halted(self) -> bool:
        return self._engine.halted

    @property
    def max_position_fraction(self) -> Decimal:
        return self._engine.limits.max_position_pct / 100

    def snapshot(self) -> Portfolio:
        with self._lock:
            return copy.deepcopy(self.portfolio)

    def mark(self, quotes: Mapping[str, Quote], now: datetime) -> Decimal:
        """Atualiza patrimônio, pico e referência diária."""
        with self._lock:
            p = self.portfolio
            equity = p.cash + sum(q * quotes[s].price for s, q in p.positions.items())
            if p.day != now.date():
                p.day, p.day_start_equity = now.date(), equity
            p.peak_equity = max(p.peak_equity, equity)
            self._save(p)
            return equity

    # ---- ordens ----
    def execute(self, decision: Decision, quotes: Mapping[str, Quote], now: datetime,
                origin: str = "conselho") -> tuple[RiskResult, Fill | None]:
        with self._lock:
            self.sync_halt()
            refuse = lambda *why: RiskResult(decision_id=decision.id, approved=False, reasons=why, checked_at=now)
            if self._store.is_duplicate(decision.id, decision.dedupe_key):
                return self._refused(decision, refuse("ordem duplicada"), origin)
            if decision.action is Action.HALT:
                self._engine.halt()
                self._store.put("halt", True)
            cost_pct = (self._fee + self._slippage) * 100
            result = self._engine.check(decision, self.portfolio, quotes, now, cost_pct)
            if not result.approved:
                return self._refused(decision, result, origin)

            if set(self.portfolio.positions) <= set(quotes):
                self.mark(quotes, now)
            after, fill = self._project(decision, quotes, now, origin)
            problems = verify(decision, result, self.portfolio, after, fill, quotes, self._engine.limits,
                              now, self._store.get("halt", False))
            if problems:
                return self._refused(decision, refuse(*(f"verificação independente: {p}" for p in problems)), origin)

            with self._store.db.transaction():
                self._store.db.serialize()
                if decision.action is Action.BUY and (self._store.get("halt", False) or self.parada_externa()):  # parada que chegou agora
                    return self._refused(decision, refuse("parada de emergência"), origin)
                self._store.add_order(decision, "executada", (), origin, now.isoformat())
                self._store.add_fill(fill.model_dump(mode="json"))
                self._save(after)
                self._notify(decision, result, fill, origin)
            self.portfolio = after
            return result, fill

    def _refused(self, decision, result, origin):
        if decision.action in ORDER_ACTIONS:
            self._store.add_order(decision, "recusada", result.reasons, origin, result.checked_at.isoformat())
            self._notify(decision, result, None, origin)
        return result, None

    def _notify(self, decision, result, fill, origin) -> None:
        if self._on_order:
            self._on_order(decision, result, fill, origin)

    def _project(self, decision, quotes, now, origin) -> tuple[Portfolio, Fill]:
        """Carteira como ficaria; a original não é tocada."""
        p, symbol, qty = copy.deepcopy(self.portfolio), decision.symbol, decision.quantity
        buying = decision.action is Action.BUY
        reference = quotes[symbol].price
        price = reference * (1 + self._slippage if buying else 1 - self._slippage)
        fee = qty * price * self._fee
        held, realized = p.positions.get(symbol, ZERO), None
        if buying:
            total = qty * price + fee
            p.cash -= total
            p.avg_cost[symbol] = (held * p.avg_cost.get(symbol, ZERO) + total) / (held + qty)
            p.positions[symbol] = held + qty
            p.last_buy_at[symbol] = now
            p.entry_id[symbol] = decision.id
            p.protection[symbol] = self._levels(p.avg_cost[symbol])
        else:
            proceeds = qty * price - fee
            p.cash += proceeds
            realized = proceeds - qty * p.avg_cost[symbol]
            if realized < 0:
                p.consecutive_losses += 1
                p.last_loss_at = now
            else:
                p.consecutive_losses = 0
            if held == qty:
                for table in (p.positions, p.avg_cost, p.protection, p.entry_id):
                    table.pop(symbol, None)
            else:
                p.positions[symbol] = held - qty
        return p, Fill(decision_id=decision.id, symbol=symbol, side="BUY" if buying else "SELL", quantity=qty,
                       price=price, fee=fee, slippage=abs(price - reference) * qty, realized_pnl=realized,
                       origin=origin, created_at=now.isoformat())

    # ---- proteção automática ----
    def _levels(self, cost: Decimal) -> dict[str, Decimal]:
        lim = self._engine.limits
        return {"stop": cost * (1 - lim.stop_loss_pct / 100), "take": cost * (1 + lim.take_profit_pct / 100)}

    def protect(self, quotes: Mapping[str, Quote], now: datetime) -> list[tuple[str, RiskResult, Fill | None]]:
        """Stop-loss, take profit e liquidação. Regra de código: nenhum agente participa ou impede."""
        done = []
        with self._lock:
            liquidate = self._store.get("liquidate", False)
            for symbol, quantity in list(self.portfolio.positions.items()):
                quote = quotes.get(symbol)
                if quote is None:
                    continue
                levels = self.portfolio.protection.get(symbol) or self._levels(self.portfolio.avg_cost[symbol])
                kind = ("liquidacao" if liquidate else "stop_loss" if quote.price <= levels["stop"]
                        else "take_profit" if quote.price >= levels["take"] else None)
                if kind is None:
                    continue
                text = (f"{EXIT_LABELS[kind]} automático: preço {quote.price}, "
                        f"stop {levels['stop']:.4f}, alvo {levels['take']:.4f}")
                decision = Decision(
                    action=Action.CLOSE, symbol=symbol, quantity=quantity, price=quote.price, rationale=text,
                    evidence=(Evidence(statement=f"cotação de {symbol}: {quote.price}", source=quote.source,
                                       observed_at=quote.observed_at, kind=Kind.FACT),),
                    dedupe_key=f"saida:{symbol}:{self.portfolio.entry_id.get(symbol, 'legado')}",
                    created_at=now, valid_until=now + timedelta(seconds=30))
                done.append((kind, *self.execute(decision, quotes, now, origin=kind)))
            if liquidate and not self.portfolio.positions:
                self._store.put("liquidate", False)
        return done
