"""Motor de Risco Independente — 100% determinístico, sem LLM.

Prioridade operacional máxima: nenhuma decisão BUY/SELL é executada sem
aprovação aqui. CLOSE/CANCEL reduzem risco e nunca são bloqueados.
Os limites vêm de config/risk_limits.yaml e não podem ser alterados
pelos agentes em tempo de execução.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from core.schemas import DecisionType, FinalDecision, PortfolioSnapshot, RiskCheckResult

from .circuit_breaker import CircuitBreaker
from .limits import RiskLimits, load_limits


class RiskEngine:
    def __init__(self, limits: Optional[RiskLimits] = None) -> None:
        self.limits = limits or load_limits()
        self.breaker = CircuitBreaker(self.limits.circuit_breaker)

    def check(
        self,
        decision: FinalDecision,
        portfolio: PortfolioSnapshot,
        asset_volatility_pct: Optional[float] = None,
        proposed_quantity: Optional[float] = None,
        proposed_price: Optional[float] = None,
        now: Optional[datetime] = None,
    ) -> RiskCheckResult:
        return self.check_proposal(
            decision.decision,
            decision.symbol,
            portfolio,
            asset_volatility_pct=asset_volatility_pct,
            proposed_quantity=proposed_quantity if proposed_quantity is not None else decision.proposed_quantity,
            proposed_price=proposed_price if proposed_price is not None else decision.proposed_price,
            now=now,
        )

    def check_proposal(
        self,
        decision_type: DecisionType,
        symbol: Optional[str],
        portfolio: PortfolioSnapshot,
        asset_volatility_pct: Optional[float] = None,
        proposed_quantity: Optional[float] = None,
        proposed_price: Optional[float] = None,
        now: Optional[datetime] = None,
    ) -> RiskCheckResult:
        """Avalia uma proposta antes da FinalDecision existir (o validador do
        schema exige RiskCheck aprovado para decisões executáveis)."""
        now = now or datetime.now(timezone.utc)
        checks: dict[str, bool] = {}
        reasons: list[str] = []

        class _D:  # adaptador interno mínimo
            decision = decision_type

        decision = _D()  # type: ignore[assignment]
        decision.symbol = symbol  # type: ignore[attr-defined]

        # Fechar/cancelar reduz risco: sempre liberado.
        if decision.decision in (DecisionType.CLOSE, DecisionType.CANCEL):
            return RiskCheckResult(
                approved=True,
                reasons=["Decisão redutora de risco: sempre liberada."],
                checks={"risk_reducing": True},
                limits_version=self.limits.version,
            )
        # HOLD/WAIT/HALT não executam ordens.
        if decision.decision in (DecisionType.HOLD, DecisionType.WAIT, DecisionType.HALT):
            return RiskCheckResult(
                approved=True,
                reasons=["Decisão sem execução de ordem."],
                checks={"no_order": True},
                limits_version=self.limits.version,
            )

        lim = self.limits.portfolio

        blocked, why = self.breaker.is_blocked(now)
        checks["circuit_breaker"] = not blocked
        if blocked:
            reasons.append(why)

        checks["drawdown"] = portfolio.drawdown_pct < lim.max_drawdown_pct
        if not checks["drawdown"]:
            reasons.append(f"Drawdown {portfolio.drawdown_pct:.2f}% ≥ limite {lim.max_drawdown_pct}%.")

        daily_loss_pct = abs(min(portfolio.daily_pnl, 0.0)) / portfolio.equity * 100.0 if portfolio.equity > 0 else 0.0
        checks["daily_loss"] = daily_loss_pct < lim.max_daily_loss_pct
        if not checks["daily_loss"]:
            reasons.append(f"Perda diária {daily_loss_pct:.2f}% ≥ limite {lim.max_daily_loss_pct}%.")

        is_new_position = decision.symbol not in {p.symbol for p in portfolio.positions}
        checks["max_positions"] = (not is_new_position) or len(portfolio.positions) < lim.max_open_positions
        if not checks["max_positions"]:
            reasons.append(f"Máximo de {lim.max_open_positions} posições abertas atingido.")

        checks["total_exposure"] = portfolio.total_exposure_pct < lim.max_total_exposure_pct
        if not checks["total_exposure"]:
            reasons.append(f"Exposição total {portfolio.total_exposure_pct:.2f}% ≥ limite {lim.max_total_exposure_pct}%.")

        if proposed_quantity and proposed_price and portfolio.equity > 0 and decision.symbol:
            proposed_pct = proposed_quantity * proposed_price / portfolio.equity * 100.0
            future_pct = portfolio.exposure_pct(decision.symbol) + proposed_pct
            checks["per_asset_exposure"] = future_pct <= lim.max_position_pct_per_asset
            if not checks["per_asset_exposure"]:
                reasons.append(
                    f"Exposição em {decision.symbol} iria a {future_pct:.2f}% > limite {lim.max_position_pct_per_asset}%."
                )
        else:
            checks["per_asset_exposure"] = True

        if decision.symbol and decision.symbol in portfolio.last_trade_at:
            elapsed_min = (now - portfolio.last_trade_at[decision.symbol]).total_seconds() / 60.0
            checks["trade_interval"] = elapsed_min >= lim.min_minutes_between_trades_same_symbol
            if not checks["trade_interval"]:
                reasons.append(
                    f"Intervalo mínimo entre trades em {decision.symbol} não respeitado ({elapsed_min:.1f} min)."
                )
        else:
            checks["trade_interval"] = True

        if asset_volatility_pct is not None:
            checks["volatility"] = asset_volatility_pct <= self.limits.asset.max_volatility_pct
            if not checks["volatility"]:
                reasons.append(
                    f"Volatilidade do ativo {asset_volatility_pct:.2f}% > limite {self.limits.asset.max_volatility_pct}%."
                )
        else:
            checks["volatility"] = True

        approved = all(checks.values())
        if approved:
            reasons.append("Todas as verificações de risco aprovadas.")
        return RiskCheckResult(
            approved=approved,
            reasons=reasons,
            checks=checks,
            limits_version=self.limits.version,
        )
