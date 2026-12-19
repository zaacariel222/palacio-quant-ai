"""Carteira virtual por conta (Fase 06.4). Somente simulação.

Antes desta fase o backend tinha UMA carteira para o serviço inteiro: duas contas viam a mesma carteira e o mesmo
histórico. Agora cada conta autenticada tem:
  - banco próprio (arquivo SQLite separado; o nome é um hash do id da conta, nunca o id em si);
  - corretora simulada própria e motor de risco próprio, com os MESMOS limites oficiais (config/risk_limits.yaml);
  - histórico de ordens e execuções próprio.
A análise (reuniões, agentes) continua sendo uma só. A decisão do conselho é replicada em cada carteira e cada motor
de risco decide de novo, sobre a carteira daquela conta. Nenhuma proteção é relaxada: stop-loss e take profit rodam
em todas as carteiras.

Com DATABASE_URL (PostgreSQL) a carteira por conta ainda não existe: fica indisponível e as rotas de carteira
recusam contas de pessoas (falha fechada), em vez de mostrar a carteira de todos.
"""
from __future__ import annotations

import hashlib
import logging
import threading
from decimal import Decimal
from pathlib import Path

from palacio.risk.engine import RiskEngine
from palacio.schemas import Action, Decision, utcnow
from palacio.simulation.broker import SimulatedBroker
from palacio.store import Store

log = logging.getLogger(__name__)
SISTEMA = "sistema"


def chave(user_id: str) -> str:
    return hashlib.sha256(user_id.encode()).hexdigest()[:32]


class Conta:
    def __init__(self, path: Path, limits, capital: Decimal, guard):
        self.store = Store(path)
        self.broker = SimulatedBroker(RiskEngine(limits), capital, store=self.store, guard=guard)


class Contas:
    def __init__(self, pasta: Path, limits, capital: Decimal, guard=None):
        self.pasta, self.limits, self.capital, self.guard = pasta, limits, capital, guard
        self.pasta.mkdir(parents=True, exist_ok=True)
        self._abertas: dict[str, Conta] = {}
        self._lock = threading.RLock()

    def de(self, user_id: str) -> Conta:
        """Carteira da conta; criada na primeira consulta com o capital virtual inicial."""
        k = chave(user_id)
        with self._lock:
            if k not in self._abertas:
                self._abertas[k] = Conta(self.pasta / f"{k}.db", self.limits, self.capital, self.guard)
            return self._abertas[k]

    def todas(self) -> list[Conta]:
        with self._lock:
            for f in sorted(self.pasta.glob("*.db")):
                if f.stem not in self._abertas:
                    self._abertas[f.stem] = Conta(f, self.limits, self.capital, self.guard)
            return list(self._abertas.values())

    def replicar(self, decision: Decision, quotes, now, equity_sistema: Decimal) -> int:
        """Aplica a decisão do conselho em cada carteira; o motor de risco de cada conta decide. Devolve execuções."""
        if decision.action not in (Action.BUY, Action.SELL, Action.CLOSE, Action.HALT):
            return 0
        feitas = 0
        for conta in self.todas():
            try:
                d = self._ajustar(decision, conta, quotes, equity_sistema)
                if d is None:
                    continue
                _, fill = conta.broker.execute(d, quotes, now, origin="conselho")
                feitas += fill is not None
            except Exception:  # uma carteira com problema não impede as outras
                log.exception("falha ao replicar a decisão numa carteira de conta")
        return feitas

    @staticmethod
    def _ajustar(decision: Decision, conta: Conta, quotes, equity_sistema: Decimal) -> Decision | None:
        p = conta.broker.snapshot()
        s = decision.symbol
        if decision.action is Action.HALT:
            return decision
        if decision.action is Action.BUY:
            if s in p.positions:              # mesma trava do pipeline: não compra com posição aberta
                return None
            if not equity_sistema or s not in quotes:
                return None
            equity = p.cash + sum(q * quotes[x].price for x, q in p.positions.items() if x in quotes)
            qty = (decision.quantity * equity / equity_sistema).quantize(Decimal("0.00000001"))
            return decision.model_copy(update={"quantity": qty}) if qty > 0 else None
        held = p.positions.get(s)              # SELL/CLOSE: só o que a própria conta tem
        if not held:
            return None
        return decision.model_copy(update={"quantity": min(held, decision.quantity or held)})

    def pedir_liquidacao(self) -> None:
        """Parada de emergência com liquidação: cada carteira encerra as próprias posições em `proteger`."""
        for conta in self.todas():
            conta.store.put("liquidate", True)

    def retomar(self) -> None:
        """A retomada do servidor vale para todas as carteiras (inclusive as paradas por decisão HALT)."""
        for conta in self.todas():
            conta.store.put("liquidate", False)
            conta.store.put("halt", False)

    def proteger(self, quote) -> None:
        """Stop-loss, take profit e liquidação em todas as carteiras de conta."""
        for conta in self.todas():
            held = list(conta.broker.snapshot().positions)
            if not held:
                if conta.store.get("liquidate", False):
                    conta.store.put("liquidate", False)
                continue
            quotes = {}
            for s in held:
                try:
                    quotes[s] = quote(s)
                except Exception:  # sem cotação confiável não se opera às cegas
                    log.warning("carteira de conta sem cotação para %s", s)
            try:
                if quotes:
                    conta.broker.protect(quotes, utcnow())
            except Exception:
                log.exception("falha na proteção de uma carteira de conta")
