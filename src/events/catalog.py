"""Central de eventos para o escritório 3D (Lovable).

Cada evento carrega: identificador, agente responsável, departamento,
horário, atividade, status, resultado, origem dos dados e ambiente.
O frontend usa esses eventos para animar funcionários e reuniões —
nenhuma atividade é fabricada: eventos nascem apenas de trabalho real.
"""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class EventType(str, Enum):
    AGENT_STARTED = "agent_started"
    AGENT_ANALYZING = "agent_analyzing"
    AGENT_COMPLETED = "agent_completed"
    AGENT_ERROR = "agent_error"
    MEETING_STARTED = "meeting_started"
    MEETING_COMPLETED = "meeting_completed"
    DECISION_CREATED = "decision_created"
    RISK_APPROVED = "risk_approved"
    RISK_REJECTED = "risk_rejected"
    SIMULATION_ORDER_CREATED = "simulation_order_created"
    SIMULATION_ORDER_CLOSED = "simulation_order_closed"
    PORTFOLIO_UPDATED = "portfolio_updated"
    MARKET_UPDATED = "market_updated"
    SYSTEM_HALTED = "system_halted"


class OfficeEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: uuid4().hex)
    type: EventType
    agent_id: Optional[str] = None
    agent_name: Optional[str] = None
    department: Optional[str] = None
    at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    activity: str = ""
    status: str = "ok"  # ok | running | error | blocked
    result: Optional[str] = None
    data_origin: str = "binance_rest"  # binance_rest | binance_ws | simulated | internal
    environment: str = "simulation"
    cycle_id: Optional[str] = None
    payload: dict[str, Any] = Field(default_factory=dict)


class EventCenter:
    """Publica eventos do catálogo e mantém histórico para REST/WebSocket."""

    def __init__(self, environment: str = "simulation", history_limit: int = 1000) -> None:
        self.environment = environment
        self.history: list[OfficeEvent] = []
        self.history_limit = history_limit
        self._subscribers: list = []

    def subscribe(self, handler) -> None:
        self._subscribers.append(handler)

    def emit(self, type: EventType, **kwargs) -> OfficeEvent:
        event = OfficeEvent(type=type, environment=self.environment, **kwargs)
        self.history.append(event)
        if len(self.history) > self.history_limit:
            self.history = self.history[-self.history_limit:]
        for handler in self._subscribers:
            try:
                handler(event)
            except Exception:
                pass
        return event

    def agent_event(self, type: EventType, agent, activity: str, cycle_id: str,
                    status: str = "ok", result: Optional[str] = None,
                    data_origin: str = "binance_rest", payload: Optional[dict] = None) -> OfficeEvent:
        return self.emit(
            type,
            agent_id=agent.config.agent_id,
            agent_name=agent.config.name,
            department=agent.config.department.value,
            activity=activity,
            status=status,
            result=result,
            data_origin=data_origin,
            cycle_id=cycle_id,
            payload=payload or {},
        )
