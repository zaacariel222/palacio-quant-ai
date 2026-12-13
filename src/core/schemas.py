"""Schemas estruturados da PALÁCIO QUANT AI.

Toda informação que circula entre agentes passa por estes modelos.
Regras universais embutidas:
- evidência exige fonte, horário e tipo (fato/hipótese/previsão);
- decisão executável (BUY/SELL/CLOSE) exige RiskCheck aprovado;
- relatórios exigem resumo não vazio e declaram dados ausentes.
"""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator, model_validator


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class InformationType(str, Enum):
    FACT = "FACT"
    HYPOTHESIS = "HYPOTHESIS"
    PREDICTION = "PREDICTION"


class ConfidenceLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class DecisionType(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"
    WAIT = "WAIT"
    CLOSE = "CLOSE"
    CANCEL = "CANCEL"
    HALT = "HALT"


EXECUTABLE_DECISIONS = {DecisionType.BUY, DecisionType.SELL, DecisionType.CLOSE}


class Department(str, Enum):
    MARKET_INTELLIGENCE = "01_inteligencia_de_mercado"
    TECHNICAL_ANALYSIS = "02_analise_tecnica"
    QUANTITATIVE = "03_inteligencia_quantitativa"
    CAPITAL_PROTECTION = "04_protecao_patrimonial"
    EXECUTIVE_COUNCIL = "05_conselho_executivo"
    EXECUTION_AUDIT = "06_execucao_e_auditoria"


class Source(BaseModel):
    name: str = Field(min_length=1)
    url: Optional[str] = None
    retrieved_at: datetime = Field(default_factory=utcnow)
    reliability: float = Field(default=0.5, ge=0.0, le=1.0)


class Evidence(BaseModel):
    statement: str = Field(min_length=1)
    info_type: InformationType
    source: Source
    observed_at: datetime = Field(default_factory=utcnow)
    confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM
    data_ref: Optional[str] = None  # referência ao dado bruto (ex.: dataset, candle, hash)


def create_evidence(
    statement: str,
    info_type: InformationType,
    source_name: str,
    source_url: Optional[str] = None,
    reliability: float = 0.5,
    confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM,
    data_ref: Optional[str] = None,
) -> Evidence:
    """Helper obrigatório: força rastreabilidade de origem em toda evidência."""
    return Evidence(
        statement=statement,
        info_type=info_type,
        source=Source(name=source_name, url=source_url, reliability=reliability),
        confidence=confidence,
        data_ref=data_ref,
    )


class AgentReport(BaseModel):
    report_id: str = Field(default_factory=lambda: uuid4().hex)
    agent_id: str
    agent_name: str
    department: Department
    cycle_id: str
    created_at: datetime = Field(default_factory=utcnow)
    summary: str = Field(min_length=1)
    evidences: list[Evidence] = Field(default_factory=list)
    findings: dict[str, Any] = Field(default_factory=dict)
    risks: list[str] = Field(default_factory=list)
    divergences: list[str] = Field(default_factory=list)
    missing_data: list[str] = Field(default_factory=list)
    recommendation: Optional[str] = None
    confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM
    error: Optional[str] = None

    @field_validator("summary")
    @classmethod
    def _summary_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("summary não pode ser vazio")
        return v


class RiskCheckResult(BaseModel):
    approved: bool
    reasons: list[str] = Field(default_factory=list)
    checks: dict[str, bool] = Field(default_factory=dict)
    checked_at: datetime = Field(default_factory=utcnow)
    limits_version: str = "1.0.0"


class FinalDecision(BaseModel):
    decision_id: str = Field(default_factory=lambda: uuid4().hex)
    decision: DecisionType
    symbol: Optional[str] = None
    rationale: str = Field(min_length=1)
    evidences: list[Evidence] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    valid_until: Optional[datetime] = None
    risk_check: Optional[RiskCheckResult] = None
    proposed_quantity: Optional[float] = None
    proposed_price: Optional[float] = None
    created_at: datetime = Field(default_factory=utcnow)

    @model_validator(mode="after")
    def _executable_requires_risk_approval(self) -> "FinalDecision":
        if self.decision in EXECUTABLE_DECISIONS:
            if self.risk_check is None or not self.risk_check.approved:
                raise ValueError(
                    f"Decisão {self.decision.value} exige RiskCheck aprovado do motor independente de risco."
                )
            if not self.symbol:
                raise ValueError(f"Decisão {self.decision.value} exige símbolo.")
        return self


class MeetingRecord(BaseModel):
    meeting_id: str = Field(default_factory=lambda: uuid4().hex)
    cycle_id: str
    topic: str
    participants: list[str]
    started_at: datetime = Field(default_factory=utcnow)
    ended_at: Optional[datetime] = None
    data_reviewed: list[str] = Field(default_factory=list)
    conclusions: list[str] = Field(default_factory=list)
    divergences: list[str] = Field(default_factory=list)
    evidences: list[Evidence] = Field(default_factory=list)
    final_decision: Optional[FinalDecision] = None
    risk_validation: Optional[RiskCheckResult] = None
    compute_cost_usd: float = 0.0

    @property
    def duration_seconds(self) -> Optional[float]:
        if self.ended_at is None:
            return None
        return (self.ended_at - self.started_at).total_seconds()


class AgentMemoryEntry(BaseModel):
    entry_id: str = Field(default_factory=lambda: uuid4().hex)
    agent_id: str
    cycle_id: Optional[str] = None
    created_at: datetime = Field(default_factory=utcnow)
    kind: str = "observation"  # observation | decision | error | lesson
    content: str = Field(min_length=1)
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    evidences: list[Evidence] = Field(default_factory=list)


class AgentMessage(BaseModel):
    message_id: str = Field(default_factory=lambda: uuid4().hex)
    sender: str
    recipient: str  # agent_id ou "broadcast"
    cycle_id: str
    created_at: datetime = Field(default_factory=utcnow)
    subject: str
    body: dict[str, Any] = Field(default_factory=dict)


class Position(BaseModel):
    symbol: str
    quantity: float
    entry_price: float
    current_price: float

    @property
    def market_value(self) -> float:
        return self.quantity * self.current_price

    @property
    def unrealized_pnl(self) -> float:
        return (self.current_price - self.entry_price) * self.quantity


class PortfolioSnapshot(BaseModel):
    cash: float
    positions: list[Position] = Field(default_factory=list)
    equity_peak: float
    daily_pnl: float = 0.0
    last_trade_at: dict[str, datetime] = Field(default_factory=dict)
    taken_at: datetime = Field(default_factory=utcnow)

    @property
    def equity(self) -> float:
        return self.cash + sum(p.market_value for p in self.positions)

    @property
    def drawdown_pct(self) -> float:
        if self.equity_peak <= 0:
            return 0.0
        return max(0.0, (self.equity_peak - self.equity) / self.equity_peak * 100.0)

    @property
    def total_exposure_pct(self) -> float:
        eq = self.equity
        if eq <= 0:
            return 0.0
        return sum(p.market_value for p in self.positions) / eq * 100.0

    def exposure_pct(self, symbol: str) -> float:
        eq = self.equity
        if eq <= 0:
            return 0.0
        return sum(p.market_value for p in self.positions if p.symbol == symbol) / eq * 100.0


class Candle(BaseModel):
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class MarketSnapshot(BaseModel):
    symbol: str
    candles: list[Candle]
    source: str = "simulated"
    retrieved_at: datetime = Field(default_factory=utcnow)

    @property
    def last_price(self) -> Optional[float]:
        return self.candles[-1].close if self.candles else None
