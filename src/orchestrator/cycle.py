"""Orquestrador multiagente: ciclo completo de análise com reunião auditável.

Fluxo hierárquico:
  Departamentos 01–04 (relatórios) → SUPERVISOR → CHALLENGER → STRATEGIST
  → MAGNUS (proposta) → Motor de Risco Independente → EXECUTOR → AUDITOR.

O motor de risco tem prioridade sobre o conselho executivo: proposta
reprovada vira WAIT com justificativa registrada. Nada é executado fora
do ambiente de simulação nesta fase.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Optional
from uuid import uuid4

from agents.registry import build_agents
from audit.logger import AuditLogger
from core.agent_base import AgentContext
from core.events import EventBus
from core.memory import MemoryStore, SQLiteMemoryStore
from core.schemas import (
    DecisionType,
    FinalDecision,
    MeetingRecord,
    utcnow,
)
from data.market_data import SyntheticMarketData, candles_to_frame
from data.providers import (
    SimulatedMacroProvider,
    SimulatedNewsProvider,
    SimulatedOnchainProvider,
    SimulatedSentimentProvider,
)
from quantitative.indicators import compute_all
from risk.engine import RiskEngine
from risk.limits import load_limits
from simulation.exchange import PaperExchange

DEPARTMENT_ORDER = [
    "01_atlas", "02_oracle", "03_pulse", "04_leviathan", "05_macro",
    "06_vision", "07_trend", "08_volume", "09_flow", "10_levels",
    "11_einstein", "12_chronos", "13_multiverse", "14_neural",
    "15_guardian", "16_capital", "17_shield", "18_sentinel",
    "19_supervisor", "20_challenger", "21_strategist", "22_magnus",
]


class Orchestrator:
    def __init__(
        self,
        config_dir: str = "config/agents",
        risk_limits_path: str = "config/risk_limits.yaml",
        memory: Optional[MemoryStore] = None,
        audit: Optional[AuditLogger] = None,
        initial_cash: float = 100_000.0,
    ) -> None:
        self.events = EventBus()
        self.memory = memory or SQLiteMemoryStore()
        self.agents = build_agents(config_dir, memory=self.memory, events=self.events)
        self.limits = load_limits(risk_limits_path)
        self.risk = RiskEngine(self.limits)
        self.exchange = PaperExchange(initial_cash=initial_cash)
        self.audit = audit or AuditLogger()
        self.market_data = SyntheticMarketData()
        self.news = SimulatedNewsProvider()
        self.sentiment = SimulatedSentimentProvider()
        self.onchain = SimulatedOnchainProvider()
        self.macro = SimulatedMacroProvider()

    def _build_context(self, cycle_id: str, symbol: str) -> AgentContext:
        snapshot = self.market_data.get_snapshot(symbol)
        frame = candles_to_frame(snapshot)
        indicators = compute_all(frame)
        watchlist = {symbol: indicators, "ETHUSDT": compute_all(candles_to_frame(self.market_data.get_snapshot("ETHUSDT", start_price=3_400.0)))}
        self.exchange.mark_to_market({symbol: snapshot.last_price or 0.0})
        return AgentContext(
            cycle_id=cycle_id,
            symbol=symbol,
            data={
                "market": snapshot,
                "frame": frame,
                "indicators": indicators,
                "watchlist": watchlist,
                "news": self.news.latest(symbol),
                "sentiment": self.sentiment.snapshot(symbol),
                "onchain": self.onchain.snapshot(symbol),
                "macro": self.macro.snapshot(),
                "portfolio": self.exchange.snapshot(),
                "risk_limits": self.limits,
                "exchange": self.exchange,
                "health": {"market_data": True, "risk_engine": True},
            },
        )

    def run_cycle(self, symbol: str = "BTCUSDT") -> MeetingRecord:
        cycle_id = uuid4().hex
        meeting = MeetingRecord(
            cycle_id=cycle_id,
            topic=f"Ciclo de análise de {symbol}",
            participants=[a.config.name for a in self.agents.values()],
            data_reviewed=[f"snapshot de mercado {symbol} (fonte simulada)", "indicadores determinísticos",
                           "notícias/sentimento/on-chain/macro simulados", "snapshot de portfólio"],
        )
        context = self._build_context(cycle_id, symbol)
        self.events.publish("cycle.started", {"cycle": cycle_id, "symbol": symbol})

        for agent_id in DEPARTMENT_ORDER:
            report = self.agents[agent_id].run(context)
            context.reports.append(report)

        magnus = self.agents["22_magnus"]
        proposal = magnus.propose(context)  # type: ignore[attr-defined]
        decision_type = DecisionType(proposal["decision"])
        risk_result = self.risk.check_proposal(
            decision_type,
            proposal.get("symbol"),
            context.data["portfolio"],
            asset_volatility_pct=context.data["indicators"].get("volatility_pct"),
            proposed_quantity=proposal.get("proposed_quantity"),
            proposed_price=proposal.get("proposed_price"),
        )
        evidences = [e for r in context.reports for e in r.evidences][:20]
        if decision_type in (DecisionType.BUY, DecisionType.SELL, DecisionType.CLOSE) and not risk_result.approved:
            final = FinalDecision(
                decision=DecisionType.WAIT,
                symbol=proposal.get("symbol"),
                rationale=f"Proposta {decision_type.value} reprovada pelo motor de risco: {'; '.join(risk_result.reasons)}",
                evidences=evidences,
                uncertainties=proposal.get("uncertainties", []),
                risk_check=risk_result,
                valid_until=utcnow() + timedelta(hours=1),
            )
        else:
            final = FinalDecision(
                decision=decision_type,
                symbol=proposal.get("symbol"),
                rationale=proposal["rationale"],
                evidences=evidences,
                uncertainties=proposal.get("uncertainties", []),
                risk_check=risk_result,
                proposed_quantity=proposal.get("proposed_quantity"),
                proposed_price=proposal.get("proposed_price"),
                valid_until=utcnow() + timedelta(hours=1),
            )
        context.data["approved_decision"] = final

        executor_report = self.agents["23_executor"].run(context)
        context.reports.append(executor_report)
        auditor_report = self.agents["24_auditor"].run(context)
        context.reports.append(auditor_report)

        meeting.conclusions = [r.summary for r in context.reports]
        meeting.divergences = sorted({d for r in context.reports for d in r.divergences})
        meeting.evidences = evidences
        meeting.final_decision = final
        meeting.risk_validation = risk_result
        meeting.ended_at = utcnow()
        self.audit.record_meeting(meeting)
        self.events.publish("cycle.finished", {"cycle": cycle_id, "decision": final.decision.value})
        return meeting
