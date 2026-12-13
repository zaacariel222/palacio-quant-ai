"""Memória por agente e trilha de auditoria encadeada por hash (SQLite)."""
import hashlib
import json
import sqlite3
import threading
from contextlib import closing
from pathlib import Path

from palacio.schemas import utcnow

SHARED_MEMORY = "_COLETIVA"


class Store:
    def __init__(self, path: str | Path = ":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False, timeout=30)
        self.lock = threading.RLock()
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS memory("
                            "id INTEGER PRIMARY KEY, agent TEXT, content TEXT, created_at TEXT)")
            self.db.execute("CREATE TABLE IF NOT EXISTS audit("
                            "id INTEGER PRIMARY KEY, event TEXT, payload TEXT, "
                            "created_at TEXT, prev TEXT, hash TEXT)")
            self.db.execute("CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY, value TEXT)")

    def close(self) -> None:
        self.db.close()

    def remember(self, agent: str, content: str) -> None:
        with self.lock, self.db:
            self.db.execute("INSERT INTO memory(agent, content, created_at) VALUES (?,?,?)",
                            (agent, content, utcnow().isoformat()))

    def recall(self, agent: str, limit: int = 10) -> list[str]:
        """Cada agente só recebe a própria memória, da mais nova para a mais antiga."""
        with closing(self.db.execute(
            "SELECT content FROM memory WHERE agent=? ORDER BY id DESC LIMIT ?", (agent, limit)
        )) as cur:
            return [row[0] for row in cur]

    def log(self, event: str, payload: dict) -> str:
        body = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
        created = utcnow().isoformat()
        with self.lock, self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute("SELECT hash FROM audit ORDER BY id DESC LIMIT 1").fetchone()
            prev = row[0] if row else ""
            digest = _digest(prev, event, body, created)
            self.db.execute("INSERT INTO audit(event,payload,created_at,prev,hash) VALUES (?,?,?,?,?)",
                            (event, body, created, prev, digest))
        return digest

    def events(self, event: str, limit: int = -1) -> list[dict]:
        """Eventos de um tipo, do mais novo para o mais antigo."""
        with closing(self.db.execute(
            "SELECT payload FROM audit WHERE event=? ORDER BY id DESC LIMIT ?", (event, limit)
        )) as cur:
            return [json.loads(row[0]) for row in cur]

    def get(self, key: str, default=None):
        row = self.db.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def put(self, key: str, value) -> None:
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO state VALUES (?,?)",
                            (key, json.dumps(value, default=str)))

    def verify_audit(self) -> bool:
        """Detecta edição ou remoção no meio da trilha (não detecta corte do final)."""
        prev = ""
        for event, body, created, stored_prev, digest in self.db.execute(
            "SELECT event,payload,created_at,prev,hash FROM audit ORDER BY id"
        ):
            if stored_prev != prev or digest != _digest(prev, event, body, created):
                return False
            prev = digest
        return True


def _digest(*parts: str) -> str:
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()
