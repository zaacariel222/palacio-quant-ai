"""API para o frontend (Lovable). OpenAPI em /docs. Nenhum endpoint opera dinheiro real."""
import json
import os
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field

from palacio.painel_operacional import agent_card, operational_health
from palacio import evaluation
from palacio.agents.registry import AI_AGENTS, find_agent
from palacio.ai.gateway import AgentAI, Budget
from palacio.api.compat import add_compat_routes
from palacio.api.live import add_live_routes
from palacio.api.testnet_rotas import add_testnet_routes
from palacio.auth import Auth, AuthError, Principal
from palacio.chat import QUESTIONS, answer
from palacio.data.binance import INTERVAL_MS, SYMBOLS
from palacio.quant.indicators import atr, ema, rsi, sma
from palacio.research import GRIDS, evaluate
from palacio.service import Service
from palacio.store import SHARED_MEMORY


class BacktestRequest(BaseModel):
    symbol: str = "BTCUSDT"
    interval: str = "1h"
    strategy: str = "sma_cross"


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class StopRequest(BaseModel):
    liquidate: bool = False


class PriceRequest(BaseModel):
    input_usd: float = Field(gt=0, le=1000)
    output_usd: float = Field(gt=0, le=1000)


class RateLimit:
    def __init__(self, calls: int, seconds: float = 60):
        self.calls, self.seconds = calls, seconds
        self._seen: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            seen = self._seen[key]
            while seen and now - seen[0] > self.seconds:
                seen.popleft()
            if len(seen) >= self.calls:
                raise HTTPException(429, "muitas solicitações; aguarde um minuto",
                                    headers={"retry-after": str(int(self.seconds))})
            seen.append(now)


def create_app(service: Service | None = None, token: str | None = None, start_worker: bool | None = None,
               auth: Auth | None = None) -> FastAPI:
    svc = service or Service()
    token = os.environ.get("PALACIO_API_TOKEN", "") if token is None else token
    auth = auth or Auth(svc.store, os.environ, token)
    if start_worker is None:
        start_worker = os.environ.get("PALACIO_WORKER", "1") == "1"

    @asynccontextmanager
    async def lifespan(app):
        svc.bus.start()
        if start_worker:
            threading.Thread(target=svc.run_forever, daemon=True).start()
        alive = threading.Event()

        def beat():
            while not alive.is_set():
                try:
                    svc.store.beat("api")
                except Exception:
                    pass  # o /health já denuncia o banco fora do ar
                alive.wait(20)
        threading.Thread(target=beat, daemon=True).start()
        yield
        alive.set()
        svc.stop()

    app = FastAPI(title="PALÁCIO QUANT AI", version="0.4.0", lifespan=lifespan,
                  description="Somente simulação. Nenhuma ordem real é enviada.")
    origins = [o.strip().rstrip("/") for o in os.environ.get("PALACIO_CORS_ORIGINS", "").split(",") if o.strip()]
    if "*" in origins:
        raise ValueError("PALACIO_CORS_ORIGINS não aceita *: liste os domínios autorizados")
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST", "PUT", "DELETE"],
                       allow_headers=["authorization", "content-type"], max_age=600)

    @app.exception_handler(AuthError)
    async def auth_failed(request: Request, exc: AuthError):
        return JSONResponse({"detail": exc.message, "code": exc.code}, exc.status)

    def user(authorization: str = Header("")) -> Principal:
        return auth.authenticate(authorization.removeprefix("Bearer ").strip())

    def need(role: str, mfa: bool = False):
        def check(principal: Principal = Depends(user)) -> Principal:
            auth.require(principal, role, mfa)
            return principal
        return check

    reader, operator = need("visualizador"), need("operador", mfa=True)

    def carteira(principal: Principal = Depends(user), conta: str | None = Query(None)):
        """Carteira de quem pede. ?conta=sistema mostra a carteira do conselho (só administrador, com 2FA)."""
        if conta == "sistema":
            auth.require(principal, "administrador", mfa=True)
            return None
        try:
            return svc.conta_de(principal.user_id)
        except PermissionError as exc:
            raise HTTPException(503, str(exc)) from exc
    admin, owner = need("administrador", mfa=True), need("proprietario", mfa=True)
    chat_limit, heavy_limit = RateLimit(20), RateLimit(10)
    api = APIRouter(prefix="/api", dependencies=[Depends(reader)])

    def known(symbol, interval):
        if symbol not in SYMBOLS or interval not in INTERVAL_MS:
            raise HTTPException(404, "símbolo ou intervalo não suportado")

    def agent_or_404(key: str):
        found = find_agent(svc.agents, key)
        if not found:
            raise HTTPException(404, "agente não encontrado")
        return found

    def agent_view(a, state):
        report = state["report"] or {}
        return {**state, "codename": a.codename, "tools": sorted(a.tools), "last_status": report.get("status"),
                "last_summary": report.get("summary"), "ai_status": None if state["ai_connected"]
                else svc.gateway.why_disconnected(a.codename)}

    # ---- sistema ----
    @app.get("/health")
    def health():
        state = svc.health(verify=False)
        return {k: state[k] for k in ("status", "mode", "real_money")}

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        """Formato Prometheus. Só números agregados; o proxy público bloqueia esta rota."""
        if os.environ.get("PALACIO_METRICS") != "1":
            raise HTTPException(404)
        wallet, usage = svc.wallet(), svc.gateway.usage()
        lines = [f'palacio_service_up{{service="{n}"}} {int(s["status"] == "ok")}' for n, s in svc.services().items()]
        lines += [f"palacio_equity_usdt {wallet['equity']}", f"palacio_drawdown_pct {wallet['drawdown_pct']}",
                  f"palacio_open_positions {len(wallet['open_positions'])}", f"palacio_fills_total {wallet['trades']}",
                  f"palacio_halted {int(wallet['halted'])}", f"palacio_ai_tokens_today {usage['tokens']}",
                  f"palacio_ai_cost_today_usd {usage['cost_usd']}", f"palacio_last_event_seq {svc.store.last_seq()}"]
        testnet = svc.store.services().get("testnet")
        if testnet:  # Fase 10: só agregados (nenhum dado de conta)
            try:
                t = json.loads(testnet["detail"])
                lines += [f"palacio_testnet_{k} {int(t.get(k, 0))}"
                          for k in ("contas", "automaticas", "paradas", "divergentes", "pendentes")]
            except ValueError:
                pass
        return PlainTextResponse("\n".join(lines) + "\n")

    @app.get("/painel", include_in_schema=False)
    def panel():
        return FileResponse(Path(__file__).with_name("painel.html"), headers={
            "content-security-policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                                       "connect-src 'self'; frame-ancestors 'none'", "cache-control": "no-store"})

    @api.get("/system/health")
    def system_health():
        return svc.health()

    @api.get("/system/services")
    def system_services():
        return svc.services()

    # ---- identidade e sessões ----
    @api.get("/auth/me")
    def me(principal: Principal = Depends(user)):
        return {"user_id": principal.user_id, "role": principal.role, "mfa": principal.mfa,
                "session_id": principal.session_id,
                "permissions": {"chat": True, "ai_chat": principal.can("operador"), "simulated_commands": principal.can("operador"),
                                "manage_ai": principal.can("administrador"), "manage_sessions": principal.can("administrador"),
                                "authorize_paid_ai": principal.can("proprietario")},
                "mfa_needed_for_commands": auth.require_mfa and not principal.mfa and principal.can("operador")}

    @api.get("/auth/sessions")
    def sessions(principal: Principal = Depends(user)):
        return auth.sessions(None if principal.can("administrador") else principal.user_id)

    @api.delete("/auth/sessions/{session_id}")
    def revoke(session_id: str, principal: Principal = Depends(user)):
        target = next((s for s in auth.sessions() if s["session_id"] == session_id), None)
        if not target or (target["user_id"] != principal.user_id and not principal.can("administrador")):
            raise HTTPException(404, "sessão não encontrada")
        if target["user_id"] != principal.user_id:
            auth.require(principal, "administrador", mfa=True)
            if target["role"] == "proprietario" and not principal.can("proprietario"):
                raise HTTPException(403, "só o proprietário encerra sessões do proprietário")
        auth.revoke(session_id, principal.user_id)
        return {"revoked": session_id}

    @api.post("/auth/logout")
    def logout(principal: Principal = Depends(user)):
        if principal.session_id:
            auth.revoke(principal.session_id, principal.user_id)
        return {"revoked": principal.session_id}

    # ---- escritório 3D e agentes ----
    @api.get("/office")
    def office():
        """Estado completo dos 24 funcionários + cursor para continuar pelo WebSocket sem perder eventos."""
        seq = svc.store.last_seq()  # lido antes: repetir um evento é inofensivo, perder não
        return {"seq": seq, "environment": "simulation", "agents": svc.office.snapshot()}

    @api.get("/office/events")
    def office_events(after: int = Query(0, ge=0), limit: int = Query(200, ge=1, le=1000)):
        return svc.store.office_events(after, limit)

    @api.get("/agents")
    def agents():
        return [agent_view(svc.agents[s["name"]], s) for s in svc.office.snapshot()]

    @api.get("/agents/{agent_id}")
    def agent(agent_id: str):
        found = agent_or_404(agent_id)
        return next(agent_view(found, s) for s in svc.office.snapshot() if s["name"] == found.codename)

    @api.get("/agents/{agent_id}/status")
    def agent_status(agent_id: str):
        return agent(agent_id)

    @api.get("/agents/{agent_id}/reports")
    def agent_reports(agent_id: str, limit: int = Query(20, ge=1, le=200)):
        name = agent_or_404(agent_id).codename
        return [{"meeting_id": m["id"], "symbol": m["symbol"], "at": m["at"], "decision": m["decision"]["action"], **r}
                for m in svc.store.events("meeting", limit) for r in m["reports"] if r["agent"] == name]

    @api.get("/agents/{agent_id}/history")
    def agent_history(agent_id: str, limit: int = Query(50, ge=1, le=200), principal: Principal = Depends(user)):
        """Conversa do próprio usuário com este agente."""
        found = agent_or_404(agent_id)
        return {"agent_id": found.agent_id, "messages": svc.store.conversation(principal.user_id, found.codename, limit),
                "suggested_questions": list(QUESTIONS)}

    @api.post("/agents/{agent_id}/chat")
    def chat(agent_id: str, request: ChatRequest, principal: Principal = Depends(user)):
        """Responde com dados do sistema. Não executa nem autoriza operações."""
        found = agent_or_404(agent_id)
        question = request.message.strip()
        if not question:
            raise HTTPException(422, "mensagem vazia")
        chat_limit.check(principal.user_id)
        # IA paga por conversa: mesma exigência dos demais comandos (operador com 2FA)
        allow_ai = principal.can("operador") and (principal.mfa or not auth.require_mfa)
        return answer(svc, found, principal.user_id, question, allow_ai=allow_ai)

    # ---- IA ----
    @api.get("/ai/config")
    def ai_config(principal: Principal = Depends(admin)):
        gateway = svc.gateway
        usage = gateway.usage()
        return {
            "budget": gateway.budget().model_dump(), "server_ceiling_usd": gateway.max_daily_usd,
            "effective_ceiling_usd": gateway.cost_ceiling, "usage": usage, "prices": gateway.prices,
            "providers": [{"name": p.name, "key_present": p.configured, "default_model": p.model or None}
                          for p in gateway.providers.values()],
            "agents": [{"agent_id": a.agent_id, "name": a.codename, "role": a.role, "uses_ai": a.codename in AI_AGENTS,
                        "connected": gateway.connected(a.codename), "model": gateway.model_for(a.codename),
                        "reason": None if gateway.connected(a.codename) else gateway.why_disconnected(a.codename),
                        "config": gateway.agent_config(a.codename).model_dump() if a.codename in AI_AGENTS else None,
                        "usage": usage["by_agent"].get(a.codename)}
                       for a in sorted(svc.agents.values(), key=lambda a: a.number)]}

    @api.get("/ai/admin")
    def ai_admin(principal: Principal = Depends(admin)):
        """Fase 12: situação da IA para o proprietário. Nada aqui gera cobrança."""
        from palacio.central import ai_assistente
        g = svc.gateway
        return {"provedores": [{"nome": p.name, "chave_presente": p.configured} for p in g.providers.values()],
                "travas": {"teto_diario_servidor_usd": g.max_daily_usd, "teto_mensal_servidor_usd": g.max_monthly_usd,
                           "orcamento_painel": g.budget().model_dump(), "teto_diario_efetivo_usd": g.cost_ceiling,
                           "teto_mensal_efetivo_usd": g.monthly_ceiling},
                "hoje": g.usage(), "mes": g.month_report(), "alertas": g.alerts(),
                "agentes": {a: {"conectado": g.connected(a), "modelo": g.model_for(a),
                                "modelos_configurados": [f"{p.name}:{m}" for p, m in g._targets(a)],
                                "motivo": None if g.connected(a) else g.why_disconnected(a)}
                            for a in ("SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS", "ORACLE", "PULSE")},
                **ai_assistente(svc)}

    @api.get("/relatorio-diario")
    def relatorio_diario(dia: str | None = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
                         principal: Principal = Depends(admin)):
        """Fase 12.2: relatório executivo do dia (UTC), só com dados gravados."""
        from datetime import date as _date
        from palacio.relatorio_diario import relatorio
        return relatorio(svc, _date.fromisoformat(dia) if dia else None)

    @api.get("/ai/historico")
    def ai_historico(limit: int = Query(100, ge=1, le=1000), principal: Principal = Depends(admin)):
        """Fase 12.1: cada chamada de IA (sem conteúdo): quando, agente, modelo, tokens, custo, latência e situação."""
        cols = ("at", "agent", "provider", "model", "tokens", "cost_usd", "latency_ms", "status")
        return [dict(zip(cols, r)) for r in svc.store.db.execute(
            "SELECT at, agent, provider, model, tokens, cost_usd, latency_ms, status FROM ai_calls ORDER BY id DESC LIMIT ?",
            (limit,))]

    @api.post("/ai/verificar")
    def ai_verificar(principal: Principal = Depends(owner)):
        """Testa chave e rede pela lista de modelos (gratuita). Não chama o modelo."""
        resultado = svc.gateway.check_provider("claude")
        svc.store.log("ai_verificacao", {**resultado, "por": principal.user_id})
        return resultado

    @api.put("/ai/agents/{agent_id}")
    def set_agent_ai(agent_id: str, config: AgentAI, principal: Principal = Depends(admin)):
        found = agent_or_404(agent_id)
        try:
            svc.gateway.configure(found.codename, config.model_dump(), principal.user_id)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        return {"agent_id": found.agent_id, "connected": svc.gateway.connected(found.codename),
                "reason": None if svc.gateway.connected(found.codename) else svc.gateway.why_disconnected(found.codename)}

    @api.put("/ai/budget")
    def set_budget(budget: Budget, principal: Principal = Depends(owner)):
        """Autoriza (ou revoga) chamadas pagas. O teto do servidor continua valendo."""
        svc.gateway.configure("budget", budget.model_dump(), principal.user_id)
        return {"budget": budget.model_dump(), "effective_ceiling_usd": svc.gateway.cost_ceiling}

    @api.put("/ai/prices/{model:path}")
    def set_price(model: str, price: PriceRequest, principal: Principal = Depends(owner)):
        prices = {**svc.store.get("ai_config", {}).get("prices", {}), model: [price.input_usd, price.output_usd]}
        svc.gateway.configure("prices", prices, principal.user_id)
        return {"model": model, "price": prices[model]}

    @api.get("/ai/performance")
    def ai_performance():
        return evaluation.scorecard(svc.store)

    @api.get("/costs")
    def costs():
        return {**svc.gateway.usage(), "limits": svc.gateway.limits, "effective_ceiling_usd": svc.gateway.cost_ceiling}

    # ---- carteira e mercado ----
    # Fase 06.4: cada conta vê só a própria carteira, ordens e histórico.
    @api.get("/portfolio")
    def portfolio(c=Depends(carteira)):
        return svc.portfolio(c)

    @api.get("/wallet")
    def wallet(c=Depends(carteira)):
        return svc.wallet(c)

    @api.get("/orders")
    def orders(limit: int = Query(100, ge=1, le=1000), c=Depends(carteira)):
        return (c.store if c else svc.store).orders(limit)

    @api.get("/history")
    def history(limit: int = Query(500, ge=1, le=5000), c=Depends(carteira)):
        return (c.store if c else svc.store).fills()[-limit:]

    @api.get("/evaluation/{window}")
    def evaluate_window(window: str):
        if window not in evaluation.WINDOWS:
            raise HTTPException(404, f"janela inválida; use {', '.join(evaluation.WINDOWS)}")
        return evaluation.window_report(svc.store, svc.cache, window, svc.symbols, svc.interval)

    @api.get("/market/{symbol}")
    def market(symbol: str, interval: str = "1h", limit: int = Query(200, ge=1, le=1000)):
        known(symbol, interval)
        return {"symbol": symbol, "interval": interval,
                "candles": [c.model_dump() for c in svc.cache.load(symbol, interval, limit)]}

    @api.get("/indicators/{symbol}")
    def indicators(symbol: str, interval: str = "1h"):
        known(symbol, interval)
        candles = svc.cache.load(symbol, interval, 500)
        closes = [c.close for c in candles]
        return {"symbol": symbol, "interval": interval,
                "as_of_open_time": candles[-1].open_time if candles else None,
                "sma20": sma(closes, 20), "sma50": sma(closes, 50), "ema20": ema(closes, 20),
                "rsi14": rsi(closes), "atr14": atr([c.high for c in candles],
                                                   [c.low for c in candles], closes)}

    @api.get("/decisions")
    def decisions(limit: int = Query(50, ge=1, le=500)):
        return [{**m["decision"], "risk_approved": m["risk_approved"],
                 "risk_reasons": m["risk_reasons"]} for m in svc.store.events("meeting", limit)]

    @api.get("/aprendizado")
    def aprendizado_rota():
        """Fase 12: memória científica coletiva (só informação já conhecida agora)."""
        from palacio import aprendizado
        return aprendizado.diagnostico(svc.store, int(time.time() * 1000))

    @api.get("/decisions/{decision_id}/dossie")
    def decision_dossie(decision_id: str):
        """Fase 12: dossiê da decisão + resultado posterior (previsões resolvidas depois, juntadas na leitura)."""
        from palacio.orchestrator import dossie
        reuniao = next((m for m in svc.store.events("meeting", 2000) if m.get("id") == decision_id), None)
        if reuniao is None:
            raise HTTPException(404, "decisão não encontrada")
        base = reuniao.get("dossie") or dossie.montar(reuniao)   # reuniões antigas: montado na leitura
        cols = ("agent", "signal", "return_pct", "correct")
        prev = [dict(zip(cols, r)) for r in svc.store.db.execute(
            "SELECT agent, signal, return_pct, correct FROM predictions WHERE meeting_id=?", (decision_id,))]
        return {"decisao_id": decision_id, **base, "resultado_posterior": dossie.resultado_posterior(prev),
                "registrado_na_reuniao": "dossie" in reuniao}

    @api.get("/meetings")
    def meetings(limit: int = Query(20, ge=1, le=200)):
        return svc.store.events("meeting", limit)

    @api.get("/strategies")
    def strategies():
        return [{"name": name, "parameter_grid": grid} for name, grid in GRIDS.items()]

    @api.post("/simulations/backtest")
    def backtest(request: BacktestRequest, principal: Principal = Depends(operator)):
        known(request.symbol, request.interval)
        heavy_limit.check(principal.user_id)
        candles = svc.cache.load(request.symbol, request.interval, 10_000)
        try:
            result = evaluate(candles, request.interval, request.strategy)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        svc.store.log("simulation", {"symbol": request.symbol, **result})
        return result

    @api.get("/simulations")
    def simulations(limit: int = Query(20, ge=1, le=100)):
        return svc.store.events("simulation", limit)

    @api.get("/performance")
    def performance(limit: int = Query(500, ge=1, le=5000), c=Depends(carteira)):
        """Curva de patrimônio da carteira de quem pede (Fase 09.4; antes era sempre a do sistema)."""
        return list(reversed((c.store if c else svc.store).events("equity", limit)))

    @api.get("/portfolio/returns")
    def portfolio_returns(c=Depends(carteira)):
        return svc.rentabilidade(c)

    # ---- risco e auditoria ----
    @api.get("/risk")
    def risk():
        return {"limits": svc.limits.model_dump(mode="json"), "halted": svc.store.get("halt", False),
                "liquidating": svc.store.get("liquidate", False),
                "carteiras_liquidando": svc.contas.liquidando() if svc.contas else 0,
                "trabalhador_ativo": svc.worker_alive()}

    @api.post("/risk/emergency-stop")
    def emergency_stop(request: StopRequest | None = None, principal: Principal = Depends(need("operador"))):
        """Bloqueia compras. Não exige 2FA de propósito: parar é sempre seguro. Retomar, só no servidor."""
        liquidate = bool(request and request.liquidate)
        if liquidate:
            auth.require(principal, "operador", mfa=True)
        result = svc.emergency_stop(principal.user_id, liquidate)
        return {**result, "carteiras_com_falha": len(result["carteiras_com_falha"])}

    @api.get("/audit")
    def audit(event: str = "meeting", limit: int = Query(50, ge=1, le=500), principal: Principal = Depends(admin)):
        return {"chain_ok": svc.store.verify_audit(), "events": svc.store.events(event, limit)}

    # ---- Fase 06.3: fontes, ficha do funcionário e painel operacional (dados rastreáveis) ----
    @api.get("/sources")
    def sources():
        return svc.source_monitor.status()

    # ---- Fases 18–19: diagnóstico, eficiência da IA, desempenho, oportunidades e ROI (somente leitura) ----
    @api.get("/desempenho-ia")
    def desempenho_ia(principal: Principal = Depends(admin)):
        from palacio import desempenho_ia as d
        return {"ia": d.auditoria_ia(svc), "financeiro": d.auditoria_financeira(svc),
                "oportunidades": d.resumo_oportunidades(svc), "roi": d.roi_ia(svc), "agentes": d.diagnostico_agentes(svc),
                "eficiencia": d.eficiencia_comparada(svc), "fontes": d.confiabilidade_fontes(svc),
                "noticias": d.impacto_noticias(svc), "memoria_quantitativos": d.memoria_quantitativos(svc)}

    # ---- Fase 17: relatório da manhã (gerado por cron na VPS; aqui só leitura do arquivo persistente) ----
    @api.get("/relatorio-manha")
    def relatorio_manha(dia: str | None = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"), principal: Principal = Depends(admin)):
        from palacio.relatorio_manha import pasta
        d = pasta()
        arqs = sorted(d.glob("*.json")) if d.exists() else []
        alvo = (d / f"{dia}.json") if dia else (arqs[-1] if arqs else None)
        if not alvo or not alvo.exists():
            raise HTTPException(404, "nenhum relatório da manhã gravado ainda (cron às 07:00 BRT)")
        return {**json.loads(alvo.read_text("utf-8")), "disponiveis": [a.stem for a in arqs][-30:]}

    # ---- Fase 16: Telegram (somente o proprietário, 2FA conferido pelo servidor em toda rota) ----
    class VinculoTelegram(BaseModel):
        codigo: str = Field(pattern=r"^\s*\d{6}\s*$")

    def _bot():
        from palacio.telegram_bot import Bot
        return Bot(svc, None)

    @api.get("/telegram")
    def telegram_situacao(principal: Principal = Depends(owner)):
        return _bot().situacao()

    @api.put("/telegram/vinculo")
    def telegram_vincular(body: VinculoTelegram, principal: Principal = Depends(owner)):
        try:
            return _bot().vincular(body.codigo, principal.user_id)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from None

    @api.delete("/telegram/vinculo")
    def telegram_desvincular(principal: Principal = Depends(owner)):
        return _bot().desvincular(principal.user_id)

    @api.post("/telegram/teste")
    def telegram_teste(principal: Principal = Depends(owner)):
        """Põe uma mensagem de teste na fila; o serviço do Telegram entrega (e tenta de novo se falhar)."""
        b = _bot()
        if b.chat is None:
            raise HTTPException(409, "nenhum chat vinculado")
        agora = datetime.now(timezone.utc)
        b.enfileirar(f"teste:{agora.isoformat()}", f"🔔 Teste de entrega pedido pelo painel em {agora:%d/%m %H:%M} UTC.")
        return b.situacao()

    # ---- Fase 15: notícias e dados macro que ORACLE e MACRO recebem (mesmas fontes, cache de 30 min) ----
    def _inteligencia() -> dict:
        if not svc.intelligence:
            raise HTTPException(503, "fontes públicas desligadas neste servidor (PALACIO_PUBLIC_SOURCES)")
        return svc.intelligence.gather(20.0)            # prazo total de 20 s; fonte lenta entra vazia e fica registrada

    @api.get("/news")
    def news():
        """Manchetes atuais (até 24 h), deduplicadas, com fonte, horário, idade, confiabilidade declarada e
        corroboração. Texto de terceiros: exibido como dado, nunca usado como instrução."""
        dados = _inteligencia()
        erros = {k: v for k, v in svc.intelligence.errors.items() if k.startswith(("rss:", "prazo:news", "falha:news"))}
        from palacio.data.intelligence import NEWS_FEEDS
        return {"noticias": dados.get("news") or [], "fontes": [n for n, _ in NEWS_FEEDS], "fontes_com_falha": erros,
                "janela_horas": 24, "agente": "ORACLE"}

    @api.get("/macro")
    def macro():
        dados = _inteligencia()
        erros = {k: v for k, v in svc.intelligence.errors.items() if not k.startswith("rss:")}
        return {"macro": dados.get("macro"), "onchain": dados.get("onchain"), "sentimento": dados.get("social") or [],
                "fontes_com_falha": erros, "agentes": ["MACRO", "LEVIATHAN", "PULSE"]}

    @api.get("/agents/{agent_id}/card")
    def agent_card_route(agent_id: str):
        return agent_card(svc, agent_or_404(agent_id).codename)

    @api.get("/central")
    def central_rota(principal: Principal = Depends(admin)):
        """Fase 12: Central do Proprietário (dados reais do servidor; nada gera cobrança)."""
        from palacio.central import central
        return central(svc)

    @api.get("/operations/health")
    def operations_health(principal: Principal = Depends(admin)):
        return operational_health(svc)

    @api.get("/memory/{agent_id}")
    def memory(agent_id: str, limit: int = Query(20, ge=1, le=200)):
        name = SHARED_MEMORY if agent_id.lower() == "coletiva" else agent_or_404(agent_id).codename
        return {"agent": agent_id, "entries": svc.store.recall(name, limit)}

    app.include_router(api)
    add_testnet_routes(app, svc, auth, user, reader)
    add_compat_routes(app, svc, reader, operator, carteira)
    add_live_routes(app, svc, auth, origins)
    from palacio.api.competencia import add_competencia_routes
    add_competencia_routes(app, admin, svc)
    return app

