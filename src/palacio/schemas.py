"""Contratos de dados compartilhados entre agentes, risco e simulador."""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum
from uuid import uuid4

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Kind(StrEnum):
    FACT = "FACT"
    HYPOTHESIS = "HYPOTHESIS"
    PREDICTION = "PREDICTION"


class Action(StrEnum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"
    WAIT = "WAIT"
    CLOSE = "CLOSE"
    CANCEL = "CANCEL"
    HALT = "HALT"


ORDER_ACTIONS = frozenset({Action.BUY, Action.SELL, Action.CLOSE})


class Evidence(Frozen):
    """Toda informação carrega origem, horário e tipo."""

    statement: str = Field(min_length=1)
    source: str = Field(min_length=1)
    observed_at: AwareDatetime
    kind: Kind


class AgentReport(Frozen):
    agent: str
    summary: str = Field(min_length=1)
    evidence: tuple[Evidence, ...] = ()
    uncertainties: tuple[str, ...] = ()
    objections: tuple[str, ...] = ()
    signal: Action = Action.WAIT
    status: str = "ok"  # ok | sem_dados | desconectado | nao_implementado | erro
    mode: str = "calculo"  # calculo | ia | regras
    model: str | None = None  # "provedor:modelo" quando mode == "ia"
    reaproveitada: bool = False  # Fase 24-J: resposta de IA reaproveitada do cache (sem chamada nova, sem custo)
    created_at: AwareDatetime = Field(default_factory=utcnow)


class Decision(Frozen):
    """Proposta do CEO (MAGNUS). Não autoriza nada: o motor de risco decide."""

    id: str = Field(default_factory=lambda: uuid4().hex)
    action: Action
    symbol: str | None = None
    quantity: Decimal | None = Field(default=None, gt=0)
    price: Decimal | None = Field(default=None, gt=0)
    rationale: str = Field(min_length=1)
    evidence: tuple[Evidence, ...] = ()
    uncertainties: tuple[str, ...] = ()
    created_at: AwareDatetime = Field(default_factory=utcnow)
    valid_until: AwareDatetime
    # Duas decisões com a mesma chave (ex.: mesmo candle) só podem executar uma vez.
    dedupe_key: str | None = None

    def fingerprint(self) -> str:
        """Identifica o conteúdo aprovado: mudar qualquer campo invalida a aprovação."""
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()

    @model_validator(mode="after")
    def _orders_are_complete(self) -> "Decision":
        if self.action in ORDER_ACTIONS:
            if not (self.symbol and self.quantity and self.price):
                raise ValueError(f"{self.action} exige symbol, quantity e price")
            if not self.evidence:
                raise ValueError(f"{self.action} exige evidências")
        return self


class Quote(Frozen):
    symbol: str
    price: Decimal = Field(gt=0)
    volatility_pct: Decimal | None = Field(default=None, ge=0)
    observed_at: AwareDatetime
    source: str = Field(min_length=1)


class RiskResult(Frozen):
    decision_id: str
    approved: bool
    reasons: tuple[str, ...] = ()
    checked_at: AwareDatetime
    fingerprint: str = ""
