"""Memória persistente dos agentes.

Implementação padrão: SQLite (arquivo local, zero configuração).
A interface MemoryStore permite trocar por PostgreSQL/Supabase sem
alterar os agentes. Cada agente tem memória própria; entradas são
imutáveis (append-only) para auditoria.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Optional

from .schemas import AgentMemoryEntry


class MemoryStore:
    """Interface mínima de memória persistente."""

    def save(self, entry: AgentMemoryEntry) -> None:  # pragma: no cover - interface
        raise NotImplementedError

    def recall(self, agent_id: str, limit: int = 20) -> list[AgentMemoryEntry]:  # pragma: no cover
        raise NotImplementedError


class InMemoryStore(MemoryStore):
    def __init__(self) -> None:
        self._entries: list[AgentMemoryEntry] = []

    def save(self, entry: AgentMemoryEntry) -> None:
        self._entries.append(entry)

    def recall(self, agent_id: str, limit: int = 20) -> list[AgentMemoryEntry]:
        mine = [e for e in self._entries if e.agent_id == agent_id]
        return mine[-limit:]


class SQLiteMemoryStore(MemoryStore):
    def __init__(self, db_path: str | Path = "data/memory.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_memory (
                entry_id TEXT PRIMARY KEY,
                agent_id TEXT NOT NULL,
                cycle_id TEXT,
                created_at TEXT NOT NULL,
                kind TEXT NOT NULL,
                content TEXT NOT NULL,
                importance REAL NOT NULL,
                payload TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def save(self, entry: AgentMemoryEntry) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO agent_memory VALUES (?,?,?,?,?,?,?,?)",
            (
                entry.entry_id,
                entry.agent_id,
                entry.cycle_id,
                entry.created_at.isoformat(),
                entry.kind,
                entry.content,
                entry.importance,
                entry.model_dump_json(),
            ),
        )
        self._conn.commit()

    def recall(self, agent_id: str, limit: int = 20) -> list[AgentMemoryEntry]:
        rows = self._conn.execute(
            "SELECT payload FROM agent_memory WHERE agent_id=? ORDER BY created_at DESC LIMIT ?",
            (agent_id, limit),
        ).fetchall()
        entries = [AgentMemoryEntry.model_validate(json.loads(r[0])) for r in rows]
        return list(reversed(entries))
