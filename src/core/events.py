"""Event bus em processo (substituível por Redis em produção).

Publica eventos estruturados de agentes, decisões, risco e auditoria.
Assinantes recebem eventos de forma síncrona e isolada: uma falha de
assinante nunca derruba o publicador, mas é registrada.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Callable

EventHandler = Callable[[dict[str, Any]], None]


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)
        self.history: list[dict[str, Any]] = []
        self.handler_errors: list[dict[str, Any]] = []

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        self._handlers[event_type].append(handler)

    def publish(self, event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        event = {
            "type": event_type,
            "at": datetime.now(timezone.utc).isoformat(),
            "payload": payload,
        }
        self.history.append(event)
        for handler in self._handlers.get(event_type, []) + self._handlers.get("*", []):
            try:
                handler(event)
            except Exception as exc:  # isolamento de assinantes
                self.handler_errors.append({"event": event, "error": repr(exc)})
        return event
