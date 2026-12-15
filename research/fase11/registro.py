"""Fase 11 — memória científica e checkpoint (SQLite, transações atômicas).

Cada experimento tem uma chave = sha256(especificação + sha do retrato + versão do código). Experimento já
concluído com a mesma chave não roda de novo. Lotes de amostras ficam gravados; a retomada continua do lote
seguinte e, como cada amostra tem semente própria, o resultado é idêntico ao de uma execução contínua.
Resultados negativos e inconclusivos ficam gravados como os positivos.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS experimentos(chave TEXT PRIMARY KEY, spec TEXT NOT NULL, retrato TEXT NOT NULL,
  versao_codigo TEXT NOT NULL, estado TEXT NOT NULL, iniciado TEXT, concluido TEXT, resultado TEXT, veredito TEXT);
CREATE TABLE IF NOT EXISTS lotes(chave TEXT NOT NULL, inicio INTEGER NOT NULL, valores TEXT NOT NULL,
  gravado TEXT NOT NULL, PRIMARY KEY(chave, inicio));
"""


def agora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def versao_codigo() -> str:
    pasta = Path(__file__).parent
    h = hashlib.sha256()
    for nome in ("dados.py", "motor.py", "estrategias.py", "estatistica.py"):
        # Normaliza CRLF: o mesmo código com outra quebra de linha (checkout no Windows) não invalida checkpoints.
        h.update((pasta / nome).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


class Registro:
    def __init__(self, caminho: Path):
        self.db = sqlite3.connect(str(caminho), isolation_level=None, timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(ESQUEMA)

    def chave(self, spec: dict, retrato: str) -> str:
        corpo = json.dumps({"spec": spec, "retrato": retrato, "codigo": versao_codigo()}, sort_keys=True)
        return hashlib.sha256(corpo.encode()).hexdigest()[:20]

    def abrir(self, spec: dict, retrato: str) -> tuple[str, str]:
        k = self.chave(spec, retrato)
        row = self.db.execute("SELECT estado FROM experimentos WHERE chave=?", (k,)).fetchone()
        if row:
            return k, row[0]
        self.db.execute("INSERT INTO experimentos(chave,spec,retrato,versao_codigo,estado,iniciado) VALUES(?,?,?,?,?,?)",
                        (k, json.dumps(spec, sort_keys=True), retrato, versao_codigo(), "em_andamento", agora()))
        return k, "em_andamento"

    def feitos(self, chave: str) -> int:
        return sum(len(json.loads(v)) for (v,) in self.db.execute("SELECT valores FROM lotes WHERE chave=?", (chave,)))

    def gravar_lote(self, chave: str, inicio: int, valores: list) -> None:
        self.db.execute("INSERT INTO lotes(chave,inicio,valores,gravado) VALUES(?,?,?,?)",
                        (chave, inicio, json.dumps(valores), agora()))

    def valores(self, chave: str) -> list:
        out = []
        for (v,) in self.db.execute("SELECT valores FROM lotes WHERE chave=? ORDER BY inicio", (chave,)):
            out += json.loads(v)
        return out

    def concluir(self, chave: str, resultado: dict, veredito: str | None = None) -> None:
        self.db.execute("UPDATE experimentos SET estado='concluido', concluido=?, resultado=?, veredito=? WHERE chave=?",
                        (agora(), json.dumps(resultado, sort_keys=True), veredito, chave))

    def resultado(self, chave: str):
        row = self.db.execute("SELECT resultado FROM experimentos WHERE chave=? AND estado='concluido'", (chave,)).fetchone()
        return json.loads(row[0]) if row else None

    def resumo(self, desde: str | None = None) -> dict:
        q = "SELECT estado, veredito, COUNT(*) FROM experimentos" + (" WHERE iniciado >= ?" if desde else "") + " GROUP BY 1,2"
        return {f"{e}:{v}": n for e, v, n in self.db.execute(q, (desde,) if desde else ())}
