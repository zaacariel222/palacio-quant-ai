"""Fluxo hierárquico dos 24 agentes: análise paralela → conselho → risco → execução → auditoria.

Sem IA conectada, o MAGNUS decide WAIT. O modo de regras (rules_fallback) é opcional e
aparece identificado como "regras" nas atas.
"""
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import ROUND_DOWN, Decimal

from palacio.agents.registry import AgentConfig
from palacio.ai.gateway import Gateway
from palacio.ai.providers import AIError
from palacio.orchestrator.analysts import ANALYSTS, Context, missing
from palacio.schemas import ORDER_ACTIONS, Action, AgentReport, Decision, Kind
from palacio.simulation.broker import SimulatedBroker
from palacio.store import SHARED_MEMORY, Store

# Quem cada membro do conselho ouve. A ordem das etapas garante que o remetente já falou.
FIELD_AGENTS = tuple(fn.__name__.upper() for fn in ANALYSTS) + ("ORACLE", "PULSE")
RISK_AGENTS = ("GUARDIAN", "CAPITAL", "SHIELD", "SENTINEL")
HIERARCHY = {
    "SUPERVISOR": FIELD_AGENTS,
    "CHALLENGER": ("SUPERVISOR", *FIELD_AGENTS),
    "STRATEGIST": ("SUPERVISOR", "CHALLENGER", *RISK_AGENTS),
    "MAGNUS": ("SUPERVISOR", "CHALLENGER", "STRATEGIST", *RISK_AGENTS),
}


def hierarchy_messages(reports) -> list[dict]:
    """Quem entregou relatório a quem neste ciclo (registro real, para auditoria e interface)."""
    sent = {r.agent for r in reports}
    routes = {**HIERARCHY, "EXECUTOR": ("MAGNUS",), "AUDITOR": ("EXECUTOR",)}
    return [{"from": sender, "to": recipient}
            for recipient, senders in routes.items() for sender in senders if sender in sent]


class Pipeline:
    STAGES = ("validate", "analyze", "consolidate", "challenge", "strategize", "decide",
              "execute", "record")

    def __init__(self, agents: dict[str, AgentConfig], gateway: Gateway, broker: SimulatedBroker,
                 store: Store, rules_fallback: bool = False):
        self.agents, self.gateway, self.broker = agents, gateway, broker
        self.store, self.rules_fallback = store, rules_fallback

    def run(self, ctx: Context) -> dict:
        state = self.initial(ctx)
        for stage in self.STAGES:
            state.update(getattr(self, stage)(state))
        return state["meeting"]

    @staticmethod
    def initial(ctx: Context) -> dict:
        return {"ctx": ctx, "reports": [], "started": time.monotonic()}

    # ---- etapas ----
    def validate(self, state):
        ctx = state["ctx"]
        if not ctx.candles or ctx.symbol not in ctx.quotes:
            raise ValueError("sem dados de mercado")
        if not set(ctx.portfolio.positions) <= set(ctx.quotes):
            raise ValueError("falta cotação de posição aberta")
        self.broker.mark(ctx.quotes, ctx.now)
        return {"cost_start": self.gateway.usage()["cost_usd"]}

    def analyze(self, state):
        ctx = state["ctx"]
        with ThreadPoolExecutor(max_workers=6) as pool:
            jobs = [pool.submit(self._safe, fn, ctx) for fn in ANALYSTS]
            jobs += [pool.submit(self._external, "ORACLE", ctx, ctx.news),
                     pool.submit(self._external, "PULSE", ctx, ctx.social)]
            return {"reports": [job.result() for job in jobs]}

    def consolidate(self, state):
        return self._council(state, "SUPERVISOR")

    def challenge(self, state):
        if self.rules_fallback and not self.gateway.connected("CHALLENGER"):
            ctx = state["ctx"]
            notes = tuple(o for r in state["reports"] for o in r.objections)
            item = AgentReport(agent="CHALLENGER", summary=f"{len(notes)} objeção(ões) por regras",
                               objections=notes, mode="regras", created_at=ctx.now)
            return {"reports": [*state["reports"], item]}
        return self._council(state, "CHALLENGER")

    def strategize(self, state):
        return self._council(state, "STRATEGIST")

    def decide(self, state):
        ctx = state["ctx"]
        by_name = {r.agent: r for r in state["reports"]}
        held = ctx.portfolio.positions.get(ctx.symbol)
        magnus = self._council(state, "MAGNUS")["reports"][-1]
        if magnus.status != "ok" and self.rules_fallback and not self.gateway.connected("MAGNUS"):
            signal = by_name["TREND"].signal
            objections = by_name["CHALLENGER"].objections
            wanted = (Action.CLOSE if held and signal is Action.SELL
                      else Action.BUY if not held and signal is Action.BUY and not objections
                      else Action.HOLD if held else Action.WAIT)
            magnus = AgentReport(agent="MAGNUS", summary=f"regras determinísticas: {wanted}",
                                 signal=wanted, mode="regras", created_at=ctx.now)

        action = magnus.signal if magnus.status == "ok" else Action.WAIT
        rationale = magnus.summary
        # Travas de código sobre a resposta da IA.
        if action is Action.BUY and held:
            action = Action.HOLD
        elif action in (Action.SELL, Action.CLOSE):
            action = Action.CLOSE if held else Action.WAIT
        if action is Action.BUY:
            challenger = by_name["CHALLENGER"]
            if challenger.status != "ok" or by_name["SENTINEL"].objections:
                action, rationale = Action.WAIT, "compra sem contestação válida ou com falha de dados"

        price = ctx.quotes[ctx.symbol].price
        quantity = None
        if action is Action.BUY:
            budget = ctx.portfolio.cash * self.broker.max_position_fraction / 2
            quantity = (budget / price).quantize(Decimal("0.000001"), rounding=ROUND_DOWN)
            if not quantity:
                action, quantity = Action.WAIT, None
        elif action is Action.CLOSE:
            quantity = held
        facts = tuple(e for r in state["reports"] for e in r.evidence if e.kind is Kind.FACT)
        decision = Decision(
            action=action, symbol=ctx.symbol, quantity=quantity,
            price=price if action in ORDER_ACTIONS else None, rationale=rationale, evidence=facts,
            uncertainties=tuple(dict.fromkeys(u for r in state["reports"] for u in r.uncertainties)),
            created_at=ctx.now, valid_until=ctx.now + timedelta(seconds=180))
        return {"reports": [*state["reports"], magnus], "decision": decision}

    def execute(self, state):
        ctx, decision = state["ctx"], state["decision"]
        approved, reasons, fill = None, (), None
        if decision.action in ORDER_ACTIONS or decision.action is Action.HALT:
            # A análise (sobretudo com IA) leva tempo: valida com cotação e horário ATUAIS.
            quotes, now = ctx.quotes, ctx.now
            if ctx.refresh and decision.action is not Action.HALT:
                quotes, now = ctx.refresh()
            result, fill = self.broker.execute(decision, quotes, now)
            if decision.action is not Action.HALT:
                approved, reasons = result.approved, result.reasons
        text = ("ordem simulada executada" if fill else
                f"vetada: {'; '.join(reasons)}" if approved is False else "nenhuma ordem")
        executor = AgentReport(agent="EXECUTOR", summary=text, created_at=ctx.now)
        return {"reports": [*state["reports"], executor], "approved": approved,
                "reasons": reasons, "fill": fill}

    def record(self, state):
        ctx, reports = state["ctx"], state["reports"]
        down = [r.agent for r in reports if r.status != "ok"]
        auditor = AgentReport(agent="AUDITOR", created_at=ctx.now,
                              summary=f"{len(reports) - len(down)} relatórios válidos; "
                                      f"sem contribuição: {', '.join(down) or 'nenhum'}")
        reports = [*reports, auditor]
        meeting = {
            "id": state["decision"].id, "symbol": ctx.symbol, "interval": ctx.interval, "source": ctx.source,
            "ai_cost_usd": round(self.gateway.usage()["cost_usd"] - state["cost_start"], 6),
            "at": ctx.now.isoformat(), "duration_ms": round((time.monotonic() - state["started"]) * 1000),
            "reports": [r.model_dump(mode="json") for r in reports],
            "messages": hierarchy_messages(reports),
            "decision": state["decision"].model_dump(mode="json"),
            "risk_approved": state["approved"], "risk_reasons": list(state["reasons"]),
            "fill": state["fill"].model_dump(mode="json") if state["fill"] else None,
        }
        for r in reports:
            if r.status == "ok":
                self.store.remember(r.agent, f"{ctx.symbol} {ctx.now:%Y-%m-%d %H:%M}: {r.summary}"[:500])
        decision = state["decision"]
        outcome = "executada" if state["fill"] else "vetada" if state["approved"] is False else "sem ordem"
        self.store.remember(SHARED_MEMORY, f"{ctx.symbol} {ctx.now:%Y-%m-%d %H:%M}: "
                            f"{decision.action} ({outcome}) - {decision.rationale}"[:400])
        self.store.log("meeting", meeting)
        return {"reports": reports, "meeting": meeting}

    # ---- apoio ----
    def _safe(self, fn, ctx):
        name = fn.__name__.upper()
        try:
            return fn(ctx)
        except Exception as exc:  # um agente com defeito não derruba o ciclo
            self.store.log("agent_error", {"agent": name, "error": repr(exc)})
            return missing(ctx, name, f"falha: {type(exc).__name__}", "erro")

    def _ai(self, name: str, ctx, data: dict) -> AgentReport:
        if not self.gateway.connected(name):
            return missing(ctx, name, "agente desconectado: IA não configurada", "desconectado")
        try:
            answer = self.gateway.ask(name, self.agents[name].system_prompt, data)
        except Exception as exc:  # qualquer falha de IA vira relatório de erro, nunca derruba o ciclo
            self.store.log("agent_error", {"agent": name, "error": str(exc) if isinstance(exc, AIError) else repr(exc)})
            return missing(ctx, name, f"falha de IA: {exc}", "erro")
        return AgentReport(agent=name, summary=answer.summary, signal=answer.signal, mode="ia",
                           objections=tuple(answer.objections),
                           uncertainties=tuple(answer.uncertainties), created_at=ctx.now)

    def _external(self, name, ctx, items):
        if not self.gateway.connected(name):
            return missing(ctx, name, "agente desconectado: IA não configurada", "desconectado")
        if not items:
            return missing(ctx, name, "nenhuma fonte de dados integrada")
        return self._ai(name, ctx, {"symbol": ctx.symbol, "items": items})

    def _council(self, state, name):
        ctx = state["ctx"]
        keys = ("agent", "status", "mode", "summary", "signal", "objections", "uncertainties")
        data = {"symbol": ctx.symbol, "has_position": ctx.symbol in ctx.portfolio.positions,
                "shared_memory": self.store.recall(SHARED_MEMORY, 3),
                "reports": [{k: v for k, v in r.model_dump(mode="json").items() if k in keys}
                            for r in state["reports"] if r.agent in HIERARCHY[name]]}
        return {"reports": [*state["reports"], self._ai(name, ctx, data)]}
