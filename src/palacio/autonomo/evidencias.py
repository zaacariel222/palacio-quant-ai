"""Registro permanente de evidências da verificação (M6, passo 8): só de acréscimo, com cadeia de hashes.

Cada linha guarda o hash da anterior; UPDATE/DELETE são bloqueados por gatilho e `verificar_cadeia` detecta adulteração por
edição direta do arquivo SQLite (que contornaria os gatilhos). O ponto de referência (hash da última linha) pode ser guardado
fora do banco para detectar truncamento do final da cadeia.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from pathlib import Path
from typing import Callable

GENESE = "0" * 64


class RegistroEvidencias:
    def __init__(self, caminho: str | Path = ":memory:", clock: Callable[[], float] = time.time):
        self.db, self._clock = sqlite3.connect(str(caminho), check_same_thread=False), clock
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS evidencias(n INTEGER PRIMARY KEY AUTOINCREMENT, em REAL, tipo TEXT, payload TEXT, prev TEXT, hash TEXT);
        CREATE TRIGGER IF NOT EXISTS ev_sem_update BEFORE UPDATE ON evidencias BEGIN SELECT RAISE(ABORT,'evidências só acrescentam'); END;
        CREATE TRIGGER IF NOT EXISTS ev_sem_delete BEFORE DELETE ON evidencias BEGIN SELECT RAISE(ABORT,'evidências só acrescentam'); END;
        """)
        self.db.commit()

    @staticmethod
    def _h(prev: str, em: float, tipo: str, payload: str) -> str:
        return hashlib.sha256(f"{prev}|{em!r}|{tipo}|{payload}".encode("utf-8")).hexdigest()

    def ponta(self) -> str:
        r = self.db.execute("SELECT hash FROM evidencias ORDER BY n DESC LIMIT 1").fetchone()
        return r[0] if r else GENESE

    def anexar(self, tipo: str, payload: dict) -> str:
        corpo = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
        em, prev = self._clock(), self.ponta()
        h = self._h(prev, em, tipo, corpo)
        self.db.execute("INSERT INTO evidencias(em,tipo,payload,prev,hash) VALUES(?,?,?,?,?)", (em, tipo, corpo, prev, h))
        self.db.commit()
        return h

    def linhas(self) -> list[dict]:
        return [{"n": n, "em": em, "tipo": t, "payload": json.loads(p), "hash": h}
                for n, em, t, p, h in self.db.execute("SELECT n,em,tipo,payload,hash FROM evidencias ORDER BY n")]

    def verificar_cadeia(self, ponta_esperada: str | None = None) -> tuple[bool, int | None]:
        """(íntegra?, número da primeira linha quebrada). Com `ponta_esperada` (guardada fora), também detecta truncamento."""
        prev = GENESE
        for n, em, tipo, payload, p, h in self.db.execute("SELECT n,em,tipo,payload,prev,hash FROM evidencias ORDER BY n"):
            if p != prev or h != self._h(prev, em, tipo, payload):
                return False, n
            prev = h
        if ponta_esperada is not None and prev != ponta_esperada:
            return False, -1                      # -1: cadeia íntegra, mas a ponta não é a esperada (truncada ou estendida)
        return True, None
