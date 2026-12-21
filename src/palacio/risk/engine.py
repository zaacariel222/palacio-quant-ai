"""Motor de risco determinístico. Nenhum modelo de IA participa daqui.

Falha fechada: se faltar um dado necessário, a ordem é recusada.
Ordens que reduzem risco (SELL/CLOSE) não são barradas por limites de perda,
mas continuam exigindo cotação recente e posição suficiente.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Mapping

from palacio.risk.limits import RiskLimits
from palacio.schemas import ORDER_ACTIONS, Action, Decision, Quote, RiskResult


def _positivo_finito(valor) -> bool:
    """H-1: Decimal finito e > 0. Rejeita None, NaN, infinitos, zero e negativos (inclusive os criados por model_copy)."""
    return isinstance(valor, Decimal) and valor.is_finite() and valor > 0


@dataclass
class Portfolio:
    cash: Decimal
    positions: dict[str, Decimal] = field(default_factory=dict)
    avg_cost: dict[str, Decimal] = field(default_factory=dict)
    peak_equity: Decimal = Decimal(0)
    day_start_equity: Decimal = Decimal(0)
    day: object = None
    consecutive_losses: int = 0
    last_loss_at: datetime | None = None
    last_buy_at: dict[str, datetime] = field(default_factory=dict)
    protection: dict[str, dict[str, Decimal]] = field(default_factory=dict)  # {"stop", "take"}
    entry_id: dict[str, str] = field(default_factory=dict)  # decisão que abriu a posição


class RiskEngine:
    def __init__(self, limits: RiskLimits):
        self._limits = limits
        self._halted = False

    @property
    def limits(self) -> RiskLimits:
        return self._limits

    @property
    def halted(self) -> bool:
        return self._halted

    def halt(self) -> None:
        """Trava novas compras. Só o proprietário destrava (reiniciando o processo)."""
        self._halted = True

    def resume(self) -> None:
        """Somente para o proprietário (CLI); nenhum agente tem essa ferramenta."""
        self._halted = False

    def check(
        self,
        decision: Decision,
        portfolio: Portfolio,
        quotes: Mapping[str, Quote],
        now: datetime,
        cost_pct: Decimal = Decimal(0),
    ) -> RiskResult:
        """cost_pct: taxa + slippage esperados, para avaliar a carteira depois da ordem."""
        reasons = self._reasons(decision, portfolio, quotes, now, cost_pct)
        return RiskResult(
            decision_id=decision.id, approved=not reasons,
            reasons=tuple(reasons), checked_at=now,
            fingerprint=decision.fingerprint(),
        )

    def _reasons(self, d, p, quotes, now, cost_pct) -> list[str]:
        lim = self._limits
        if d.action not in ORDER_ACTIONS:
            return [f"{d.action} não gera ordem"]
        if not _positivo_finito(d.quantity):
            return ["quantidade inválida (precisa ser finita e maior que zero)"]
        if not _positivo_finito(d.price):
            return ["preço inválido (precisa ser finito e maior que zero)"]
        if now > d.valid_until:
            return ["decisão expirada"]
        if d.symbol not in lim.allowed_symbols:
            return ["símbolo não autorizado"]

        # Para comprar, todas as posições precisam de cotação (patrimônio). Para sair, basta a do ativo:
        # a falha de um ativo não pode impedir o stop-loss de outro.
        reducing = d.action in (Action.SELL, Action.CLOSE)
        needed = {d.symbol} if reducing else {d.symbol, *p.positions}
        for symbol in needed:
            quote = quotes.get(symbol)
            if quote is None or quote.symbol != symbol:
                return [f"sem cotação de {symbol}"]
            if not _positivo_finito(quote.price):
                return [f"cotação inválida de {symbol}"]
            age = (now - quote.observed_at).total_seconds()
            if age > lim.max_data_age_seconds or age < -5:
                return [f"cotação de {symbol} desatualizada ou no futuro"]

        quote = quotes[d.symbol]
        deviation = abs(d.price - quote.price) / quote.price * 100
        if deviation > lim.max_price_deviation_pct:
            return ["preço da decisão distante da cotação atual"]

        held = p.positions.get(d.symbol, Decimal(0))
        if reducing:
            if held <= 0:
                return ["sem posição para reduzir (sem venda a descoberto)"]
            return [] if d.quantity <= held else ["venda maior que a posição (sem venda a descoberto)"]

        equity = p.cash + sum(q * quotes[s].price for s, q in p.positions.items())
        if equity <= 0:
            return ["patrimônio não positivo"]

        reasons = []
        order_value = d.quantity * quote.price
        costs = order_value * cost_pct / 100
        projected = equity - costs  # patrimônio depois da ordem
        exposure = sum(q * quotes[s].price for s, q in p.positions.items())
        if self._halted:
            reasons.append("sistema em HALT")
        if order_value + costs > p.cash:
            reasons.append("saldo insuficiente")
        if (held * quote.price + order_value) / projected * 100 > lim.max_position_pct:
            reasons.append("exposição por ativo acima do limite")
        if (exposure + order_value) / projected * 100 > lim.max_total_exposure_pct:
            reasons.append("exposição total acima do limite")
        if not held and len(p.positions) >= lim.max_open_positions:
            reasons.append("máximo de posições atingido")

        day_start = p.day_start_equity if p.day == now.date() else equity
        if day_start > 0 and (day_start - equity) / day_start * 100 >= lim.max_daily_loss_pct:
            reasons.append("perda diária no limite")
        peak = max(p.peak_equity, equity)
        if (peak - equity) / peak * 100 >= lim.max_drawdown_pct:
            reasons.append("drawdown no limite")
        if (
            p.consecutive_losses >= lim.max_consecutive_losses
            and p.last_loss_at
            and now - p.last_loss_at < timedelta(minutes=lim.cooldown_minutes)
        ):
            reasons.append("circuit breaker: perdas consecutivas")
        last = p.last_buy_at.get(d.symbol)
        if last and (now - last).total_seconds() < lim.min_seconds_between_buys:
            reasons.append("intervalo mínimo entre compras")
        if quote.volatility_pct is None:
            reasons.append("volatilidade desconhecida")
        elif quote.volatility_pct > lim.max_volatility_pct:
            reasons.append("volatilidade acima do limite")
        return reasons
