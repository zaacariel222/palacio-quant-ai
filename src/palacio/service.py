"""Serviço contínuo: coleta → 24 agentes → risco → simulação, com estado persistente."""
import json
import logging
import os
import threading
from dataclasses import asdict
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from palacio.agents.registry import load_agents
from palacio.ai.gateway import Gateway
from palacio.data.binance import INTERVAL_MS, SYMBOLS, BinanceClient, CandleCache, sync
from palacio.orchestrator.analysts import Context
from palacio.orchestrator.pipeline import Pipeline
from palacio.quant.indicators import atr
from palacio.risk.engine import RiskEngine
from palacio.risk.limits import load_limits
from palacio.schemas import Quote, utcnow
from palacio.simulation.broker import SimulatedBroker
from palacio.store import Store

log = logging.getLogger("palacio")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({"at": utcnow().isoformat(), "level": record.levelname,
                           "message": record.getMessage()}, ensure_ascii=False)


class Service:
    def __init__(self, env=None, client: BinanceClient | None = None):
        env = os.environ if env is None else env
        config = Path(env.get("PALACIO_CONFIG", "config"))
        data = Path(env.get("PALACIO_DATA", "data"))
        data.mkdir(parents=True, exist_ok=True)
        self.interval = env.get("PALACIO_INTERVAL", "1h")
        self.symbols = [s for s in env.get("PALACIO_SYMBOLS", "BTCUSDT,ETHUSDT").split(",") if s]
        self.cycle_seconds = max(10, int(env.get("PALACIO_CYCLE_SECONDS", "60")))
        if self.interval not in INTERVAL_MS or not set(self.symbols) <= set(SYMBOLS):
            raise ValueError("PALACIO_INTERVAL ou PALACIO_SYMBOLS inválido")
        self.store = Store(data / "palacio.db")
        self.cache = CandleCache(str(data / "market.db"))
        self.client = client or BinanceClient()
        self.limits = load_limits(config / "risk_limits.yaml")
        self.broker = SimulatedBroker(RiskEngine(self.limits), Decimal(env.get("PALACIO_CAPITAL", "10000")),
                                      store=self.store)
        self.agents = load_agents(config)
        self.gateway = Gateway(config / "models.yaml", self.store)
        self.pipeline = Pipeline(self.agents, self.gateway, self.broker, self.store,
                                 env.get("PALACIO_RULES_FALLBACK") == "1")
        self.graph, self.orchestrator = None, "sequencial"
        try:
            from palacio.orchestrator.graph import build_graph
            self.graph, self.orchestrator = build_graph(self.pipeline), "langgraph"
        except ImportError:
            pass
        self.lock = threading.Lock()
        self.last_cycle: str | None = None
        self.errors: dict[str, str] = {}
        self._stop = threading.Event()

    def _candles(self, symbol, now):
        now_ms, step = int(now.timestamp() * 1000), INTERVAL_MS[self.interval]
        sync(self.client, self.cache, symbol, self.interval, now_ms - 300 * step, now_ms)
        candles = self.cache.load(symbol, self.interval, 300)
        if not candles or now_ms - candles[-1].open_time > 2 * step + 60_000:
            raise RuntimeError("candles atrasados")
        return candles

    def _quote(self, symbol, candles) -> Quote:
        price = Decimal(str(self.client.price(symbol)))
        closes = [c.close for c in candles]
        true_range = atr([c.high for c in candles], [c.low for c in candles], closes)
        volatility = None if true_range is None else Decimal(str(round(true_range / closes[-1] * 100, 4)))
        return Quote(symbol=symbol, price=price, volatility_pct=volatility, observed_at=utcnow(),
                     source=self.client.base_url)

    def _requote(self, symbol, candles):
        quotes = {symbol: self._quote(symbol, candles)}
        for held in set(self.broker.portfolio.positions) - {symbol}:
            quotes[held] = self._quote(held, self._candles(held, utcnow()))
        return quotes, utcnow()

    def _mark_positions(self, now) -> None:
        held = list(self.broker.portfolio.positions)
        if held:
            quotes = {s: self._quote(s, self._candles(s, now)) for s in held}
            self.broker.mark(quotes, utcnow())
            self.store.put("marks", {**self.store.get("marks", {}),
                                     **{s: str(q.price) for s, q in quotes.items()}})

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

    def run_once(self) -> list[dict]:
        """Uma análise por símbolo a cada NOVO candle fechado (não repete decisões)."""
        meetings = []
        with self.lock:
            for symbol in self.symbols:
                try:
                    now = utcnow()
                    candles = self._candles(symbol, now)
                    key = f"last:{symbol}:{self.interval}"
                    if self.store.get(key) == candles[-1].open_time:
                        self._mark_positions(now)  # acompanha perdas entre candles
                        self.errors.pop(symbol, None)
                        continue
                    quotes = {symbol: self._quote(symbol, candles)}
                    for held in set(self.broker.portfolio.positions) - {symbol}:
                        quotes[held] = self._quote(held, self._candles(held, now))
                    self.broker.sync_halt()
                    # Marca antes: se o ciclo falhar no meio, o candle não é operado duas vezes.
                    self.store.put(key, candles[-1].open_time)
                    meeting = self._orchestrate(Context(
                        symbol=symbol, interval=self.interval, candles=candles, quotes=quotes,
                        source=self.client.base_url, now=utcnow(),
                        portfolio=self.broker.portfolio, limits=self.limits,
                        peers=self._peers(symbol), book=self._book(symbol),
                        refresh=lambda symbol=symbol, candles=candles: self._requote(symbol, candles)))
                    meetings.append(meeting)
                    equity = self.broker.portfolio.cash + sum(
                        q * quotes[s].price for s, q in self.broker.portfolio.positions.items()
                        if s in quotes)
                    self.store.put("marks", {**self.store.get("marks", {}),
                                             **{s: str(q.price) for s, q in quotes.items()}})
                    self.store.log("equity", {"at": utcnow().isoformat(), "equity": str(equity)})
                    self.errors.pop(symbol, None)
                    log.info("%s: %s", symbol, meeting["decision"]["action"])
                except Exception as exc:  # isola a falha de um símbolo e tenta no próximo ciclo
                    self.errors[symbol] = f"{type(exc).__name__}: {exc}"
                    self.store.log("cycle_error", {"at": utcnow().isoformat(), "symbol": symbol,
                                                   "error": self.errors[symbol]})
                    log.error("%s: %s", symbol, self.errors[symbol])
            self.last_cycle = utcnow().isoformat()
        return meetings

    def run_forever(self) -> None:
        failures = 0
        while not self._stop.is_set():
            try:
                self.run_once()
                failures = failures + 1 if len(self.errors) == len(self.symbols) else 0
            except Exception:
                failures += 1
                log.exception("falha no ciclo")
            self._stop.wait(min(self.cycle_seconds * 2 ** min(failures, 4), 900))

    def stop(self) -> None:
        self._stop.set()

    def emergency_stop(self) -> None:
        self.store.put("halt", True)
        self.store.log("emergency_stop", {"at": utcnow().isoformat()})

    def resume(self) -> None:
        self.store.put("halt", False)
        self.store.log("resume", {"at": utcnow().isoformat()})

    def portfolio(self) -> dict:
        # Lê a última cópia persistida para não disputar com o worker.
        saved = self.store.get("broker")
        current = saved["portfolio"] if saved else json.loads(
            json.dumps(asdict(self.broker.portfolio), default=str))
        return {**current,
                "mode": "simulacao", "halted": self.store.get("halt", False)}

    def health(self, verify: bool = True) -> dict:
        stale = self.last_cycle is None
        return {"status": "degraded" if self.errors else "starting" if stale else "ok",
                "mode": "simulacao", "real_money": False, "last_cycle": self.last_cycle,
                "errors": self.errors, "audit_ok": self.store.verify_audit() if verify else None,
                "orchestrator": self.orchestrator,
                "halted": self.store.get("halt", False)}
