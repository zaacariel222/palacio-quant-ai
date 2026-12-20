"""Persistência do sistema: memória, auditoria encadeada, carteira, eventos, IA, conversas e sessões."""
import hashlib
import json
import time
from pathlib import Path

from palacio.db import Database
from palacio.schemas import utcnow

SHARED_MEMORY = "_COLETIVA"

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS memory(id {ID}, agent TEXT, content TEXT, created_at TEXT)",
    "CREATE TABLE IF NOT EXISTS audit(id {ID}, event TEXT, payload TEXT, created_at TEXT, prev TEXT, hash TEXT)",
    "CREATE INDEX IF NOT EXISTS audit_event ON audit(event, id)",
    "CREATE INDEX IF NOT EXISTS memory_agent ON memory(agent, id)",
    "CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY, value TEXT)",
    "CREATE TABLE IF NOT EXISTS events(seq {ID}, event_id TEXT UNIQUE, type TEXT, agent TEXT, at TEXT, body TEXT)",
    "CREATE TABLE IF NOT EXISTS orders(decision_id TEXT PRIMARY KEY, dedupe_key TEXT UNIQUE, symbol TEXT, "
    "action TEXT, quantity TEXT, price TEXT, status TEXT, reasons TEXT, origin TEXT, created_at TEXT)",
    "CREATE TABLE IF NOT EXISTS fills(id {ID}, decision_id TEXT UNIQUE, symbol TEXT, side TEXT, quantity TEXT, "
    "price TEXT, fee TEXT, slippage TEXT, realized_pnl TEXT, origin TEXT, created_at TEXT)",
    "CREATE TABLE IF NOT EXISTS agent_state(agent TEXT PRIMARY KEY, data TEXT, updated_at TEXT)",
    "CREATE TABLE IF NOT EXISTS ai_calls(id {ID}, at TEXT, day TEXT, agent TEXT, provider TEXT, model TEXT, "
    "tokens BIGINT, cost_usd DOUBLE PRECISION, latency_ms BIGINT, status TEXT)",
    "CREATE INDEX IF NOT EXISTS ai_calls_day ON ai_calls(day)",
    "CREATE TABLE IF NOT EXISTS predictions(id {ID}, meeting_id TEXT, agent TEXT, mode TEXT, model TEXT, "
    "symbol TEXT, interval TEXT, signal TEXT, price DOUBLE PRECISION, created_ms BIGINT, due_ms BIGINT, "
    "return_pct DOUBLE PRECISION, correct INTEGER, UNIQUE(meeting_id, agent))",
    "CREATE TABLE IF NOT EXISTS conversations(id {ID}, user_id TEXT, agent TEXT, role TEXT, content TEXT, "
    "mode TEXT, created_at TEXT)",
    "CREATE INDEX IF NOT EXISTS conversations_user ON conversations(user_id, agent, id)",
    "CREATE TABLE IF NOT EXISTS sessions(session_id TEXT PRIMARY KEY, user_id TEXT, role TEXT, first_seen TEXT, "
    "last_seen TEXT, revoked_at TEXT)",
    "CREATE TABLE IF NOT EXISTS services(name TEXT PRIMARY KEY, status TEXT, detail TEXT, at TEXT)",
    "CREATE TABLE IF NOT EXISTS leases(name TEXT PRIMARY KEY, owner TEXT, expires_at DOUBLE PRECISION)",
    "CREATE TABLE IF NOT EXISTS source_checks(id {ID}, source TEXT, agent TEXT, url TEXT, at TEXT, ok INTEGER, "
    "latency_ms DOUBLE PRECISION, bytes BIGINT, sha256 TEXT, error TEXT)",
    "CREATE INDEX IF NOT EXISTS source_checks_at ON source_checks(at)",
)


class Store:
    def __init__(self, target: str | Path | Database = ":memory:"):
        self.db = target if isinstance(target, Database) else Database(target)
        self.lock = self.db.lock
        self.db.migrate(SCHEMA)

    def close(self) -> None:
        self.db.close()

    # ---- memória ----
    def remember(self, agent: str, content: str) -> None:
        self.db.execute("INSERT INTO memory(agent, content, created_at) VALUES (?,?,?)",
                        (agent, content, utcnow().isoformat()))

    def resultados_ate(self, symbol: str, ate_ms: int, limit: int = 10) -> list[dict]:
        """Acertos e erros JÁ CONHECIDOS em ate_ms (vencimento <= ate_ms): nenhuma informação futura."""
        return [{"agente": a, "sinal": s, "retorno_24h_pct": round(float(r), 4), "acertou": bool(c)}
                for a, s, r, c in self.db.execute(
                    "SELECT agent, signal, return_pct, correct FROM predictions WHERE symbol=? AND correct IS NOT NULL "
                    "AND due_ms<=? ORDER BY due_ms DESC LIMIT ?", (symbol, ate_ms, limit))]

    def semelhantes_ate(self, symbol: str, agent: str, signal: str, ate_ms: int) -> dict:
        """Situações semelhantes: mesmas condições (ativo, agente, sinal) já resolvidas até ate_ms."""
        n, hits, media = self.db.execute(
            "SELECT COUNT(*), COALESCE(SUM(correct),0), AVG(return_pct) FROM predictions WHERE symbol=? AND agent=? "
            "AND signal=? AND correct IS NOT NULL AND due_ms<=?", (symbol, agent, signal, ate_ms))[0]
        return {"condicao": f"{agent} {signal} em {symbol}", "casos": int(n),
                "taxa_de_acerto": round(int(hits) / int(n), 4) if n else None,
                "retorno_medio_24h_pct": round(float(media), 4) if n else None}

    def recall(self, agent: str, limit: int = 10) -> list[str]:
        """Cada agente só recebe a própria memória, da mais nova para a mais antiga."""
        return [r[0] for r in self.db.execute(
            "SELECT content FROM memory WHERE agent=? ORDER BY id DESC LIMIT ?", (agent, limit))]

    # ---- auditoria ----
    def log(self, event: str, payload: dict) -> str:
        body = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
        created = utcnow().isoformat()
        with self.db.transaction():
            self.db.serialize()
            row = self.db.execute("SELECT hash FROM audit ORDER BY id DESC LIMIT 1")
            prev = row[0][0] if row else ""
            digest = _digest(prev, event, body, created)
            self.db.execute("INSERT INTO audit(event,payload,created_at,prev,hash) VALUES (?,?,?,?,?)",
                            (event, body, created, prev, digest))
        return digest

    def events(self, event: str, limit: int | None = None, since: str = "") -> list[dict]:
        """Registros de auditoria de um tipo, do mais novo para o mais antigo."""
        return [json.loads(r[0]) for r in self.db.execute(
            "SELECT payload FROM audit WHERE event=? AND created_at>=? ORDER BY id DESC LIMIT ?",
            (event, since, 1_000_000 if limit is None or limit < 0 else limit))]

    def verify_audit(self) -> bool:
        """Detecta edição ou remoção no meio da trilha (não detecta corte do final)."""
        prev = ""
        for event, body, created, stored_prev, digest in self.db.execute(
                "SELECT event,payload,created_at,prev,hash FROM audit ORDER BY id"):
            if stored_prev != prev or digest != _digest(prev, event, body, created):
                return False
            prev = digest
        return True

    # ---- estado ----
    def get(self, key: str, default=None):
        row = self.db.execute("SELECT value FROM state WHERE key=?", (key,))
        return json.loads(row[0][0]) if row else default

    def put(self, key: str, value) -> None:
        if key == "halt" and value:  # toda parada, de qualquer origem, é numerada: quem retoma percebe a nova
            with self.db.transaction():
                self.db.serialize()
                self._gravar("halt_seq", self.get("halt_seq", 0) + 1)
                self._gravar(key, value)
            return
        self._gravar(key, value)

    def _gravar(self, key: str, value) -> None:
        self.db.execute("INSERT INTO state(key, value) VALUES (?,?) ON CONFLICT(key) "
                        "DO UPDATE SET value=excluded.value", (key, json.dumps(value, default=str)))

    # ---- eventos do escritório ----
    def add_event(self, event: dict) -> int:
        with self.db.transaction():
            self.db.serialize()
            return self.db.execute(
                "INSERT INTO events(event_id,type,agent,at,body) VALUES (?,?,?,?,?) RETURNING seq",
                (event["event_id"], event["type"], event["agent_name"], event["at"],
                 json.dumps(event, ensure_ascii=False, default=str)))[0][0]

    def office_events(self, after: int = 0, limit: int = 500) -> list[dict]:
        return [{"seq": seq, **json.loads(body)} for seq, body in self.db.execute(
            "SELECT seq, body FROM events WHERE seq>? ORDER BY seq LIMIT ?", (after, limit))]

    def recent_office_events(self, limit: int = 100) -> list[dict]:
        return self.office_events(max(0, self.last_seq() - limit), limit)

    def last_seq(self) -> int:
        return self.db.execute("SELECT COALESCE(MAX(seq),0) FROM events")[0][0]

    # ---- agentes ----
    def save_agent(self, agent: str, data: dict) -> None:
        self.db.execute("INSERT INTO agent_state(agent,data,updated_at) VALUES (?,?,?) ON CONFLICT(agent) "
                        "DO UPDATE SET data=excluded.data, updated_at=excluded.updated_at",
                        (agent, json.dumps(data, ensure_ascii=False, default=str), utcnow().isoformat()))

    def agent_states(self) -> dict[str, dict]:
        return {a: json.loads(d) for a, d in self.db.execute("SELECT agent, data FROM agent_state")}

    # ---- ordens e execuções ----
    def is_duplicate(self, decision_id: str, dedupe_key: str | None) -> bool:
        return bool(self.db.execute(
            "SELECT 1 FROM orders WHERE status='executada' AND (decision_id=? OR dedupe_key=?)",
            (decision_id, dedupe_key or decision_id)))

    def add_order(self, decision, status: str, reasons, origin: str, at: str) -> None:
        # Só ordens executadas reservam a chave: uma recusa não impede nova tentativa.
        key = (decision.dedupe_key or decision.id) if status == "executada" else None
        clash = "" if status == "executada" else " ON CONFLICT(decision_id) DO NOTHING"
        self.db.execute(
            "INSERT INTO orders(decision_id,dedupe_key,symbol,action,quantity,price,status,reasons,origin,"
            "created_at) VALUES (?,?,?,?,?,?,?,?,?,?)" + clash,
            (decision.id, key, decision.symbol, str(decision.action), str(decision.quantity),
             str(decision.price), status, json.dumps(list(reasons), ensure_ascii=False), origin, at))

    def orders(self, limit: int = 100) -> list[dict]:
        names = ("decision_id", "symbol", "action", "quantity", "price", "status", "reasons", "origin", "created_at")
        rows = self.db.execute(f"SELECT {','.join(names)} FROM orders ORDER BY created_at DESC LIMIT ?", (limit,))
        return [{**dict(zip(names, r)), "reasons": json.loads(r[6])} for r in rows]

    FILL = ("decision_id", "symbol", "side", "quantity", "price", "fee", "slippage", "realized_pnl",
            "origin", "created_at")

    def add_fill(self, fill: dict) -> None:
        self.db.execute(f"INSERT INTO fills({','.join(self.FILL)}) VALUES ({','.join('?' * len(self.FILL))})",
                        [fill[k] for k in self.FILL])

    def fills(self, since: str = "") -> list[dict]:
        return [dict(zip(self.FILL, r)) for r in self.db.execute(
            f"SELECT {','.join(self.FILL)} FROM fills WHERE created_at>=? ORDER BY id", (since,))]

    # ---- conversas ----
    def add_message(self, user: str, agent: str, role: str, content: str, mode: str) -> dict:
        at = utcnow().isoformat()
        row = self.db.execute("INSERT INTO conversations(user_id,agent,role,content,mode,created_at) "
                              "VALUES (?,?,?,?,?,?) RETURNING id", (user, agent, role, content, mode, at))
        return {"id": row[0][0], "role": role, "content": content, "mode": mode, "created_at": at}

    def conversation(self, user: str, agent: str, limit: int = 50) -> list[dict]:
        rows = self.db.execute("SELECT id,role,content,mode,created_at FROM conversations "
                               "WHERE user_id=? AND agent=? ORDER BY id DESC LIMIT ?", (user, agent, limit))
        return [dict(zip(("id", "role", "content", "mode", "created_at"), r)) for r in reversed(rows)]

    # ---- monitoramento ----
    def beat(self, name: str, status: str = "ok", detail: str = "") -> None:
        self.db.execute("INSERT INTO services(name,status,detail,at) VALUES (?,?,?,?) ON CONFLICT(name) "
                        "DO UPDATE SET status=excluded.status, detail=excluded.detail, at=excluded.at",
                        (name, status, detail[:300], utcnow().isoformat()))

    def services(self) -> dict[str, dict]:
        return {n: {"status": s, "detail": d, "at": at} for n, s, d, at in self.db.execute(
            "SELECT name,status,detail,at FROM services ORDER BY name")}

    # ---- fontes públicas (evidência de cada consulta) ----
    def add_source_check(self, row: dict) -> None:
        self.db.execute("INSERT INTO source_checks(source,agent,url,at,ok,latency_ms,bytes,sha256,error) "
                        "VALUES (?,?,?,?,?,?,?,?,?)", (row["source"], row["agent"], row["url"], row["at"], int(row["ok"]),
                                                       row["latency_ms"], row["bytes"], row["sha256"], row["error"]))

    def source_checks(self, limit: int = 5000) -> list[dict]:
        keys = ("source", "agent", "url", "at", "ok", "latency_ms", "bytes", "sha256", "error")
        rows = self.db.execute(f"SELECT {','.join(keys)} FROM source_checks ORDER BY id DESC LIMIT ?", (limit,))
        return [{**dict(zip(keys, r)), "ok": bool(r[4])} for r in rows]

    def prune_events(self, keep: int = 50_000) -> None:
        """Só os eventos de animação são podados; auditoria, ordens e conversas ficam."""
        self.db.execute("DELETE FROM events WHERE seq<=?", (self.last_seq() - keep,))

    def ping(self) -> float:
        started = time.perf_counter()
        self.db.execute("SELECT 1")
        return round((time.perf_counter() - started) * 1000, 2)


def _digest(*parts: str) -> str:
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()
