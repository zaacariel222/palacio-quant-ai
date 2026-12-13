"""Classe base de todos os agentes da PALÁCIO QUANT AI.

Implementa as Regras Universais:
- trabalha apenas dentro do contexto validado e das próprias competências;
- registra a origem de cada informação (evidências com fonte);
- diferencia fatos, hipóteses e previsões;
- comunica falhas imediatamente com relatório de erro estruturado;
- persiste memória e publica eventos;
- nunca modifica os próprios limites operacionais (config é somente leitura).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

from .events import EventBus
from .llm import LLMClient, SimulatedLLMClient
from .memory import InMemoryStore, MemoryStore
from .schemas import (
    AgentMemoryEntry,
    AgentReport,
    ConfidenceLevel,
    Department,
    Evidence,
    InformationType,
    create_evidence,
)


class AgentState(str, Enum):
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    ERROR = "ERROR"


@dataclass(frozen=True)
class AgentConfig:
    agent_id: str
    name: str
    role: str
    department: Department
    system_prompt: str
    tools: tuple[str, ...] = ()
    permissions: tuple[str, ...] = ()
    model: str = "simulated"
    max_evidence_age_minutes: int = 120
    # mathematical | statistical | llm_interpretation | pending_integration
    intelligence_type: str = "mathematical"
    data_status: str = "real"  # real | simulated_pending_integration


@dataclass
class AgentContext:
    cycle_id: str
    symbol: str
    data: dict[str, Any] = field(default_factory=dict)
    reports: list[AgentReport] = field(default_factory=list)


class AgentBase(ABC):
    def __init__(
        self,
        config: AgentConfig,
        memory: Optional[MemoryStore] = None,
        events: Optional[EventBus] = None,
        llm: Optional[LLMClient] = None,
        gateway=None,
    ) -> None:
        self.config = config
        self.memory = memory or InMemoryStore()
        self.events = events or EventBus()
        self.llm = llm or SimulatedLLMClient()
        self.gateway = gateway
        self.state = AgentState.IDLE

    @property
    def llm_provider_model(self) -> tuple[str, str]:
        raw = self.config.model or "simulated"
        if ":" in raw:
            provider, model = raw.split(":", 1)
            return provider, model
        return raw, raw

    def interpret(self, context: "AgentContext", report: AgentReport) -> AgentReport:
        """Camada generativa opcional para agentes de interpretação.

        Sem credencial/orçamento, registra o fallback determinístico e
        devolve o relatório intacto. Com IA real, valida a resposta
        estruturada e anexa a interpretação com modelo, tokens e custo.
        A lógica de decisão nunca depende desta camada.
        """
        provider, model = self.llm_provider_model
        if provider == "simulated" or self.gateway is None:
            report.findings["llm_status"] = "simulado (sem chamada paga)"
            return report
        context_text = (
            f"Resumo determinístico: {report.summary}\n"
            f"Achados: {report.findings}\n"
            f"Evidências: {[e.statement for e in report.evidences]}\n"
            f"Riscos: {report.risks}\nDados ausentes: {report.missing_data}"
        )
        interpretation, record = self.gateway.complete_structured(
            provider, model, self.config.agent_id, self.config.system_prompt, context_text
        )
        report.findings["llm_record"] = {
            "provider": record.provider, "model": record.model,
            "input_tokens": record.input_tokens, "output_tokens": record.output_tokens,
            "cost_usd": record.cost_usd, "cached": record.cached,
            "blocked": record.blocked, "block_reason": record.block_reason,
        }
        wallet = context.data.get("wallet")
        if wallet is not None and record.cost_usd:
            wallet.add_ai_cost(record.cost_usd)
        if interpretation is None:
            report.findings["llm_status"] = f"fallback determinístico ({record.block_reason})"
            return report
        report.findings["llm_status"] = "interpretado por IA real"
        report.findings["llm_interpretation"] = interpretation.model_dump()
        return report

    # -- helpers obrigatórios -------------------------------------------------
    def evidence(
        self,
        statement: str,
        info_type: InformationType = InformationType.FACT,
        source_name: str = "ciclo de análise",
        source_url: Optional[str] = None,
        reliability: float = 0.7,
        confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM,
        data_ref: Optional[str] = None,
    ) -> Evidence:
        return create_evidence(
            statement=statement,
            info_type=info_type,
            source_name=source_name,
            source_url=source_url,
            reliability=reliability,
            confidence=confidence,
            data_ref=data_ref,
        )

    def report(
        self,
        context: AgentContext,
        summary: str,
        evidences: Optional[list[Evidence]] = None,
        findings: Optional[dict[str, Any]] = None,
        risks: Optional[list[str]] = None,
        divergences: Optional[list[str]] = None,
        missing_data: Optional[list[str]] = None,
        recommendation: Optional[str] = None,
        confidence: ConfidenceLevel = ConfidenceLevel.MEDIUM,
    ) -> AgentReport:
        return AgentReport(
            agent_id=self.config.agent_id,
            agent_name=self.config.name,
            department=self.config.department,
            cycle_id=context.cycle_id,
            summary=summary,
            evidences=evidences or [],
            findings=findings or {},
            risks=risks or [],
            divergences=divergences or [],
            missing_data=missing_data or [],
            recommendation=recommendation,
            confidence=confidence,
        )

    def remember(self, context: AgentContext, content: str, kind: str = "observation", importance: float = 0.5) -> None:
        self.memory.save(
            AgentMemoryEntry(
                agent_id=self.config.agent_id,
                cycle_id=context.cycle_id,
                kind=kind,
                content=content,
                importance=importance,
            )
        )

    # -- ciclo de execução ----------------------------------------------------
    @abstractmethod
    def analyze(self, context: AgentContext) -> AgentReport:
        """Implementação específica de cada agente."""

    def run(self, context: AgentContext) -> AgentReport:
        self.state = AgentState.RUNNING
        self.events.publish("agent.started", {"agent": self.config.agent_id, "cycle": context.cycle_id})
        try:
            report = self.analyze(context)
            if self.config.intelligence_type == "llm_interpretation":
                report = self.interpret(context, report)
            if not report.summary.strip():
                raise ValueError("Relatório com summary vazio é proibido.")
            self.remember(context, report.summary, kind="observation", importance=0.6)
            self.events.publish(
                "agent.report",
                {"agent": self.config.agent_id, "cycle": context.cycle_id, "report_id": report.report_id},
            )
            self.state = AgentState.IDLE
            return report
        except Exception as exc:
            self.state = AgentState.ERROR
            error_report = self.report(
                context,
                summary=f"Falha no agente {self.config.name}: {exc}",
                missing_data=["análise não concluída devido a erro interno"],
                confidence=ConfidenceLevel.LOW,
            )
            error_report.error = repr(exc)
            self.remember(context, error_report.summary, kind="error", importance=0.9)
            self.events.publish(
                "agent.error",
                {"agent": self.config.agent_id, "cycle": context.cycle_id, "error": repr(exc)},
            )
            return error_report
