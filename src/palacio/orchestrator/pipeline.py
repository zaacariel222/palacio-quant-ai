"""Fluxo hierárquico dos 24 agentes: análise paralela → conselho → risco → execução → auditoria.

Sem IA conectada, o MAGNUS decide WAIT. O modo de regras (rules_fallback) é opcional e
aparece identificado como "regras" nas atas.
"""
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as Late
from datetime import timedelta
from decimal import ROUND_DOWN, Decimal
from uuid import uuid4

from palacio.agents.registry import AI_AGENTS, AgentConfig
from palacio.ai.gateway import Gateway
from palacio.ai.providers import AIError
from palacio.events import EventType, Office
from palacio.orchestrator.analysts import ANALYSTS, Context, missing, oracle, pulse
from palacio.orchestrator.evento import evento_relevante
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


PUBLIC_SOURCES = ("ORACLE", "PULSE", "LEVIATHAN", "MACRO")
INTERNAL = (*RISK_AGENTS, "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS", "EXECUTOR", "AUDITOR")


from palacio import aprendizado  # noqa: E402
from palacio.orchestrator import dossie  # noqa: E402


def origin_of(agent: str, ctx) -> str:
    """Origem real do que o agente leu (o original marcava notícias simuladas como Binance)."""
    if agent in PUBLIC_SOURCES:
        return "public_source"
    if agent in INTERNAL:
        return "internal"
    return "binance_rest" if "binance" in ctx.source else "test"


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
                 store: Store, rules_fallback: bool = False, office: Office | None = None,
                 agent_timeout_s: float = 30.0, por_evento: bool = False, saida_por_regra: bool = False,
                 sombra=None, ia_so_oportunidade: bool = False):
        self.agents, self.gateway, self.broker = agents, gateway, broker
        # Fase 10: versão registrada em cada reunião (exportação de sinais reproduzível).
        import hashlib, os
        self.versoes = {"codigo": os.environ.get("PALACIO_COMMIT") or "desconhecido",
                        "agentes": {n: hashlib.sha256(c.model_dump_json().encode()).hexdigest()[:12]
                                    for n, c in sorted(agents.items())}}
        # Fase 09: IA do conselho só em hora com evento relevante (economia medida no cenário C da Fase 07).
        self.por_evento, self.sombra = por_evento, sombra
        # Fase 09: com o MAGNUS indisponível e posição aberta, a saída por tendência (TREND SELL) ainda acontece.
        # Só reduz exposição; nunca abre posição. Stop, alvo e liquidação continuam fora do conselho.
        self.saida_por_regra = saida_por_regra
        # Fase 23: IA do conselho só quando a decisão pode mudar algo — uma consulta por nova alta do TREND
        # sem posição (candidata a entrada) ou, com posição aberta, nas horas com evento. Sem oportunidade, as
        # regras já dão WAIT; a IA nunca discordou delas nas 64 reuniões medidas. Desligado por padrão.
        self.ia_so_oportunidade = ia_so_oportunidade   # Fase 24-J: estado do portão gravado no banco (_portao)
        self.agent_timeout_s = agent_timeout_s
        self.store, self.rules_fallback = store, rules_fallback
        self.office = office or Office(store, agents, gateway)
        self._cycle = threading.local()

    def run(self, ctx: Context) -> dict:
        state = self.initial(ctx)
        for stage in self.STAGES:
            state.update(getattr(self, stage)(state))
        return state["meeting"]

    @staticmethod
    def initial(ctx: Context) -> dict:
        return {"ctx": ctx, "reports": [], "started": time.monotonic(), "cycle": uuid4().hex}

    # ---- etapas ----
    def validate(self, state):
        ctx = state["ctx"]
        if not ctx.candles or ctx.symbol not in ctx.quotes:
            raise ValueError("sem dados de mercado")
        if not set(ctx.portfolio.positions) <= set(ctx.quotes):
            raise ValueError("falta cotação de posição aberta")
        self.broker.mark(ctx.quotes, ctx.now)
        cycle, origin = state["cycle"], origin_of("ATLAS", ctx)
        self.office.meeting_started(cycle, ctx.symbol, origin)
        quote = ctx.quotes[ctx.symbol]
        self.office.emit(EventType.MARKET_UPDATED, activity=f"Dados de {ctx.symbol} atualizados", cycle_id=cycle,
                         data_origin=origin, payload={
                             "symbol": ctx.symbol, "price": str(quote.price), "observed_at": quote.observed_at,
                             "volatility_pct": quote.volatility_pct, "last_candle_open_ms": ctx.candles[-1].open_time})
        return {"cost_start": self.gateway.usage()["cost_usd"]}

    def analyze(self, state):
        """Análise paralela com prazo único: agente que não termina no prazo vira relatório de erro e o
        ciclo segue com os demais (antes, um agente travado travava o ciclo inteiro)."""
        ctx, cycle = state["ctx"], state["cycle"]
        pool = ThreadPoolExecutor(max_workers=6, thread_name_prefix="agente")
        tracked = lambda name, work: (name, pool.submit(self._tracked, name, ctx, cycle, work))
        try:
            jobs = [tracked(fn.__name__.upper(), lambda fn=fn: self._safe(fn, ctx)) for fn in ANALYSTS]
            jobs += [tracked("ORACLE", lambda: self._external("ORACLE", ctx, ctx.news, oracle)),
                     tracked("PULSE", lambda: self._external("PULSE", ctx, ctx.social, pulse))]
            end, reports = time.monotonic() + self.agent_timeout_s, []
            for name, job in jobs:
                try:
                    reports.append(job.result(timeout=max(0.0, end - time.monotonic())))
                except Late:
                    self.store.log("agent_error", {"agent": name, "error": f"prazo de {self.agent_timeout_s:g} s esgotado"})
                    late = missing(ctx, name, f"prazo de {self.agent_timeout_s:g} s esgotado; ciclo seguiu sem este agente", "erro")
                    self.office.agent_finished(late, cycle, origin_of(name, ctx))
                    reports.append(late)
            evento = evento_relevante([float(c.close) for c in ctx.candles])
            trend = next((r for r in reports if r.agent == "TREND" and r.status == "ok"), None)
            sinal = trend.signal if trend else None
            nova, episodio = self._portao(ctx, reports, sinal)
            oportunidade = bool(evento) if ctx.symbol in ctx.portfolio.positions else nova
            return {"reports": reports, "evento": evento, "oportunidade": oportunidade, "episodio": episodio}
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

    def consolidate(self, state):
        return self._council(state, "SUPERVISOR")

    def challenge(self, state):
        if self.rules_fallback and not self.gateway.connected("CHALLENGER"):
            ctx = state["ctx"]
            # Fase 24-J: só objeções CALCULADAS bloqueiam pelas regras. As de fontes consultivas (notícias, sentimento,
            # on-chain, macro) continuam na ata, como incerteza, mas não travam sozinhas: o PULSE objetava em 72 de 72
            # reuniões (medo extremo constante) e o modo de regras nunca poderia comprar.
            notes = bloqueantes(state["reports"])
            avisos = tuple(f"consultiva ({r.agent}): {o}" for r in state["reports"]
                           if r.mode != "calculo" for o in r.objections)
            item = self._tracked("CHALLENGER", ctx, state["cycle"], lambda: AgentReport(
                agent="CHALLENGER", summary=f"{len(notes)} objeção(ões) bloqueante(s) por regras; "
                                            f"{len(avisos)} consultiva(s) registrada(s)",
                objections=notes, uncertainties=tuple(dict.fromkeys(avisos))[:20], mode="regras", created_at=ctx.now))
            return {"reports": [*state["reports"], item]}
        return self._council(state, "CHALLENGER")

    def strategize(self, state):
        return self._council(state, "STRATEGIST")

    def decide(self, state):
        ctx = state["ctx"]
        by_name = {r.agent: r for r in state["reports"]}
        held = ctx.portfolio.positions.get(ctx.symbol)
        by_rules = self.rules_fallback and not self.gateway.connected("MAGNUS")
        magnus = None if by_rules else self._council(state, "MAGNUS")["reports"][-1]
        tipo = None
        if by_rules:
            signal = by_name["TREND"].signal
            objections = by_name["CHALLENGER"].objections
            wanted = (Action.CLOSE if held and signal is Action.SELL
                      else Action.BUY if not held and signal is Action.BUY and not objections
                      else Action.HOLD if held else Action.WAIT)
            magnus = self._tracked("MAGNUS", ctx, state["cycle"], lambda: AgentReport(
                agent="MAGNUS", summary=f"regras determinísticas: {wanted} (TREND {signal}, objeções do CHALLENGER: {len(objections)}, posição aberta: {'sim' if held else 'não'})",
                signal=wanted, mode="regras", created_at=ctx.now))

        action = magnus.signal if magnus.status == "ok" else Action.WAIT
        rationale = magnus.summary
        if magnus.status != "ok":
            rationale = f"WAIT: MAGNUS sem decisão válida ({magnus.status}): {magnus.summary}"
            tipo = "sem_evento" if magnus.status == "sem_evento" else "falha_tecnica"
            trend = by_name.get("TREND")
            if self.saida_por_regra and held and trend is not None and trend.status == "ok" and trend.signal is Action.SELL:
                action = Action.CLOSE
                rationale = (f"CLOSE por regra de saída: MAGNUS indisponível ({magnus.status}) e TREND SELL com posição "
                             f"aberta; a regra só reduz exposição ({trend.summary})")
                tipo = None
        # Travas de código sobre a resposta da IA. Toda mudança de ação registra o próprio motivo.
        if action is Action.BUY and held:
            action, rationale = Action.HOLD, f"HOLD: já existe posição em {ctx.symbol}; nova compra não acumula ({magnus.summary})"
        elif action in (Action.SELL, Action.CLOSE):
            if held:
                action = Action.CLOSE
            else:
                action, rationale = Action.WAIT, "WAIT: pedido de venda sem posição aberta (a carteira virtual não vende a descoberto)"
                tipo = "sem_posicao_para_vender"
        if action is Action.BUY:
            challenger, sentinel = by_name["CHALLENGER"], by_name["SENTINEL"]
            if sentinel.objections:
                action, rationale = Action.WAIT, "WAIT: entrada bloqueada por dados insuficientes ou com falha (SENTINEL: " + "; ".join(sentinel.objections) + ")"
                tipo = "bloqueio_protecao"
            elif challenger.status != "ok":
                action, rationale = Action.WAIT, f"WAIT: entrada sem contestação válida (CHALLENGER {challenger.status}: {challenger.summary})"
                tipo = "bloqueio_protecao"

        price = ctx.quotes[ctx.symbol].price
        quantity = None
        if action is Action.BUY:
            budget = ctx.portfolio.cash * self.broker.max_position_fraction / 2
            quantity = (budget / price).quantize(Decimal("0.000001"), rounding=ROUND_DOWN)
            if not quantity:
                action, quantity = Action.WAIT, None
                rationale = f"WAIT: tamanho calculado abaixo do mínimo (caixa {ctx.portfolio.cash}, preço {price})"
                tipo = "bloqueio_protecao"
        elif action is Action.CLOSE:
            quantity = held
        facts = tuple(e for r in state["reports"] for e in r.evidence if e.kind is Kind.FACT)
        decision = Decision(
            action=action, symbol=ctx.symbol, quantity=quantity,
            price=price if action in ORDER_ACTIONS else None, rationale=rationale, evidence=facts,
            uncertainties=tuple(dict.fromkeys(u for r in state["reports"] for u in r.uncertainties)),
            created_at=ctx.now, valid_until=ctx.now + timedelta(seconds=180),
            # Fase 24-J: uma entrada por alta do TREND (episódio). Recusa pelo risco não reserva a chave.
            dedupe_key=(f"{ctx.symbol}:{ctx.interval}:entrada:{state['episodio']}"
                        if action is Action.BUY and state.get("episodio") is not None else
                        f"{ctx.symbol}:{ctx.interval}:{ctx.candles[-1].open_time}:{action}"
                        if action in ORDER_ACTIONS else None))
        self.office.emit(EventType.DECISION_CREATED, "MAGNUS", activity=f"Decisão final: {action}",
                         result=rationale, cycle_id=state["cycle"], payload={
                             "decision_id": decision.id, "decision": str(action), "symbol": ctx.symbol,
                             "mode": magnus.mode, "model": magnus.model, "quantity": quantity, "price": decision.price})
        if action in (Action.WAIT, Action.HOLD) and tipo is None:
            tipo = "decisao_do_conselho"  # MAGNUS respondeu e escolheu não operar: ausência de oportunidade
        return {"reports": [*state["reports"], magnus], "decision": decision,
                "tipo_wait": tipo if action in (Action.WAIT, Action.HOLD) else None}

    def execute(self, state):
        ctx, decision = state["ctx"], state["decision"]
        approved, reasons, fill = None, (), None
        if decision.action in ORDER_ACTIONS or decision.action is Action.HALT:
            # A análise (sobretudo com IA) leva tempo: valida com cotação e horário ATUAIS.
            quotes, now = ctx.quotes, ctx.now
            if ctx.refresh and decision.action is not Action.HALT:
                quotes, now = ctx.refresh()
            with self.office_cycle(state["cycle"]):
                result, fill = self.broker.execute(decision, quotes, now)
            if decision.action is not Action.HALT:
                approved, reasons = result.approved, result.reasons
        text = ("ordem simulada executada" if fill else
                f"vetada: {'; '.join(reasons)}" if approved is False else "nenhuma ordem")
        executor = self._tracked("EXECUTOR", ctx, state["cycle"], lambda: AgentReport(
            agent="EXECUTOR", summary=text, created_at=ctx.now))
        return {"reports": [*state["reports"], executor], "approved": approved,
                "reasons": reasons, "fill": fill}

    def record(self, state):
        ctx, reports = state["ctx"], state["reports"]
        down = [r.agent for r in reports if r.status != "ok"]
        auditor = self._tracked("AUDITOR", ctx, state["cycle"], lambda: AgentReport(
            agent="AUDITOR", created_at=ctx.now, summary=f"{len(reports) - len(down)} relatórios válidos; "
                                                         f"sem contribuição: {', '.join(down) or 'nenhum'}"))
        reports = [*reports, auditor]
        meeting = {
            "id": state["decision"].id, "cycle_id": state["cycle"], "symbol": ctx.symbol, "interval": ctx.interval, "source": ctx.source,
            "ai_cost_usd": round(self.gateway.usage()["cost_usd"] - state["cost_start"], 6),
            "at": ctx.now.isoformat(), "duration_ms": round((time.monotonic() - state["started"]) * 1000),
            "reports": [r.model_dump(mode="json") for r in reports],
            "messages": hierarchy_messages(reports),
            "decision": state["decision"].model_dump(mode="json"),
            "risk_approved": state["approved"], "risk_reasons": list(state["reasons"]),
            "motivo_wait": state["decision"].rationale if state["decision"].action is Action.WAIT else None,
            # Fase 09: separa falha técnica de ausência de oportunidade.
            "tipo_wait": state.get("tipo_wait"), "evento": state.get("evento"),
            "has_position": ctx.symbol in ctx.portfolio.positions,
            "fill": state["fill"].model_dump(mode="json") if state["fill"] else None,
            "versoes": self.versoes,
            # Fase 19: o que o ORACLE recebeu de notícias (para medir o impacto delas na decisão, sem guardar o texto todo)
            "noticias_contexto": _noticias_contexto(ctx.news),
        }
        meeting["dossie"] = dossie.montar(meeting)  # Fase 12: contexto, evidências, risco, custos e contribuições
        for r in reports:
            if r.status == "ok":
                self.store.remember(r.agent, f"{ctx.symbol} {ctx.now:%Y-%m-%d %H:%M}: {r.summary}"[:500])
        decision = state["decision"]
        outcome = "executada" if state["fill"] else "vetada" if state["approved"] is False else "sem ordem"
        self.store.remember(SHARED_MEMORY, f"{ctx.symbol} {ctx.now:%Y-%m-%d %H:%M}: "
                            f"{decision.action} ({outcome}) - {decision.rationale}"[:400])
        self.store.log("meeting", meeting)
        portfolio = self.broker.snapshot()
        value = sum(q * ctx.quotes[s].price for s, q in portfolio.positions.items() if s in ctx.quotes)
        self.office.emit(EventType.PORTFOLIO_UPDATED, activity="Carteira virtual atualizada", cycle_id=state["cycle"],
                         payload={"cash": portfolio.cash, "equity": portfolio.cash + value,
                                  "positions": portfolio.positions, "protection": portfolio.protection})
        self.office.meeting_finished(state["cycle"], f"Decisão {decision.action} ({outcome})", meeting_id=meeting["id"],
                                     decision=str(decision.action), duration_ms=meeting["duration_ms"],
                                     ai_cost_usd=meeting["ai_cost_usd"])
        if self.sombra is not None and (state.get("evento") or not self.por_evento):
            self.sombra.submeter(meeting, HIERARCHY)
        return {"reports": reports, "meeting": meeting}

    # ---- apoio ----
    def _portao(self, ctx, reports, sinal) -> tuple[bool, int | None]:
        """Fase 24-J: oportunidade de entrada = alta do TREND (episódio) ainda não avaliada no estado atual.

        Cada episódio é avaliado no máximo duas vezes: quando aparece e, se começou com objeções calculadas, na
        primeira hora em que todas se resolvem (antes, o ETH de 17/12 11:00 ficou sem análise). O estado fica no
        banco, não na memória: reiniciar o worker não cria oportunidade nova nem reavalia a mesma hora."""
        chave, vela = f"portao:{ctx.symbol}", ctx.candles[-1].open_time
        antes = self.store.get(chave) or {}
        if sinal is not Action.BUY:
            self.store.put(chave, {"trend": str(sinal) if sinal else None, "episodio": None, "avaliados": [], "vela": vela})
            return False, None
        if antes.get("trend") == str(Action.BUY) and antes.get("episodio") is not None:
            episodio, avaliados = antes["episodio"], set(antes.get("avaliados", []))
        elif antes:
            episodio, avaliados = vela, set()                   # virada observada nesta hora
        else:
            episodio, avaliados = inicio_da_alta(ctx.candles), set()   # sem registro: reconstrói dos candles
        favoravel = condicoes_favoraveis(reports)
        nova = not avaliados or (favoravel and "favoravel" not in avaliados)
        if nova and ctx.symbol not in ctx.portfolio.positions:
            avaliados |= {"inicial", "favoravel"} if favoravel else {"inicial"}
        self.store.put(chave, {"trend": str(Action.BUY), "episodio": episodio, "avaliados": sorted(avaliados),
                               "vela": vela, "favoravel": favoravel})
        return nova, episodio

    def office_cycle(self, cycle: str):
        """Liga os eventos de ordem ao ciclo em andamento (a corretora não conhece ciclos)."""
        local = self._cycle

        class Scope:
            def __enter__(self):
                local.id = cycle

            def __exit__(self, *exc):
                local.id = None
        return Scope()

    @property
    def current_cycle(self) -> str | None:
        return getattr(self._cycle, "id", None)

    def _tracked(self, name, ctx, cycle, work):
        """Anuncia o início só de quem vai trabalhar; o resultado é sempre anunciado."""
        idle = name in AI_AGENTS and not self.gateway.connected(name) and not (
            self.rules_fallback and name in ("CHALLENGER", "MAGNUS")
            or name == "ORACLE" and ctx.news or name == "PULSE" and ctx.social)
        origin = origin_of(name, ctx)
        if not idle:
            self.office.agent_started(name, cycle, f"{name} iniciou a análise de {ctx.symbol}", origin)
            if self.gateway.connected(name):
                model = self.gateway.model_for(name)
                self.office.agent_analyzing(name, cycle, f"Consultando {model}", origin, model=model)
            elif name not in ("EXECUTOR", "AUDITOR"):
                self.office.agent_analyzing(name, cycle, f"Calculando sobre {ctx.symbol}", origin)
        item = work()
        self.office.agent_finished(item, cycle, origin)
        return item

    def _safe(self, fn, ctx):
        name = fn.__name__.upper()
        try:
            return fn(ctx)
        except Exception as exc:  # um agente com defeito não derruba o ciclo
            self.store.log("agent_error", {"agent": name, "error": repr(exc)})
            return missing(ctx, name, f"falha: {type(exc).__name__}", "erro")

    def _ai(self, name: str, ctx, data: dict) -> AgentReport:
        if not self.gateway.connected(name):
            return missing(ctx, name, f"agente desconectado ({self.gateway.why_disconnected(name)})", "desconectado")
        try:
            answer = self.gateway.ask(name, self.agents[name].system_prompt, data)
        except Exception as exc:  # qualquer falha de IA vira relatório de erro, nunca derruba o ciclo
            self.store.log("agent_error", {"agent": name, "error": str(exc) if isinstance(exc, AIError) else repr(exc)})
            return missing(ctx, name, f"falha de IA: {exc}", "erro")
        return AgentReport(agent=name, summary=answer.summary, signal=answer.signal, mode="ia", model=answer._model,
                           reaproveitada=bool(getattr(answer, "_reaproveitada", False)),
                           objections=tuple(answer.objections),
                           uncertainties=tuple(answer.uncertainties), created_at=ctx.now)

    def _external(self, name, ctx, items, by_rules):
        if not self.gateway.connected(name):
            if items:
                return self._safe(by_rules, ctx)
            return missing(ctx, name, "agente desconectado: IA não configurada", "desconectado")
        if not items:
            return missing(ctx, name, "nenhuma fonte de dados integrada")
        return self._ai(name, ctx, {"symbol": ctx.symbol, "items": items})

    def _aprendizado(self, state, agora_ms: int) -> dict:
        """Calculado uma vez por reunião e reaproveitado pelos 4 conselheiros."""
        if "_aprendizado" not in state:
            state["_aprendizado"] = aprendizado.resumo_para_o_conselho(self.store, agora_ms, state["ctx"].symbol)
        return state["_aprendizado"]

    def _council(self, state, name):
        ctx = state["ctx"]
        if self.ia_so_oportunidade:
            pular = not state.get("oportunidade")
            motivo = "sem oportunidade de entrada (TREND sem nova alta) e sem posição com evento: IA não chamada (economia de custo)"
        else:
            pular = self.por_evento and not state.get("evento")
            motivo = "sem evento relevante nesta hora: IA não chamada (economia de custo)"
        if pular and self.gateway.connected(name):
            skip = missing(ctx, name, motivo, "sem_evento")
            self.office.agent_finished(skip, state["cycle"], origin_of(name, ctx))
            return {"reports": [*state["reports"], skip]}
        keys = ("agent", "status", "mode", "summary", "signal", "objections", "uncertainties")
        agora_ms = int(ctx.now.timestamp() * 1000)
        trend = next((r for r in state["reports"] if r.agent == "TREND" and r.status == "ok"), None)
        data = {"symbol": ctx.symbol, "has_position": ctx.symbol in ctx.portfolio.positions,
                "shared_memory": self.store.recall(SHARED_MEMORY, 3),
                # Fase 11: aprendizado com o passado, só com resultados já conhecidos neste instante.
                "acertos_e_erros_recentes": self.store.resultados_ate(ctx.symbol, agora_ms, 10),
                "situacoes_semelhantes": (self.store.semelhantes_ate(ctx.symbol, "TREND", str(trend.signal), agora_ms)
                                          if trend else None),
                # Fase 12: alertas da memória científica (deterioração, erros recorrentes, fontes, regime).
                "aprendizado": self._aprendizado(state, agora_ms),
                "reports": [{k: v for k, v in r.model_dump(mode="json").items() if k in keys}
                            for r in state["reports"] if r.agent in HIERARCHY[name]]}
        return {"reports": [*state["reports"],
                            self._tracked(name, ctx, state["cycle"], lambda: self._ai(name, ctx, data))]}


def bloqueantes(reports) -> tuple[str, ...]:
    """Objeções que travam entrada pelas regras: as dos agentes de cálculo (dados medidos), sem repetição."""
    return tuple(dict.fromkeys(o for r in reports if r.mode == "calculo" and r.status == "ok" for o in r.objections))


def condicoes_favoraveis(reports) -> bool:
    """TREND em alta e nenhuma objeção calculada (tendência longa, volume, integridade dos dados, carteira)."""
    trend = next((r for r in reports if r.agent == "TREND"), None)
    sentinel = next((r for r in reports if r.agent == "SENTINEL"), None)
    return (trend is not None and trend.status == "ok" and trend.signal is Action.BUY
            and sentinel is not None and sentinel.status == "ok" and not bloqueantes(reports))


def inicio_da_alta(candles, limite: int = 500) -> int:
    """open_time do primeiro candle da alta atual (SMA10 > SMA30), olhando no máximo `limite` candles para trás."""
    closes = [float(c.close) for c in candles]
    inicio = len(closes) - 1
    for i in range(len(closes) - 1, max(29, len(closes) - 1 - limite), -1):
        janela = closes[:i + 1]
        if sum(janela[-10:]) / 10 > sum(janela[-30:]) / 30:
            inicio = i
        else:
            break
    return candles[inicio].open_time


def _noticias_contexto(news) -> dict:
    itens = list(news or [])
    fontes = sorted({f for i in itens for f in (i.get("fontes") or [i.get("source")]) if f})
    return {"n": len(itens), "fontes": fontes,
            "oficiais": sum(1 for i in itens if str(i.get("confiabilidade", "")).startswith("oficial")),
            "corroboradas": sum(1 for i in itens if i.get("corroborada")),
            "titulos": [str(i.get("title", ""))[:160] for i in itens[:12]],
            "por_fonte": {f: {"itens": sum(1 for i in itens if f in (i.get("fontes") or [i.get("source")])),
                              "corroboradas": sum(1 for i in itens if f in (i.get("fontes") or []) and i.get("corroborada")),
                              "mais_nova_min": min((i.get("idade_min") for i in itens
                                                    if f in (i.get("fontes") or [i.get("source")])
                                                    and isinstance(i.get("idade_min"), (int, float))), default=None)}
                          for f in fontes}}
