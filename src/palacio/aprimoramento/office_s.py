"""24-S Missão 5 — alternativas EXPERIMENTAIS de persistência do estado dos agentes (a produção, `events.py`/`store.py`, NÃO é alterada).

Diagnóstico medido (30 ciclos, SQLite, mercado sintético): ~90 gravações de `agent_state` e ~72 COMMITs por ciclo.
Origem: para cada um dos 24 agentes o `Office` faz, por ciclo, `agent_started` (1 gravação), `agent_analyzing` (1), `agent_finished` (1) e
`meeting_finished` (1) — cada uma precedida de um `SELECT` das 24 linhas só para ler UMA — e cada `emit` abre sua própria transação.
Alternativas (cumulativas, escolhidas por `motor`):
  leitura     : cache em memória do estado dos agentes (carregado do banco uma vez; escrita continua IMEDIATA); elimina ~115 SELECT por ciclo.
  coalescido  : + grava na hora só o que a RECUPERAÇÃO precisa (status e reunião corrente); mudanças só de texto/atividade ficam no cache até a
                próxima gravação do mesmo agente, e gravações idênticas ao já persistido são puladas.
  atomico     : + estado do agente e evento do escritório no MESMO commit (um COMMIT em vez de dois por passo; e sem estado sem evento).
Recusado por princípio (medido, nunca ativado): ciclo_unico — um único BEGIN IMMEDIATE em volta do ciclo (segura o bloqueio de escrita durante todas as chamadas de IA).
"""
import copy
import json

from palacio.events import Office

CRITICOS = ("status", "current_meeting_id")


class CacheEstado:
    """Proxy do Store: o estado dos agentes vem da memória; a gravação segue a política escolhida. Válido com UM escritor (trava de 24-Q)."""
    def __init__(self, store, coalescer: bool):
        self._s, self._coalescer = store, coalescer
        self._cache: dict[str, dict] | None = None
        self._persistido: dict[str, str] = {}
        self.gravacoes = self.puladas = 0

    def __getattr__(self, nome):
        return getattr(self._s, nome)

    def _carregar(self):
        if self._cache is None:
            self._cache = self._s.agent_states()
            self._persistido = {a: json.dumps(d, sort_keys=True, default=str) for a, d in self._cache.items()}
        return self._cache

    def agent_states(self):
        return {a: copy.copy(d) for a, d in self._carregar().items()}

    def save_agent(self, agent: str, data: dict) -> None:
        cache = self._carregar()
        anterior = cache.get(agent, {})
        cache[agent] = dict(data)
        serial = json.dumps(data, sort_keys=True, default=str)
        if self._coalescer:
            if serial == self._persistido.get(agent):
                self.puladas += 1
                return
            if all(anterior.get(k) == data.get(k) for k in CRITICOS) and agent in self._persistido:
                self.puladas += 1                                                    # só texto/contadores mudaram: fica no cache até a próxima gravação
                return
        self._s.save_agent(agent, data)
        self._persistido[agent] = serial
        self.gravacoes += 1

    def descarregar(self):
        """Grava o que ficou só no cache (encerramento limpo)."""
        for agent, d in (self._cache or {}).items():
            serial = json.dumps(d, sort_keys=True, default=str)
            if serial != self._persistido.get(agent):
                self._s.save_agent(agent, d)
                self._persistido[agent] = serial


class OfficeS(Office):
    def __init__(self, store, agents, gateway=None, bus=None, *, motor: str = "leitura"):
        self.motor = motor
        self.cache = CacheEstado(store, coalescer=motor in ("coalescido", "atomico")) if motor in ("leitura", "coalescido", "atomico") else None
        super().__init__(self.cache or store, agents, gateway, bus)
        self._real = store

    def _atomico(self):
        return self.motor == "atomico"

    def agent_started(self, *a, **k):
        if self._atomico():
            with self._real.db.transaction():
                return super().agent_started(*a, **k)
        return super().agent_started(*a, **k)

    def agent_analyzing(self, *a, **k):
        if self._atomico():
            with self._real.db.transaction():
                return super().agent_analyzing(*a, **k)
        return super().agent_analyzing(*a, **k)

    def agent_finished(self, *a, **k):
        if self._atomico():
            with self._real.db.transaction():
                return super().agent_finished(*a, **k)
        return super().agent_finished(*a, **k)

    def meeting_finished(self, *a, **k):
        if self._atomico():
            with self._real.db.transaction():
                return super().meeting_finished(*a, **k)
        return super().meeting_finished(*a, **k)

    def fechar(self):
        if self.cache:
            self.cache.descarregar()
