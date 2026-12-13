"""Circuit breaker determinístico: bloqueia novas entradas após perdas relevantes."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .limits import CircuitBreakerLimits


class CircuitBreaker:
    def __init__(self, limits: CircuitBreakerLimits) -> None:
        self.limits = limits
        self.consecutive_losses = 0
        self.window_losses: list[tuple[datetime, float]] = []  # (quando, perda % do patrimônio)
        self.blocked_until: datetime | None = None

    def record_trade_result(self, pnl_pct: float, equity: float, now: datetime | None = None) -> None:
        now = now or datetime.now(timezone.utc)
        if pnl_pct < 0:
            self.consecutive_losses += 1
            self.window_losses.append((now, abs(pnl_pct)))
        else:
            self.consecutive_losses = 0
        self._prune(now)
        if self.consecutive_losses >= self.limits.max_consecutive_losses:
            self.blocked_until = now + timedelta(minutes=self.limits.cooldown_minutes)
        if sum(v for _, v in self.window_losses) >= self.limits.max_window_loss_pct:
            self.blocked_until = now + timedelta(minutes=self.limits.cooldown_minutes)

    def _prune(self, now: datetime) -> None:
        cutoff = now - timedelta(hours=self.limits.window_hours)
        self.window_losses = [(t, v) for t, v in self.window_losses if t >= cutoff]

    def is_blocked(self, now: datetime | None = None) -> tuple[bool, str]:
        now = now or datetime.now(timezone.utc)
        if self.blocked_until and now < self.blocked_until:
            return True, f"Circuit breaker ativo até {self.blocked_until.isoformat()}."
        return False, ""
