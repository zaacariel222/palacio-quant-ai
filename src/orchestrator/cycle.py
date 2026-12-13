"""Orquestrador multiagente — Fase 02: dados reais, carteira virtual, eventos.

Fluxo hierárquico:
  Departamentos 01–04 → SUPERVISOR → CHALLENGER → STRATEGIST → MAGNUS
  → Motor de Risco Independente → EXECUTOR → AUDITOR.

Trava de integridade: falha de conexão ou dados desatualizados bloqueiam
novas operações simuladas (decisão forçada WAIT + evento system_halted).
Toda atividade real emite eventos do catálogo para o escritório 3D.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Optional
from uuid import uuid4

import time

from agents.history import AgentHistoryStore
from agents.registry import build_agents
from audit.logger import AuditLogger
from core.agent_base import AgentContext
from core.events import EventBus
from core.memory import MemoryStore, SQLiteMemoryStore
from core.schemas import DecisionType, FinalDecision, MeetingRecord, utcnow
from data.binance_rest import SYMBOLS, TIMEFRAMES, BinanceRestClient
from data.market_data import SyntheticMarketData, candles_to_frame
from data.market_store import MarketStore
from data.intelligence import (
    RealMacroProvider,
    RealNewsProvider,
    RealOnchainProvider,
    RealSentimentProvider,
)
from data.providers import (
    SimulatedMacroProvider,
    SimulatedNewsProvider,
    SimulatedOnchainProvider,
    SimulatedSentimentProvider,
)
from events.catalog import EventCenter, EventType
from quantitative.indicators import compute_all
from risk.engine import RiskEngine
from risk.limits import load_limits
from simulation.wallet import VirtualWallet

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
        data_source: str = "binance",
        wallet: Optional[VirtualWallet] = None,
        event_center: Optional[EventCenter] = None,
        market_store: Optional[MarketStore] = None,
        rest_client: Optional[BinanceRestClient] = None,
        ws_client=None,
    ) -> None:
        self.events = EventBus()
        self.memory = memory or SQLiteMemoryStore()
        self.agents = build_agents(config_dir, memory=self.memory, events=self.events)
        self.limits = load_limits(risk_limits_path)
        self.risk = RiskEngine(self.limits)
        self.wallet = wallet or VirtualWallet()
        self.audit = audit or AuditLogger()
        self.data_source = data_source
        self.office = event_center or EventCenter()
        self.store = market_store or MarketStore()
        self.rest = rest_client or (BinanceRestClient() if data_source == "binance" else None)
        self.ws = ws_client
        self.synthetic = SyntheticMarketData()
        self.history = AgentHistoryStore()
        self._last_regime: Optional[str] = None
        if data_source == "binance":
            self.news = RealNewsProvider()
            self.sentiment = RealSentimentProvider()
            self.onchain = RealOnchainProvider()
            self.macro = RealMacroProvider()
        else:
            self.news = SimulatedNewsProvider()
            self.sentiment = SimulatedSentimentProvider()
            self.onchain = SimulatedOnchainProvider()
            self.macro = SimulatedMacroProvider()
        self.last_integrity: dict = {"ok": True, "problems": []}

    # -- coleta de dados ---------------------------------------------------------
    def _fetch_real(self, symbol: str) -> dict:
        assert self.rest is not None
        snapshot = self.rest.klines(symbol, "1h", 200)
        self.store.save_snapshot(snapshot, "1h")
        timeframes = {}
        for tf in TIMEFRAMES:
            snap = snapshot if tf == "1h" else self.rest.klines(symbol, tf, 200)
            self.store.save_snapshot(snap, tf)
            timeframes[tf] = compute_all(candles_to_frame(snap))
        watchlist = {}
        tickers = {}
        for s in SYMBOLS:
            snap = snapshot if s == symbol else self.rest.klines(s, "1h", 200)
            self.store.save_snapshot(snap, "1h")
            watchlist[s] = compute_all(candles_to_frame(snap))
            tickers[s] = self.rest.ticker_24h(s)
        orderbook = self.rest.depth(symbol, 20)
        return {
            "market": snapshot, "timeframes": timeframes, "watchlist": watchlist,
            "tickers": tickers, "orderbook": orderbook, "data_origin": "binance_rest",
        }

    def _fetch_simulated(self, symbol: str) -> dict:
        snapshot = self.synthetic.get_snapshot(symbol)
        return {
            "market": snapshot,
            "timeframes": {"1h": compute_all(candles_to_frame(snapshot))},
            "watchlist": {symbol: compute_all(candles_to_frame(snapshot))},
            "tickers": {}, "orderbook": None, "data_origin": "simulated",
        }

    def _integrity_check(self, symbol: str, fetched: dict) -> dict:
        problems = []
        verification = None
        if self.data_source == "binance":
            if fetched.get("data_origin") != "binance_rest":
                problems.append("fonte real indisponível")
            if not self.store.is_fresh(symbol, "15m"):
                problems.append("candles de 15m desatualizados")
            if self.ws is not None and not self.ws.healthy:
                problems.append("WebSocket desconectado ou sem mensagens recentes")
            if self.rest is not None and fetched.get("market") is not None:
                try:
                    from data.verification import verify_market_data

                    tick = self.store.latest_tick.get(symbol) or {}
                    ws_mid = (tick["bid"] + tick["ask"]) / 2 if tick.get("bid") and tick.get("ask") else None
                    ticker_price = fetched.get("tickers", {}).get(symbol, {}).get("last_price")
                    verification = verify_market_data(self.rest, fetched["market"], "1h", ticker_price, ws_mid)
                    problems += verification["problems"]
                except Exception as exc:
                    problems.append(f"verificação de autenticidade falhou: {exc}")
        result = {"ok": not problems, "problems": problems, "verification": verification}
        self.last_integrity = result
        return result

    def _build_context(self, cycle_id: str, symbol: str) -> tuple[AgentContext, dict]:
        integrity_ok = True
        if self.data_source == "binance":
            try:
                fetched = self._fetch_real(symbol)
            except Exception as exc:
                cached = self.store.load_snapshot(symbol, "1h")
                if cached is not None and self.store.is_fresh(symbol, "15m"):
                    fetched = {"market": cached, "timeframes": {}, "watchlist": {}, "tickers": {},
                               "orderbook": None, "data_origin": "binance_rest_cache"}
                else:
                    fetched = self._fetch_simulated(symbol)
                    fetched["fetch_error"] = repr(exc)
        else:
            fetched = self._fetch_simulated(symbol)
        integrity = self._integrity_check(symbol, fetched)
        snapshot = fetched["market"]
        frame = candles_to_frame(snapshot)
        indicators = compute_all(frame)
        prices = {symbol: snapshot.last_price or 0.0}
        for s, t in fetched.get("tickers", {}).items():
            prices[s] = t["last_price"]
        news = self.news.latest(symbol)
        if isinstance(news, list):
            news = {"connected": bool(news), "items": news, "errors": []}
        headlines = [i.get("title", "") for i in news.get("items", [])]
        try:
            sentiment = self.sentiment.snapshot(symbol, headlines)
        except TypeError:
            sentiment = self.sentiment.snapshot(symbol)
        context = AgentContext(
            cycle_id=cycle_id,
            symbol=symbol,
            data={
                "market": snapshot,
                "frame": frame,
                "indicators": indicators,
                "timeframes": fetched.get("timeframes", {}),
                "watchlist": fetched.get("watchlist", {}),
                "tickers": fetched.get("tickers", {}),
                "orderbook": fetched.get("orderbook"),
                "news": news,
                "sentiment": sentiment,
                "onchain": self.onchain.snapshot(symbol),
                "macro": self.macro.snapshot(),
                "portfolio": self.wallet.snapshot(prices),
                "prices": prices,
                "risk_limits": self.limits,
                "wallet": self.wallet,
                "data_origin": fetched.get("data_origin", "simulated"),
                "integrity": integrity,
                "health": {
                    "market_data": integrity["ok"],
                    "risk_engine": True,
                    "websocket": (self.ws.healthy if self.ws is not None else None),
                },
            },
        )
        return context, integrity

    # -- ciclo ---------------------------------------------------------------------
    def run_cycle(self, symbol: str = "BTCUSDT", trigger: str = "manual") -> MeetingRecord:
        cycle_id = uuid4().hex
        meeting = MeetingRecord(
            cycle_id=cycle_id,
            topic=f"Ciclo de análise de {symbol} ({trigger})",
            participants=[a.config.name for a in self.agents.values()],
            data_reviewed=[f"mercado {symbol} via {self.data_source}", "indicadores multiperíodo",
                           "orderbook e tickers 24h", "carteira virtual"],
        )
        self.office.emit(EventType.MEETING_STARTED, activity=f"Reunião de análise de {symbol}",
                         cycle_id=cycle_id, data_origin="internal", payload={"trigger": trigger})
        context, integrity = self._build_context(cycle_id, symbol)
        origin = context.data["data_origin"]
        if self.emergency_stopped():
            integrity = {"ok": False, "problems": ["parada de emergência ativa"]}
            self.last_integrity = integrity
        self.office.emit(EventType.MARKET_UPDATED, activity=f"Dados de {symbol} atualizados",
                         cycle_id=cycle_id, data_origin=origin,
                         payload={"last_price": context.data["indicators"].get("last_price")})
        self.events.publish("cycle.started", {"cycle": cycle_id, "symbol": symbol})

        processing_ms: dict[str, float] = {}
        for agent_id in DEPARTMENT_ORDER:
            agent = self.agents[agent_id]
            self.office.agent_event(EventType.AGENT_STARTED, agent, f"{agent.config.name} iniciou a análise",
                                    cycle_id, status="running", data_origin=origin)
            started = time.time()
            report = agent.run(context)
            processing_ms[agent_id] = round((time.time() - started) * 1000, 1)
            context.reports.append(report)
            if report.error:
                self.office.agent_event(EventType.AGENT_ERROR, agent, f"{agent.config.name} encontrou um erro",
                                        cycle_id, status="error", result=report.error, data_origin=origin)
            else:
                self.office.agent_event(EventType.AGENT_COMPLETED, agent, f"{agent.config.name} concluiu a análise",
                                        cycle_id, result=report.summary, data_origin=origin)

        magnus = self.agents["22_magnus"]
        proposal = magnus.propose(context)  # type: ignore[attr-defined]
        decision_type = DecisionType(proposal["decision"])
        risk_result = self.risk.check_proposal(
            decision_type, proposal.get("symbol"), context.data["portfolio"],
            asset_volatility_pct=context.data["indicators"].get("volatility_pct"),
            proposed_quantity=proposal.get("proposed_quantity"),
            proposed_price=proposal.get("proposed_price"),
        )
        evidences = [e for r in context.reports for e in r.evidences][:20]

        if not integrity["ok"]:
            final = FinalDecision(
                decision=DecisionType.WAIT, symbol=symbol,
                rationale=f"Operações bloqueadas pela trava de integridade: {'; '.join(integrity['problems'])}.",
                evidences=evidences, uncertainties=proposal.get("uncertainties", []),
                risk_check=risk_result, valid_until=utcnow() + timedelta(hours=1),
            )
            self.office.emit(EventType.SYSTEM_HALTED, activity="Trava de integridade acionada",
                             cycle_id=cycle_id, status="blocked", result=final.rationale, data_origin=origin)
        elif decision_type in (DecisionType.BUY, DecisionType.SELL, DecisionType.CLOSE) and not risk_result.approved:
            final = FinalDecision(
                decision=DecisionType.WAIT, symbol=proposal.get("symbol"),
                rationale=f"Proposta {decision_type.value} reprovada pelo motor de risco: {'; '.join(risk_result.reasons)}",
                evidences=evidences, uncertainties=proposal.get("uncertainties", []),
                risk_check=risk_result, valid_until=utcnow() + timedelta(hours=1),
            )
            self.office.emit(EventType.RISK_REJECTED, activity="Motor de risco reprovou a proposta",
                             cycle_id=cycle_id, status="blocked", result="; ".join(risk_result.reasons), data_origin="internal")
        else:
            final = FinalDecision(
                decision=decision_type, symbol=proposal.get("symbol"), rationale=proposal["rationale"],
                evidences=evidences, uncertainties=proposal.get("uncertainties", []),
                risk_check=risk_result, proposed_quantity=proposal.get("proposed_quantity"),
                proposed_price=proposal.get("proposed_price"), valid_until=utcnow() + timedelta(hours=1),
            )
            if decision_type in (DecisionType.BUY, DecisionType.SELL, DecisionType.CLOSE):
                self.office.emit(EventType.RISK_APPROVED, activity="Motor de risco aprovou a proposta",
                                 cycle_id=cycle_id, result="; ".join(risk_result.reasons), data_origin="internal")
        self.office.emit(EventType.DECISION_CREATED, activity=f"Decisão final: {final.decision.value}",
                         cycle_id=cycle_id, result=final.rationale, data_origin="internal",
                         payload={"decision": final.decision.value, "symbol": final.symbol})
        context.data["approved_decision"] = final

        executor_report = self.agents["23_executor"].run(context)
        context.reports.append(executor_report)
        if executor_report.findings.get("executed"):
            self.office.emit(EventType.SIMULATION_ORDER_CREATED, activity="Ordem simulada executada",
                             cycle_id=cycle_id, result=executor_report.summary, data_origin="internal",
                             payload=executor_report.findings)
        auditor_report = self.agents["24_auditor"].run(context)
        context.reports.append(auditor_report)

        equity = self.wallet.record_equity(context.data["prices"])
        self.office.emit(EventType.PORTFOLIO_UPDATED, activity="Carteira virtual atualizada",
                         cycle_id=cycle_id, data_origin="internal", payload=equity)

        price_now = context.data["indicators"].get("last_price") or 0.0
        self.history.resolve_outcomes(price_now)
        self.history.record_cycle(cycle_id, context.reports, price_now, processing_ms)

        meeting.conclusions = [r.summary for r in context.reports]
        meeting.divergences = sorted({d for r in context.reports for d in r.divergences})
        meeting.evidences = evidences
        meeting.final_decision = final
        meeting.risk_validation = risk_result
        meeting.ended_at = utcnow()
        self.audit.record_meeting(meeting)
        self.office.emit(EventType.MEETING_COMPLETED, activity="Reunião concluída",
                         cycle_id=cycle_id, result=f"Decisão {final.decision.value}", data_origin="internal")
        self.last_context_data = {**context.data, "reports": list(context.reports)}
        self.events.publish("cycle.finished", {"cycle": cycle_id, "decision": final.decision.value})
        return meeting

    # -- parada de emergência -----------------------------------------------------
    EMERGENCY_FILE = "data/EMERGENCY_STOP"

    def emergency_stopped(self) -> bool:
        from pathlib import Path

        return Path(self.EMERGENCY_FILE).exists()

    def set_emergency_stop(self, active: bool) -> None:
        from pathlib import Path

        path = Path(self.EMERGENCY_FILE)
        if active:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("parada de emergência acionada\n", encoding="utf-8")
            self.office.emit(EventType.SYSTEM_HALTED, activity="Parada de emergência acionada",
                             status="blocked", data_origin="internal")
        elif path.exists():
            path.unlink()

    def evaluate_extraordinary_triggers(self, meeting: MeetingRecord, context_data: dict) -> list[str]:
        """Gatilhos de reunião extraordinária (Etapa 04)."""
        triggers: list[str] = []
        if meeting.divergences:
            triggers.append("divergência entre departamentos")
        oracle = next((r for r in getattr(meeting, "_reports", []) if r.agent_id == "02_oracle"), None)
        reports = context_data.get("reports", [])
        oracle = next((r for r in reports if r.agent_id == "02_oracle"), oracle)
        if oracle and oracle.findings.get("high_relevance"):
            triggers.append("notícia relevante")
        orderbook = context_data.get("orderbook") or {}
        if orderbook.get("spread_pct", 0) > 0.1:
            triggers.append("problema de liquidez (spread elevado)")
        if not self.last_integrity.get("ok", True):
            triggers.append("anomalia operacional (integridade)")
        einstein = next((r for r in reports if r.agent_id == "11_einstein"), None)
        regime = einstein.findings.get("regime") if einstein else None
        if regime and self._last_regime and regime != self._last_regime:
            triggers.append(f"mudança de regime de volatilidade ({self._last_regime} → {regime})")
        if regime:
            self._last_regime = regime
        return triggers
