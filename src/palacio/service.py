"""Serviço contínuo: coleta → 24 agentes → risco → simulação, com estado persistente.

Um único processo escreve a carteira (concessão `carteira` no banco). A vigilância de stop-loss e
take profit roda em thread própria, para não esperar análises demoradas.
"""
import json
import logging
import os
import threading
import time
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from palacio.agents.registry import load_agents
from palacio.ai.gateway import Gateway
from palacio.data.binance import INTERVAL_MS, SYMBOLS, BinanceClient, CandleCache, sync
from palacio.data.fontes import SourceMonitor
from palacio.data.intelligence import Intelligence, fetch
from palacio.data.stream import MarketStream
from palacio.db import Database, Lease
from palacio.evaluation import record_signals, resolve_signals
from palacio.events import EventType, LocalBus, Office, RedisBus
from palacio.orchestrator.analysts import Context
from palacio.orchestrator.pipeline import Pipeline
from palacio.quant.indicators import atr
from palacio.risk.engine import RiskEngine
from palacio.risk.limits import load_limits
from palacio.contas import Contas
from palacio.schemas import Action, Decision, Quote, utcnow
from palacio.simulation.broker import EXIT_LABELS, SimulatedBroker
from palacio.store import Store

log = logging.getLogger("palacio")

MAX_CLOCK_SKEW = 10.0
MAX_CANDLE_JUMP = 0.25
BEAT_LIMIT = 90  # segundos sem sinal de vida até o serviço ser considerado parado


class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {"at": utcnow().isoformat(), "level": record.levelname, "message": record.getMessage()}
        if record.exc_info:
            entry["error"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


class Service:
    def __init__(self, env=None, client: BinanceClient | None = None, intelligence: Intelligence | None = None):
        env = os.environ if env is None else env
        config = Path(env.get("PALACIO_CONFIG", "config"))
        self.interval = env.get("PALACIO_INTERVAL", "1h")
        self.symbols = [s for s in env.get("PALACIO_SYMBOLS", "BTCUSDT,ETHUSDT").split(",") if s]
        self.cycle_seconds = max(10, int(env.get("PALACIO_CYCLE_SECONDS", "60")))
        self.monitor_seconds = max(1, int(env.get("PALACIO_MONITOR_SECONDS", "5")))
        if self.interval not in INTERVAL_MS or not set(self.symbols) <= set(SYMBOLS):
            raise ValueError("PALACIO_INTERVAL ou PALACIO_SYMBOLS inválido")

        url = env.get("DATABASE_URL", "")
        data = None
        if url:
            database = Database(url)
            self.store, self.cache = Store(database), CandleCache(database)
        else:
            data = Path(env.get("PALACIO_DATA", "data"))
            data.mkdir(parents=True, exist_ok=True)
            self.store, self.cache = Store(data / "palacio.db"), CandleCache(str(data / "market.db"))
        redis_url = env.get("REDIS_URL", "")
        self.bus = RedisBus(redis_url) if redis_url else LocalBus()

        self.client = client or BinanceClient()
        self.limits = load_limits(config / "risk_limits.yaml")
        self.agents = load_agents(config)
        self.gateway = Gateway(config / "models.yaml", self.store,
                               max_daily_usd=float(env.get("PALACIO_AI_MAX_DAILY_USD") or 0),
                               max_monthly_usd=float(env.get("PALACIO_AI_MAX_MONTHLY_USD") or 0))
        # 2 candles + 5 min sem execução: o estado gravado do agente é antigo, não atual
        self.office = Office(self.store, self.agents, self.gateway, self.bus,
                             stale_after_s=2 * INTERVAL_MS[self.interval] / 1000 + 300)
        self.owner = uuid4().hex
        self.lease = Lease(self.store.db, "carteira", self.owner)
        self._lease_lock, self._lease_users = threading.Lock(), 0
        self.broker = SimulatedBroker(RiskEngine(self.limits), Decimal(env.get("PALACIO_CAPITAL", "10000")),
                                      store=self.store, guard=self._may_write, on_order=self._on_order)
        # Fase 06.4: carteira virtual por conta. Cada conta tem um arquivo SQLite próprio. Com PostgreSQL como banco
        # principal, o diretório vem de PALACIO_CONTAS_DIR (volume compartilhado por API e trabalhador); sem ele, a
        # carteira por conta fica indisponível e as rotas recusam contas de pessoas (falha fechada).
        contas_dir = Path(env["PALACIO_CONTAS_DIR"]) if env.get("PALACIO_CONTAS_DIR") else (data / "contas" if data else None)
        self.contas = (Contas(contas_dir, self.limits, Decimal(env.get("PALACIO_CAPITAL", "10000")), self._may_write)
                       if contas_dir is not None else None)
        # Fase 10: Binance Spot TESTNET por conta (capital de teste). Indisponível sem a chave mestra do cofre.
        self.testnet = None
        if contas_dir is not None:
            from palacio.exchange.contas_testnet import ContasTestnet
            self.testnet = ContasTestnet.do_ambiente(contas_dir / "testnet", self.limits, env,
                                                     parada_global=lambda: bool(self.store.get("halt", False)))
        self.testnet_reconciliar_s = min(80, max(15, int(env.get("PALACIO_TESTNET_RECONCILIAR_S") or 60)))
        self.pipeline = Pipeline(self.agents, self.gateway, self.broker, self.store,
                                 env.get("PALACIO_RULES_FALLBACK") == "1", self.office,
                                 agent_timeout_s=float(env.get("PALACIO_AGENT_TIMEOUT_S") or 30),
                                 por_evento=env.get("PALACIO_IA_POR_EVENTO", "1") == "1",
                                 saida_por_regra=env.get("PALACIO_SAIDA_POR_REGRA", "1") == "1",
                                 sombra=self._sombra(env, config),
                                 ia_so_oportunidade=env.get("PALACIO_IA_SO_OPORTUNIDADE", "0") == "1")
        self.sources_deadline_s = float(env.get("PALACIO_SOURCES_DEADLINE_S") or 20)
        self.graph, self.orchestrator = None, "sequencial"
        try:
            from palacio.orchestrator.graph import build_graph
            self.graph, self.orchestrator = build_graph(self.pipeline), "langgraph"
        except ImportError:
            pass

        # Toda consulta às fontes públicas passa pelo monitor (latência, sucesso, SHA-256 da resposta).
        self.source_monitor = SourceMonitor(fetch, self.store)
        self.intelligence = intelligence or (Intelligence(self.source_monitor.get)
                                             if env.get("PALACIO_PUBLIC_SOURCES") == "1" else None)
        self._wake = threading.Event()
        self.stream = (MarketStream(self.symbols, self.interval, lambda symbol: self._wake.set())
                       if env.get("PALACIO_STREAM") == "1" else None)
        self.clock_skew: float | None = None
        self.lock = threading.Lock()
        self.errors: dict[str, str] = {}
        self._stop = threading.Event()
        self.monitor_progress = time.monotonic()
        self.recuperador = None  # anexado de fora (experimental), nunca criado aqui
        self.last_progress = time.monotonic()
        self._protect_error = ""
        self._ilegiveis: set[str] = set()

    # ---- escritor único ----

    def _sombra(self, env, config):
        """Fase 09: conselho em modo sombra com modelo local gratuito (só registro; nunca decide)."""
        url, modelo = env.get("PALACIO_SOMBRA_URL", ""), env.get("PALACIO_SOMBRA_MODELO", "")
        if not (url and modelo) or env.get("PALACIO_WORKER", "1") != "1" and env.get("PALACIO_SOMBRA_FORCAR") != "1":
            return None
        from palacio.orchestrator.sombra import Sombra
        banco = Path(env.get("PALACIO_SOMBRA_DB") or "data/sombra.db")
        banco.parent.mkdir(parents=True, exist_ok=True)
        return Sombra(self.agents, config / "models.yaml", url, modelo, banco, self.store,
                      timeout_s=int(env.get("PALACIO_SOMBRA_TIMEOUT_S") or 240))
    def _may_write(self) -> bool:
        # Fora de um período de escrita (ex.: testes e montagem inicial) não há concorrência a checar.
        return self._lease_users == 0 or self.lease.held()

    @contextmanager
    def writer(self):
        """Entrega True se este processo pode operar a carteira agora."""
        with self._lease_lock:
            mine, changed = self.lease.acquire()
            if mine:
                if changed:
                    self.broker.reload()  # outro processo pode ter operado antes
                    if self.contas:
                        self.contas.recarregar()
                    self.office.recover()
                self._lease_users += 1
        try:
            yield mine
        finally:
            if mine:
                with self._lease_lock:
                    self._lease_users -= 1
                    if self._lease_users == 0:
                        self.lease.release()

    def _renew_lease(self) -> None:
        while not self._stop.wait(Lease.TTL / 3):
            try:
                if not self.lease.acquire()[0]:
                    log.error("a carteira passou para outro processo; encerrando este")
                    self.stop()
            except Exception:
                log.exception("falha ao renovar a concessão da carteira")

    # ---- dados ----
    def _candles(self, symbol, now):
        now_ms, step = int(now.timestamp() * 1000), INTERVAL_MS[self.interval]
        sync(self.client, self.cache, symbol, self.interval, now_ms - 300 * step, now_ms)
        candles = self.cache.load(symbol, self.interval, 300)
        if not candles or now_ms - candles[-1].open_time > 2 * step + 60_000:
            raise RuntimeError("candles atrasados")
        previous = candles[-2].close if len(candles) > 1 else candles[-1].close
        if abs(candles[-1].close / previous - 1) > MAX_CANDLE_JUMP:
            raise RuntimeError("salto anormal no último candle: dado sob suspeita")
        return candles

    def check_clock(self) -> None:
        self.clock_skew = round(self.client.clock_skew(), 3)

    def _price(self, symbol) -> tuple[Decimal, datetime, str]:
        if self.clock_skew is not None and abs(self.clock_skew) > MAX_CLOCK_SKEW:
            raise RuntimeError(f"relógio local difere {self.clock_skew}s da corretora")
        live = self.stream.tick(symbol) if self.stream else None
        if live:
            return Decimal(live[0]), live[1], "binance websocket"
        return Decimal(str(self.client.price(symbol))), utcnow(), self.client.base_url

    def _quote(self, symbol, candles=None) -> Quote:
        price, at, source = self._price(symbol)
        volatility = None
        if candles:
            closes = [c.close for c in candles]
            true_range = atr([c.high for c in candles], [c.low for c in candles], closes)
            if true_range is not None:
                volatility = Decimal(str(round(true_range / closes[-1] * 100, 4)))
        return Quote(symbol=symbol, price=price, volatility_pct=volatility, observed_at=at, source=source)

    def _held(self) -> list[str]:
        return list(self.broker.snapshot().positions)

    def _requote(self, symbol, candles):
        quotes = {symbol: self._quote(symbol, candles)}
        quotes |= {held: self._quote(held) for held in self._held() if held != symbol}
        return quotes, utcnow()

    def _save_marks(self, quotes) -> None:
        self.store.put("marks", {**self.store.get("marks", {}), **{s: str(q.price) for s, q in quotes.items()}})

    # ---- proteção entre ciclos ----
    def protect(self) -> list:
        """Reavalia as posições com preço atual e aciona stop-loss, take profit ou liquidação."""
        if self.contas:  # antes do retorno abaixo: uma conta pode ter posição quando o sistema não tem
            try:
                self.contas.proteger(self._quote)
            except Exception:  # nada nas contas pode impedir o stop-loss do sistema
                log.exception("falha na proteção das carteiras de conta")
            novas = self.contas.ilegiveis - self._ilegiveis
            if novas:  # o dono precisa saber: essa carteira está sem stop-loss
                self.office.emit(EventType.SYSTEM_HALTED, "SHIELD", status="blocked",
                                 activity="Carteira de conta ilegível: sem stop-loss nem liquidação",
                                 result=f"{len(novas)} carteira(s); verificar o arquivo e o backup")
            self._ilegiveis = set(self.contas.ilegiveis)
        held = self._held()
        if not held:
            if self.store.get("liquidate", False):
                self.store.put("liquidate", False)
            return []
        quotes, failures = {}, []
        for symbol in held:
            try:
                quotes[symbol] = self._quote(symbol)
            except Exception as exc:  # sem preço confiável não se opera às cegas; os demais seguem protegidos
                failures.append(f"{symbol}: {type(exc).__name__}: {exc}")
        problem = "; ".join(failures)
        if problem and problem != self._protect_error:
            log.error("posição sem proteção ativa: %s", problem)
            self.office.emit(EventType.SYSTEM_HALTED, "SHIELD", status="blocked",
                             activity="Proteção de posição sem cotação confiável", result=problem)
        self._protect_error = problem
        done = self.broker.protect(quotes, utcnow())
        left = self._held()
        if set(left) <= set(quotes):
            equity = self.broker.mark(quotes, utcnow())
            self._save_marks(quotes)
            if any(fill for _, _, fill in done):
                self.store.log("equity", {"at": utcnow().isoformat(), "equity": str(equity)})
                after = self.broker.snapshot()
                self.office.emit(EventType.PORTFOLIO_UPDATED, activity="Carteira virtual atualizada",
                                 payload={"cash": after.cash, "equity": equity, "positions": after.positions,
                                          "protection": after.protection})
        return done

    def _replicar(self, meeting, symbol, candles, quotes, now) -> None:
        """Replica a decisão do conselho nas carteiras de conta; o motor de risco de cada uma decide de novo."""
        testnet = self.testnet if self.testnet and self.testnet.disponivel else None
        if not (self.contas or testnet) or not meeting.get("decision"):
            return
        decision = Decision.model_validate(meeting["decision"])
        if decision.action not in (Action.BUY, Action.SELL, Action.CLOSE, Action.HALT):
            return
        if decision.action is Action.BUY and self.store.get("halt", False):
            return  # parada de emergência do sistema: nenhuma carteira de conta (nem a Testnet) compra
        try:
            quotes, now = self._requote(symbol, candles)
        except Exception:
            log.warning("sem cotação nova para replicar nas contas; usando a do ciclo")
        parado = lambda: self.store.get("halt", False)
        if decision.action is Action.BUY and parado():
            return  # a parada chegou durante a recotação
        p = self.broker.snapshot()
        equity = p.cash + sum(q * quotes[s].price for s, q in p.positions.items() if s in quotes)
        if self.contas:
            self.contas.replicar(decision, quotes, now, equity, parado)
        if testnet and not (decision.action is Action.BUY and parado()):  # mesma decisão; o motor de risco de cada conta da Testnet decide de novo
            try:
                for r in testnet.replicar(decision, quotes, now, equity, parado):
                    log.info("testnet: %s %s -> %s", r["acao"], r["symbol"], r["resultado"])
            except Exception:
                log.exception("falha ao replicar a decisão na Testnet")

    def _on_order(self, decision, result, fill, origin) -> None:
        """Eventos de risco e de ordem, gravados na mesma transação da execução."""
        cycle, order = self.pipeline.current_cycle, {
            "decision_id": decision.id, "symbol": decision.symbol, "action": str(decision.action),
            "quantity": str(decision.quantity), "price": str(decision.price), "origin": origin}
        kind = EventType.RISK_APPROVED if result.approved else EventType.RISK_REJECTED
        self.office.emit(kind, "GUARDIAN", cycle_id=cycle, status="ok" if result.approved else "blocked",
                         activity=f"Motor de risco {'aprovou' if result.approved else 'recusou'} {decision.action}",
                         result="; ".join(result.reasons) or "todas as verificações passaram", payload=order)
        if not fill:
            return
        order |= {"fill_price": str(fill.price), "fee": str(fill.fee), "realized_pnl": fill.realized_pnl}
        opening = fill.side == "BUY"
        self.office.emit(
            EventType.SIMULATION_ORDER_CREATED if opening else EventType.SIMULATION_ORDER_CLOSED,
            "EXECUTOR", cycle_id=cycle, result=decision.rationale, payload=order,
            activity=f"{'Compra' if opening else EXIT_LABELS.get(origin, 'Venda').capitalize()} simulada de {fill.symbol}")

    # ---- ciclo ----
    def _orchestrate(self, context) -> dict:
        if self.graph is None:
            return self.pipeline.run(context)
        return self.graph.invoke(self.pipeline.initial(context))["meeting"]

    def _peers(self, symbol) -> dict:
        return {other: {c.open_time: c.close for c in self.cache.load(other, self.interval, 300)}
                for other in self.symbols if other != symbol}

    def _book(self, symbol) -> dict | None:
        try:
            return self.client.depth(symbol)
        except Exception as exc:  # o FLOW declara falta de dados; o ciclo continua
            log.warning("livro de ofertas %s indisponível: %s", symbol, type(exc).__name__)
            return None

    def _analyse(self, symbol) -> dict | None:
        now = utcnow()
        candles = self._candles(symbol, now)
        key = f"last:{symbol}:{self.interval}"
        if self.store.get(key) == candles[-1].open_time:
            return None
        quotes, now = self._requote(symbol, candles)
        self.broker.sync_halt()
        # Marca antes: se o ciclo falhar no meio, o candle não é operado duas vezes.
        self.store.put(key, candles[-1].open_time)
        sources = self.intelligence.gather(self.sources_deadline_s) if self.intelligence else {}
        meeting = self._orchestrate(Context(
            symbol=symbol, interval=self.interval, candles=candles, quotes=quotes, source=self.client.base_url,
            now=now, portfolio=self.broker.snapshot(), limits=self.limits, peers=self._peers(symbol),
            book=self._book(symbol), news=sources.get("news") or [],
            social=sources.get("social") or [], onchain=sources.get("onchain"),
            macro=sources.get("macro"), refresh=lambda: self._requote(symbol, candles)))
        if meeting.get("reports"):
            record_signals(self.store, meeting, candles, self.interval)
        self._replicar(meeting, symbol, candles, quotes, now)
        portfolio = self.broker.snapshot()
        if set(portfolio.positions) <= set(quotes):
            equity = portfolio.cash + sum(q * quotes[s].price for s, q in portfolio.positions.items())
            self.store.log("equity", {"at": utcnow().isoformat(), "equity": str(equity)})
        self._save_marks(quotes)
        log.info("%s: %s", symbol, meeting["decision"]["action"])
        return meeting

    def run_once(self) -> list[dict]:
        """Uma análise por símbolo a cada NOVO candle fechado (não repete decisões)."""
        meetings = []
        with self.lock, self.writer() as mine:
            if not mine:
                log.info("outro processo opera a carteira; nada a fazer")
                return []
            try:
                self.protect()
            except Exception:
                log.exception("falha na proteção das posições")
            for symbol in self.symbols:
                self.last_progress = time.monotonic()
                try:
                    meeting = self._analyse(symbol)
                    if meeting:
                        meetings.append(meeting)
                    self.errors.pop(symbol, None)
                except Exception as exc:  # isola a falha de um símbolo e tenta no próximo ciclo
                    message = f"{type(exc).__name__}: {exc}"
                    if self.errors.get(symbol) != message:
                        self.store.log("cycle_error", {"at": utcnow().isoformat(), "symbol": symbol, "error": message})
                        self.office.emit(EventType.SYSTEM_HALTED, "SENTINEL", status="blocked", result=message,
                                         activity=f"Análise de {symbol} suspensa: dados ou serviço indisponíveis",
                                         payload={"symbol": symbol, "scope": "analysis"})
                    self.errors[symbol] = message
                    # Fase 10: uma linha por ativo e hora em que o ciclo falhou, para a exportação de sinais registrar
                    # indisponibilidade (em vez de a hora simplesmente sumir). Repetições na mesma hora não gravam.
                    hora = utcnow().replace(minute=0, second=0, microsecond=0).isoformat()
                    if self.store.get(f"falha_hora:{symbol}") != hora:
                        self.store.log("cycle_failed_hour", {"at": hora, "symbol": symbol, "interval": self.interval,
                                                             "error": message[:300]})
                        self.store.put(f"falha_hora:{symbol}", hora)
                    log.error("%s: %s", symbol, message)
                    self.office.recover()
            resolve_signals(self.store, self.cache)
            if meetings:
                self._patrimonio_contas()
            self.store.put("worker_errors", self.errors)
            self.store.put("last_cycle", utcnow().isoformat())
        return meetings

    # ---- execução contínua ----
    def vigiar_testnet(self, reconciliar: bool) -> dict | None:
        """Fase 10: proteção, perda diária e (periodicamente) reconciliação das contas da Testnet."""
        if not (self.testnet and self.testnet.disponivel):
            return None
        self.testnet.vigiar()
        if not reconciliar:
            return None
        r = self.testnet.reconciliar_todas()
        self.store.beat("testnet", "error" if r["divergentes"] or r.get("ilegiveis") or r.get("protecoes_falhando") else "ok",
                        json.dumps(r))
        return r

    def progresso(self) -> dict[str, float]:
        return {"ciclo": self.last_progress, "vigilancia": self.monitor_progress}

    def recriar_fluxo(self) -> None:
        antigo = self.stream
        if antigo:
            antigo.stop()
            self.stream = type(antigo)(self.symbols, self.interval, antigo._on_close, url=antigo.url)
            self.stream.start()

    def conciliar_ao_assumir(self) -> None:
        """Antes de retomar: carteira simulada x execuções e contas de teste x corretora. Nada é enviado aqui."""
        try:
            problema = self.broker.reconcile()
            if problema:
                log.error("conciliação ao assumir: %s", problema)
                self.store.put("halt", True)
        except Exception:
            log.exception("falha na conciliação da carteira simulada")
        try:
            if self.testnet and self.testnet.disponivel:
                self.testnet.reconciliar_todas()
        except Exception:
            log.exception("falha na conciliação da Testnet ao assumir")

    def _monitor(self) -> None:
        last_clock, last_reconcile = 0.0, 0.0
        while not self._stop.is_set():
            self.monitor_progress = time.monotonic()
            try:
                if time.monotonic() - last_clock > 600 or self.clock_skew is None:
                    last_clock = time.monotonic()
                    self.check_clock()
            except Exception as exc:
                log.warning("não foi possível conferir o relógio: %s", exc)
            try:
                self.protect()
                problema = self._protect_error or (
                    f"{len(self._ilegiveis)} carteira(s) de conta ilegível(is)" if self._ilegiveis else "")
                self.store.beat("monitor", "error" if problema else "ok", problema)
                if self.stream:
                    self.store.beat("stream", "ok" if self.stream.healthy else "error",
                                    self.stream.last_error or f"reconexões: {self.stream.reconnects}")
            except Exception:
                log.exception("falha na vigilância das posições")
            try:
                due = time.monotonic() - last_reconcile > self.testnet_reconciliar_s
                if due:
                    last_reconcile = time.monotonic()
                self.vigiar_testnet(due)
            except Exception:
                log.exception("falha na vigilância da Testnet")
            try:
                if self.recuperador:
                    self.recuperador.passo()
            except Exception:
                log.exception("falha na autorrecuperação experimental")
            self._stop.wait(self.monitor_seconds)

    def run_forever(self) -> None:
        """Trabalhador. Espera a concessão da carteira e a mantém enquanto viver."""
        while not self._stop.is_set():
            with self.writer() as mine:
                if not mine:
                    self.last_progress = self.monitor_progress = time.monotonic()
                    self._stop.wait(5)
                    continue
                threading.Thread(target=self._renew_lease, daemon=True, name="concessao").start()
                if self.stream:
                    self.stream.start()
                self.conciliar_ao_assumir()
                self.last_progress = self.monitor_progress = time.monotonic()
                monitor = threading.Thread(target=self._monitor, daemon=True, name="vigilancia")
                monitor.start()
                try:
                    self._loop()
                finally:
                    self.stop()
                    monitor.join(timeout=20)

    def _loop(self) -> None:
        failures, pruned = 0, 0.0
        while not self._stop.is_set():
            self.last_progress = time.monotonic()
            try:
                self.run_once()
                failures = failures + 1 if len(self.errors) == len(self.symbols) else 0
                self.store.beat("worker", "error" if self.errors else "ok", json.dumps(self.errors, ensure_ascii=False))
                if time.monotonic() - pruned > 86_400:
                    pruned = time.monotonic()
                    self.store.prune_events()
            except Exception:
                failures += 1
                log.exception("falha no ciclo")
            self._idle(min(self.cycle_seconds * 2 ** min(failures, 4), 900))

    def _idle(self, seconds: float) -> None:
        """Dorme até o próximo ciclo; acorda com candle fechado, pedido da API ou parada."""
        end = time.monotonic() + seconds
        while not self._stop.is_set() and time.monotonic() < end:
            self.last_progress = time.monotonic()
            try:
                self.store.beat("worker", "error" if self.errors else "ok", json.dumps(self.errors, ensure_ascii=False))
                if self.store.get("cycle_request"):
                    self.store.put("cycle_request", None)
                    return
            except Exception as exc:
                log.warning("banco indisponível: %s", type(exc).__name__)
            if self._wake.wait(1.0):
                self._wake.clear()
                self._stop.wait(2)  # dá tempo de o candle fechado aparecer no REST
                return

    def request_cycle(self, timeout: float = 60.0) -> None:
        """Roda aqui se a carteira estiver livre; senão pede ao trabalhador e espera terminar."""
        with self.writer() as mine:
            if mine:
                self.run_once()
                return
        before = self.store.get("last_cycle")
        self.store.put("cycle_request", utcnow().isoformat())
        end = time.monotonic() + timeout
        while time.monotonic() < end and self.store.get("last_cycle") == before:
            time.sleep(0.5)

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        if self.stream:
            self.stream.stop()
        self.bus.stop()

    # ---- comandos ----
    def emergency_stop(self, by: str = "servidor", liquidate: bool = False) -> dict:
        """Bloqueia compras já. Com `liquidate`, o trabalhador encerra as posições simuladas."""
        with self.store.db.transaction():
            self.store.db.serialize()  # mesma ordem de travas do `resume` (PostgreSQL)
            self.store.put("halt", True)
            if liquidate:
                self.store.put("liquidate", True)
            self.store.log("emergency_stop", {"at": utcnow().isoformat(), "by": by, "liquidate": liquidate})
            self.office.emit(EventType.SYSTEM_HALTED, "SENTINEL", status="blocked",
                             activity="Parada de emergência acionada",
                             result="compras bloqueadas" + ("; posições serão encerradas" if liquidate else ""),
                             payload={"scope": "trading", "liquidate": liquidate})
        falhas: list[str] = []
        if self.contas:
            try:
                if liquidate:
                    falhas = self.contas.pedir_liquidacao()
                else:
                    self.contas.todas()
                    falhas = sorted(self.contas.ilegiveis)
            except Exception:  # a parada do sistema já está gravada; a falha é informada, não escondida
                log.exception("falha ao alcançar as carteiras de conta na parada")
                falhas = ["todas"]
        # Fatos para quem parou: liquidação pendente (inclusive pedida por outro operador), o que ficou de fora e se há
        # trabalhador vivo para executar as saídas. A Testnet tem parada e liquidação próprias, por conta.
        return {"halted": bool(self.store.get("halt", False)),
                "liquidating": liquidate or bool(self.store.get("liquidate", False)),
                "carteiras_com_falha": falhas, "trabalhador_ativo": self.worker_alive(), "testnet_liquidada": False}

    def worker_alive(self) -> bool:
        item = self.store.services().get("worker")
        return bool(item) and (utcnow() - datetime.fromisoformat(item["at"])).total_seconds() < BEAT_LIMIT

    def resume(self) -> dict:
        antes, liquidacoes = self.store.get("halt_seq", 0), self.store.get("liquidate_seq", 0)
        problem = self.broker.reconcile()
        if problem:
            raise RuntimeError(f"não é possível retomar: {problem}")
        ligadas = self.contas.paradas_atuais() if self.contas else []
        paradas = self.contas.retomar() if self.contas else {}  # antes: a parada do sistema ainda as cobre
        with self.store.db.transaction():
            self.store.db.serialize()
            if self.store.get("halt_seq", 0) != antes:
                for conta, chave_ in ligadas:
                    conta.store.put(chave_, True)
                if self.contas and self.store.get("liquidate_seq", 0) != liquidacoes:
                    self.contas.pedir_liquidacao()
                raise RuntimeError("chegou uma nova parada enquanto conferia; nada foi retomado")
            self.store.put("liquidate", False)
            self.store.put("halt", False)
        self.store.log("resume", {"at": utcnow().isoformat(), "carteiras_paradas": len(paradas)})
        return {"halted": False, "carteiras_paradas": paradas}

    # ---- leitura (qualquer processo) ----
    def portfolio(self, conta=None) -> dict:
        store, broker = (conta.store, conta.broker) if conta else (self.store, self.broker)
        saved = store.get("broker")
        current = saved["portfolio"] if saved else json.loads(
            json.dumps(asdict(broker.snapshot()), default=str))
        halted = store.get("halt", False) or self.store.get("halt", False)  # a parada do sistema vale para as contas
        return {**current, "mode": "simulacao", "halted": bool(halted)}

    def _patrimonio_contas(self) -> None:
        """Fase 09.4: curva de patrimônio de CADA conta (antes só a carteira do sistema tinha), uma vez por ciclo."""
        if not self.contas:
            return
        at = utcnow().isoformat()
        for conta in self.contas.todas():
            try:
                w = self.wallet(conta)
                conta.store.log("equity", {"at": at, "equity": str(w["equity"]), "cash": str(w["cash"]),
                                           "fees": str(w["fees_paid"])})
            except Exception:
                log.exception("falha ao registrar o patrimônio de uma conta")

    def rentabilidade(self, conta=None, now=None) -> dict:
        """Retorno acumulado, do dia, de 7 e de 30 dias a partir da curva gravada. Sem ponto antes do início do
        período, o valor é nulo (nunca estimado)."""
        store = conta.store if conta else self.store
        now = now or utcnow()
        w = self.wallet(conta)
        atual, inicial = float(w["equity"]), float(w["initial_balance"])
        pontos = [(datetime.fromisoformat(e["at"]), float(e["equity"])) for e in reversed(store.events("equity", 5000))]

        def desde(limite):
            antes = [v for t, v in pontos if t <= limite]
            return None if not antes else round((atual / antes[-1] - 1) * 100, 4)
        inicio_dia = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return {"patrimonio": atual, "inicial": inicial,
                "acumulada_pct": round((atual / inicial - 1) * 100, 4) if inicial else None,
                "dia_pct": desde(inicio_dia), "semana_pct": desde(now - timedelta(days=7)),
                "mes_pct": desde(now - timedelta(days=30)),
                "pontos_na_curva": len(pontos), "primeiro_ponto": pontos[0][0].isoformat() if pontos else None,
                "taxas_pagas": w["fees_paid"], "derrapagem_paga": w["slippage_paid"], "custo_ia_usd": w["ai_cost_usd"],
                "carteira": w["carteira"],
                "nota": "período sem ponto anterior na curva fica nulo; a curva por conta é gravada desde a Fase 09.4"}

    def wallet(self, conta=None) -> dict:
        store = conta.store if conta else self.store
        p, marks = self.portfolio(conta), self.store.get("marks", {})   # cotações são de mercado (comuns)
        positions, initial = [], float(store.get("initial_cash", "0"))
        for s, q in p["positions"].items():
            cost, price = float(p["avg_cost"][s]), float(marks.get(s, p["avg_cost"][s]))
            levels = p.get("protection", {}).get(s, {})
            positions.append({"symbol": s, "quantity": float(q), "entry_price": cost, "current_price": price,
                              "market_value": float(q) * price, "unrealized_pnl": float(q) * (price - cost),
                              "stop_loss": float(levels["stop"]) if levels else None,
                              "take_profit": float(levels["take"]) if levels else None})
        fills = store.fills()
        equity = float(p["cash"]) + sum(x["market_value"] for x in positions)
        start, peak = float(p["day_start_equity"]), max(float(p["peak_equity"]), equity)
        return {"initial_balance": initial, "cash": float(p["cash"]), "equity": equity,
                "committed_capital": sum(x["market_value"] for x in positions),
                "realized_pnl": sum(float(f["realized_pnl"] or 0) for f in fills),
                "unrealized_pnl": sum(x["unrealized_pnl"] for x in positions),
                "total_pnl": equity - initial, "total_pnl_pct": (equity / initial - 1) * 100 if initial else 0.0,
                "daily_pnl": equity - start if start else 0.0,
                "fees_paid": sum(float(f["fee"]) for f in fills),
                "slippage_paid": sum(float(f["slippage"]) for f in fills),
                "ai_cost_usd": float(self.store.db.execute("SELECT COALESCE(SUM(cost_usd),0) FROM ai_calls")[0][0]),
                "drawdown_pct": (peak - equity) / peak * 100 if peak else 0.0, "trades": len(fills),
                "ai_cost_scope": "sistema",  # as contas não geram chamadas próprias: o custo é o total do sistema
                "open_positions": positions, "halted": p["halted"], "mode": "simulacao",
                "carteira": "conta" if conta else "sistema"}

    def conta_de(self, user_id: str):
        """Carteira da pessoa. Token de serviço e leitura anônima local veem a carteira do sistema (None).
        Sem carteira por conta disponível (PostgreSQL), recusa: nunca mostra a carteira de todos a uma pessoa."""
        if user_id in ("servico", "anonimo"):
            return None
        if not self.contas:
            raise PermissionError("carteira por conta indisponível neste modo de banco; acesso de contas fechado")
        return self.contas.de(user_id)

    def services(self) -> dict:
        """Sinais de vida gravados por cada componente; silêncio conta como parado."""
        result = {}
        for name, item in self.store.services().items():
            age = (utcnow() - datetime.fromisoformat(item["at"])).total_seconds()
            result[name] = {**item, "age_seconds": round(age, 1), "status": item["status"] if age < BEAT_LIMIT else "down"}
        result["database"] = {"status": "ok", "detail": "postgresql" if self.store.db.postgres else "sqlite",
                              "latency_ms": self.store.ping()}
        alive = self.bus.ping()
        result["redis"] = {"status": "disabled" if alive is None else "ok" if alive else "error"}
        return result

    def health(self, verify: bool = True) -> dict:
        errors, last = self.store.get("worker_errors", {}), self.store.get("last_cycle")
        services = self.services()
        broken = errors or any(s["status"] in ("error", "down") for s in services.values())
        return {"status": "degraded" if broken else "starting" if last is None else "ok",
                "mode": "simulacao", "real_money": False, "last_cycle": last, "errors": errors,
                "services": services, "clock_skew_seconds": self.clock_skew,
                "audit_ok": self.store.verify_audit() if verify else None, "orchestrator": self.orchestrator,
                "halted": self.store.get("halt", False)}

