"""Central de eventos do escritório 3D (catálogo de 14 eventos, formato da Fase 02 do Muse).

Todo evento nasce de trabalho real. É gravado no banco (fonte da verdade, com cursor `seq`) e só
depois avisado pelo Redis; sem Redis, os leitores consultam o banco em intervalos curtos.
"""
import logging
import threading
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any, Literal
from uuid import uuid4

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from palacio.agents.registry import DEPARTMENTS, AgentConfig, intelligence
from palacio.schemas import utcnow
from palacio.store import Store

log = logging.getLogger("palacio")


class EventType(StrEnum):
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
    model_config = ConfigDict(extra="forbid")
    event_id: str = Field(default_factory=lambda: uuid4().hex)
    type: EventType
    agent_id: str | None = None
    agent_name: str | None = None
    department: str | None = None
    at: AwareDatetime = Field(default_factory=utcnow)
    activity: str = ""
    status: Literal["ok", "running", "error", "blocked"] = "ok"
    result: str | None = None
    data_origin: Literal["binance_rest", "binance_ws", "public_source", "ai", "internal", "test"] = "internal"
    environment: Literal["simulation"] = "simulation"
    cycle_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class AgentStatus(StrEnum):
    IDLE = "idle"                # trabalhou e aguarda o próximo ciclo
    WORKING = "working"          # executando agora
    ERROR = "error"              # a última execução falhou
    NO_DATA = "no_data"          # sem fonte de dados para trabalhar
    DISCONNECTED = "disconnected"  # depende de IA e nenhuma está conectada
    READY = "ready"              # IA conectada AGORA, ainda sem execução depois da conexão
    WAITING_EVENT = "waiting_event"  # IA conectada; no último ciclo não houve evento e ela não foi chamada (economia)


class AgentState(BaseModel):
    """Estado de um funcionário, entregue em /api/office e na conexão do WebSocket."""
    agent_id: str
    number: int
    name: str
    role: str
    department: str
    department_name: str
    status: AgentStatus
    activity: str
    last_analysis: str | None = None
    last_analysis_at: datetime | None = None
    last_activity_at: datetime | None = None
    report: dict[str, Any] | None = None
    in_meeting: bool = False
    current_meeting_id: str | None = None
    meetings_total: int = 0
    intelligence_type: Literal["mathematical", "statistical", "llm_interpretation", "deterministic_rules"]
    uses_ai: bool
    ai_connected: bool
    model: str | None = None
    last_mode: str | None = None
    ai_usage_today: dict[str, float]
    errors_total: int = 0
    last_error: str | None = None
    last_error_at: datetime | None = None
    # Fase 09.4: dados verificáveis para o Monitor dos agentes (nada estimado).
    last_duration_ms: int | None = None      # início→fim do trabalho do agente na última reunião
    analyses_total: int = 0                  # relatórios com status ok
    memories_total: int = 0                  # linhas na tabela memory deste agente (total verdadeiro)
    last_run_at: datetime | None = None      # última vez que o agente terminou um trabalho (qualquer status)
    next_run_at: datetime | None = None      # próximo ciclo: fechamento do próximo candle de 1 h
    next_run_note: str | None = None
    desatualizado: bool = False              # o estado gravado é antigo (trabalhador parado?): não é o de agora
    unavailable_reason: str | None = None    # motivo informado pelo próprio agente quando não está operacional


REPORT_STATUS = {"ok": AgentStatus.IDLE, "erro": AgentStatus.ERROR, "desconectado": AgentStatus.DISCONNECTED,
                 "sem_evento": AgentStatus.WAITING_EVENT}


class Office:
    def __init__(self, store: Store, agents: dict[str, AgentConfig], gateway=None, bus=None,
                 stale_after_s: float = 7500):
        self.stale_after_s = stale_after_s
        self.store, self.agents, self.gateway, self.bus = store, agents, gateway, bus
        self._lock = threading.Lock()

    def emit(self, type: EventType, agent: str | None = None, **fields) -> dict:
        if agent:
            config = self.agents[agent]
            fields |= {"agent_id": config.agent_id, "agent_name": agent,
                       "department": DEPARTMENTS[config.department][0]}
        event = OfficeEvent(type=type, **fields).model_dump(mode="json")
        with self.store.db.transaction():
            seq = self.store.add_event(event)
            if self.bus:
                self.store.db.after_commit(lambda: self.bus.notify(seq))
        return {"seq": seq, **event}

    def _update(self, agent: str, **changes) -> None:
        with self._lock:
            current = self.store.agent_states().get(agent, {})
            bump = changes.pop("bump", ())
            current.update(changes, last_activity_at=utcnow().isoformat())
            for key in bump:
                current[key] = current.get(key, 0) + 1
            self.store.save_agent(agent, current)

    # ---- ciclo ----
    def meeting_started(self, cycle: str, symbol: str, origin: str) -> None:
        self.emit(EventType.MEETING_STARTED, activity=f"Reunião de análise de {symbol}", status="running",
                  cycle_id=cycle, data_origin=origin,
                  payload={"symbol": symbol, "participants": [a.agent_id for a in self._ordered()]})

    def agent_started(self, agent: str, cycle: str, activity: str, origin: str) -> None:
        self._update(agent, status=AgentStatus.WORKING, activity=activity, current_meeting_id=cycle,
                     started_at=utcnow().isoformat())
        self.emit(EventType.AGENT_STARTED, agent, activity=activity, status="running", cycle_id=cycle,
                  data_origin=origin)

    def agent_analyzing(self, agent: str, cycle: str, activity: str, origin: str, **payload) -> None:
        self._update(agent, activity=activity)
        self.emit(EventType.AGENT_ANALYZING, agent, activity=activity, status="running", cycle_id=cycle,
                  data_origin=origin, payload=payload)

    def agent_finished(self, report, cycle: str, origin: str) -> None:
        agent, failed = report.agent, report.status == "erro"
        body = report.model_dump(mode="json")
        changes = {"status": REPORT_STATUS.get(report.status, AgentStatus.NO_DATA), "report": body,
                   "activity": report.summary[:200], "current_meeting_id": cycle, "last_mode": report.mode,
                   "bump": ["meetings_total"]}
        now = utcnow()
        # Fase 14.1: na mesma hora há uma reunião por ativo. "Sem evento" no segundo ativo não apaga a falha do
        # primeiro (às 04:00 de 15/12 a falha do BTC sumia atrás do "aguardando evento" do ETH).
        anterior = self.store.agent_states().get(agent, {})
        if (changes["status"] == AgentStatus.WAITING_EVENT and anterior.get("status") == AgentStatus.ERROR
                and (anterior.get("last_error_at") or "")[:13] == now.isoformat()[:13]):
            changes.update(status=AgentStatus.ERROR, report=anterior.get("report") or body,
                           activity=anterior.get("activity") or changes["activity"])
        changes["last_run_at"] = now.isoformat()
        started = self.store.agent_states().get(agent, {}).get("started_at")
        if started and changes.get("current_meeting_id") == cycle:
            changes["last_duration_ms"] = max(0, round((now - datetime.fromisoformat(started)).total_seconds() * 1000))
            changes["started_at"] = None
        else:
            changes["last_duration_ms"] = None  # o agente não chegou a trabalhar (ex.: IA não chamada sem evento)
        if report.status == "ok":
            changes |= {"last_analysis": report.summary, "last_analysis_at": now.isoformat()}
            changes["bump"].append("analyses_total")
        if failed:
            changes |= {"last_error": report.summary, "last_error_at": utcnow().isoformat()}
            changes["bump"].append("errors_total")
        self._update(agent, **changes)
        ok = report.status == "ok"
        self.emit(EventType.AGENT_ERROR if failed else EventType.AGENT_COMPLETED, agent,
                  activity=f"{agent} {'concluiu a análise' if ok else 'encontrou um erro' if failed else 'não contribuiu'}",
                  status="ok" if ok else "error" if failed else "blocked", result=report.summary,
                  cycle_id=cycle, data_origin="ai" if report.mode == "ia" else origin,
                  payload={"report_status": report.status, "mode": report.mode, "model": report.model,
                           "signal": str(report.signal), "objections": list(report.objections)})

    def meeting_finished(self, cycle: str, result: str, failed: bool = False, **payload) -> None:
        with self._lock:
            for agent, data in self.store.agent_states().items():
                if data.get("current_meeting_id") == cycle:
                    data["current_meeting_id"] = None
                    if data.get("status") == AgentStatus.WORKING:  # o ciclo caiu no meio do trabalho
                        data["status"] = AgentStatus.ERROR
                    self.store.save_agent(agent, data)
        self.emit(EventType.MEETING_COMPLETED, activity="Reunião interrompida" if failed else "Reunião concluída",
                  status="error" if failed else "ok", result=result, cycle_id=cycle, payload=payload)

    def recover(self) -> None:
        """Depois de uma queda, ninguém continua "trabalhando" numa reunião que não existe mais."""
        stuck = {d["current_meeting_id"] for d in self.store.agent_states().values() if d.get("current_meeting_id")}
        for cycle in stuck:
            self.meeting_finished(cycle, "processo reiniciado durante a reunião", failed=True)

    # ---- visão completa ----
    def _ordered(self):
        return sorted(self.agents.values(), key=lambda a: a.number)

    def snapshot(self) -> list[dict]:
        saved = self.store.agent_states()
        usage = self.gateway.usage()["by_agent"] if self.gateway else {}
        memories = dict(self.store.db.execute("SELECT agent, COUNT(*) FROM memory GROUP BY agent"))
        now = utcnow()
        next_run = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        result = []
        for config in self._ordered():
            name, data = config.codename, saved.get(config.codename, {})
            kind = intelligence(name)
            uses_ai = kind == "llm_interpretation"
            connected = bool(uses_ai and self.gateway and self.gateway.connected(name))
            slug, label = DEPARTMENTS[config.department]
            status = data.get("status") or (AgentStatus.IDLE if not uses_ai else AgentStatus.READY if connected else AgentStatus.DISCONNECTED)
            if uses_ai and status == AgentStatus.DISCONNECTED and connected:
                status = AgentStatus.READY       # estado gravado é de antes da conexão: vale o gateway de agora
            elif uses_ai and status in (AgentStatus.READY, AgentStatus.WAITING_EVENT, AgentStatus.IDLE) and not connected and data.get("status"):
                status = AgentStatus.DISCONNECTED  # perdeu a conexão (chave, orçamento ou autorização) depois do ciclo
            spent = usage.get(name, {"calls": 0, "tokens": 0, "cost_usd": 0.0})
            result.append(AgentState(
                agent_id=config.agent_id, number=config.number, name=name, role=config.role,
                department=slug, department_name=label,
                status=status,
                activity=data.get("activity") or "Aguardando o primeiro ciclo",
                last_analysis=data.get("last_analysis"), last_analysis_at=data.get("last_analysis_at"),
                last_activity_at=data.get("last_activity_at"), report=data.get("report"),
                in_meeting=bool(data.get("current_meeting_id")), current_meeting_id=data.get("current_meeting_id"),
                meetings_total=data.get("meetings_total", 0), intelligence_type=kind, uses_ai=uses_ai,
                ai_connected=connected, model=self.gateway.model_for(name) if connected else None,
                last_mode=data.get("last_mode"), ai_usage_today=spent, errors_total=data.get("errors_total", 0),
                last_error=data.get("last_error"), last_error_at=data.get("last_error_at"),
                last_duration_ms=data.get("last_duration_ms"), analyses_total=data.get("analyses_total", 0),
                memories_total=int(memories.get(name, 0)), last_run_at=data.get("last_run_at"),
                next_run_at=next_run,
                desatualizado=bool(data.get("last_run_at")) and
                (now - datetime.fromisoformat(data["last_run_at"])).total_seconds() > self.stale_after_s,
                next_run_note=("ciclo horário; a IA só é chamada em hora com evento relevante" if uses_ai
                               else "ciclo horário, a cada candle de 1 h fechado"),
                unavailable_reason=(None if status in (AgentStatus.IDLE, AgentStatus.WORKING, AgentStatus.READY, AgentStatus.WAITING_EVENT)
                                    else (f"IA desconectada: {self.gateway.why_disconnected(name)}" if uses_ai and self.gateway and not connected
                                          else (data.get("report") or {}).get("summary") or data.get("activity"))),
            ).model_dump(mode="json"))
        return result


class LocalBus:
    """Avisa os WebSockets do mesmo processo: `version` muda a cada evento."""

    def __init__(self):
        self.version = 0

    def notify(self, seq: int) -> None:
        self.version += 1

    def start(self) -> None: ...

    def stop(self) -> None: ...

    def ping(self) -> bool | None:
        return None  # sem Redis configurado


class RedisBus(LocalBus):
    """Aviso imediato entre processos. Perder o Redis só aumenta a latência, nunca perde evento."""

    CHANNEL = "palacio:events"

    def __init__(self, url: str):
        import redis
        super().__init__()
        self._redis = redis.Redis.from_url(url, socket_connect_timeout=2, health_check_interval=15)
        self._stop = threading.Event()

    def notify(self, seq: int) -> None:
        super().notify(seq)
        try:
            self._redis.publish(self.CHANNEL, seq)
        except Exception as exc:
            log.warning("redis indisponível para publicar: %s", type(exc).__name__)

    def ping(self) -> bool:
        try:
            return bool(self._redis.ping())
        except Exception:
            return False

    def listen(self) -> None:
        """Roda em thread; reconecta sozinho."""
        while not self._stop.is_set():
            try:
                with self._redis.pubsub(ignore_subscribe_messages=True) as sub:
                    sub.subscribe(self.CHANNEL)
                    while not self._stop.is_set():
                        if sub.get_message(timeout=1.0):
                            self.version += 1
            except Exception as exc:
                log.warning("redis indisponível para escutar: %s", type(exc).__name__)
                self._stop.wait(3)

    def start(self) -> None:
        threading.Thread(target=self.listen, daemon=True, name="redis").start()

    def stop(self) -> None:
        self._stop.set()
