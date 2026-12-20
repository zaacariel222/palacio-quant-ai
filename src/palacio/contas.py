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
        self.ilegiveis: set[str] = set()  # arquivos que não abriram: estão SEM proteção até alguém resolver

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
                    try:  # um banco ilegível não pode impedir a proteção das outras carteiras nem a do sistema
                        self._abertas[f.stem] = Conta(f, self.limits, self.capital, self.guard)
                        self.ilegiveis.discard(f.stem)
                    except Exception:
                        self.ilegiveis.add(f.stem)
                        log.exception("carteira de conta ilegível: %s", f.name)
            return list(self._abertas.values())

    def recarregar(self) -> None:
        """Outro processo operou: as cópias em memória ficaram velhas."""
        with self._lock:
            self._abertas.clear()

    def _com_chave(self) -> list[tuple[str, Conta]]:
        with self._lock:
            self.todas()
            return list(self._abertas.items())

    def liquidando(self) -> int:
        """Carteiras com pedido de liquidação ainda não concluído."""
        return sum(bool(conta.store.get("liquidate", False)) for conta in self.todas())

    def replicar(self, decision: Decision, quotes, now, equity_sistema: Decimal, parado=lambda: False) -> int:
        """Aplica a decisão do conselho em cada carteira; o motor de risco de cada conta decide. Devolve execuções."""
        if decision.action not in (Action.BUY, Action.SELL, Action.CLOSE, Action.HALT):
            return 0
        feitas = 0
        for conta in self.todas():
            try:
                if decision.action is Action.BUY and parado():   # a parada pode chegar no meio da volta
                    break
                d = self._ajustar(decision, conta, quotes, equity_sistema)
                if d is None:
                    continue
                conta.broker.parada_externa = parado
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

    def pedir_liquidacao(self) -> list[str]:
        """Parada de emergência com liquidação: cada carteira encerra as próprias posições em `proteger`.
        Devolve as carteiras (identificador do arquivo) que NÃO receberam o pedido."""
        falhas = []
        for k, conta in self._com_chave():
            try:
                conta.store.put("liquidate", True)
            except Exception:
                falhas.append(k)
                log.exception("falha ao pedir a liquidação de uma carteira de conta")
        return sorted({*falhas, *self.ilegiveis})

    def paradas_atuais(self) -> list[tuple[Conta, str]]:
        """Pedidos ligados agora em cada carteira, para desfazer uma retomada interrompida."""
        return [(conta, chave_) for _, conta in self._com_chave() for chave_ in ("halt", "liquidate")
                if conta.store.get(chave_, False)]

    def retomar(self) -> dict[str, str]:
        """A retomada do servidor vale para todas as carteiras (inclusive as paradas por decisão HALT).
        Devolve as que continuaram paradas, com o motivo."""
        paradas = {}
        for k, conta in self._com_chave():
            try:
                problema = conta.broker.reconcile()
                if problema:  # mesma exigência da carteira do sistema: livro divergente continua parado
                    paradas[k] = problema
                    log.error("carteira de conta continua parada: %s", problema)
                    continue
                conta.store.put("liquidate", False)
                conta.store.put("halt", False)
            except Exception as exc:
                paradas[k] = f"falha ao retomar: {type(exc).__name__}"
                log.exception("falha ao retomar uma carteira de conta")
        return {**paradas, **{k: "ilegível" for k in self.ilegiveis}}

    def proteger(self, quote) -> None:
        """Stop-loss, take profit e liquidação em todas as carteiras de conta."""
        for conta in self.todas():
            try:
                self._proteger_uma(conta, quote)
            except Exception:
                log.exception("falha na proteção de uma carteira de conta")

    @staticmethod
    def _proteger_uma(conta: Conta, quote) -> None:
        held = list(conta.broker.snapshot().positions)
        if not held:
            if conta.store.get("liquidate", False):
                conta.store.put("liquidate", False)
            return
        quotes = {}
        for s in held:
            try:
                quotes[s] = quote(s)
            except Exception:  # sem cotação confiável não se opera às cegas
                log.warning("carteira de conta sem cotação para %s", s)
        if quotes:
            conta.broker.protect(quotes, utcnow())
