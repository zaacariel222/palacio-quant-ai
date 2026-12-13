"""Fase 06.1 — teste prospectivo permanente em simulação, com previsões gravadas ANTES dos resultados.

Tabelas somente-acréscimo (gatilhos recusam UPDATE/DELETE):
- previsoes: gravada no fechamento do candle de decisão, para o candle seguinte (alvo). O banco recusa
  previsão registrada depois da abertura do alvo (CHECK registrado_em_ms < alvo_inicio_ms).
- resultados: retorno observado do alvo; o banco recusa resultado antes do fim do alvo
  (gatilho compara com alvo_fim_ms da previsão).
Relatórios de 24 h, 48 h, 7, 15, 30, 60 e 90 dias contados do início do teste; um horizonte que ainda não
transcorreu aparece como "nao_transcorrido" e não tem número.
"""
from __future__ import annotations

import hashlib
import json
import math
import sqlite3
import time
from pathlib import Path

HORIZONS = {"24h": 1, "48h": 2, "7d": 7, "15d": 15, "30d": 30, "60d": 60, "90d": 90}
DAY_MS = 86_400_000

SCHEMA = """
CREATE TABLE IF NOT EXISTS inicio (id INTEGER PRIMARY KEY CHECK (id = 1), inicio_ms INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS previsoes (
  id INTEGER PRIMARY KEY, registrado_em_ms INTEGER NOT NULL, config TEXT NOT NULL, versao TEXT NOT NULL, hipotese TEXT NOT NULL,
  alvo_inicio_ms INTEGER NOT NULL, alvo_fim_ms INTEGER NOT NULL, posicao REAL NOT NULL, probabilidade REAL,
  evidencia TEXT NOT NULL, hash TEXT NOT NULL,
  UNIQUE (config, alvo_inicio_ms), CHECK (registrado_em_ms < alvo_inicio_ms), CHECK (alvo_fim_ms > alvo_inicio_ms));
CREATE TABLE IF NOT EXISTS resultados (
  previsao_id INTEGER PRIMARY KEY REFERENCES previsoes(id), registrado_em_ms INTEGER NOT NULL,
  retorno_bruto REAL NOT NULL, custo REAL NOT NULL);
CREATE TRIGGER IF NOT EXISTS resultado_depois_do_alvo BEFORE INSERT ON resultados
BEGIN SELECT CASE WHEN NEW.registrado_em_ms < (SELECT alvo_fim_ms FROM previsoes WHERE id = NEW.previsao_id)
  THEN RAISE(ABORT, 'resultado antes do fim do período previsto') END; END;
"""
for t in ("previsoes", "resultados", "inicio"):
    SCHEMA += (f"CREATE TRIGGER IF NOT EXISTS {t}_sem_update BEFORE UPDATE ON {t} BEGIN SELECT RAISE(ABORT, 'somente acréscimo'); END;"
               f"CREATE TRIGGER IF NOT EXISTS {t}_sem_delete BEFORE DELETE ON {t} BEGIN SELECT RAISE(ABORT, 'somente acréscimo'); END;")


class Forward:
    def __init__(self, path: Path | str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        self.db.executescript(SCHEMA)

    def start(self, now_ms: int) -> int:
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO inicio (id, inicio_ms) VALUES (1, ?)", (now_ms,))
        return self.db.execute("SELECT inicio_ms FROM inicio").fetchone()[0]

    def predict(self, *, now_ms: int, config: str, version: str, hypothesis: str, target_start_ms: int, target_end_ms: int,
                position: float, probability: float | None, evidence: dict) -> int | None:
        ev = json.dumps(evidence, sort_keys=True, ensure_ascii=False)
        h = hashlib.sha256(f"{config}|{version}|{target_start_ms}|{position}|{probability}|{ev}".encode()).hexdigest()
        if self.db.execute("SELECT 1 FROM previsoes WHERE config = ? AND alvo_inicio_ms = ?", (config, target_start_ms)).fetchone():
            return None  # já registrada (reinício do trabalhador): nada muda
        with self.db:  # INSERT simples: previsão atrasada viola o CHECK e levanta erro
            cur = self.db.execute(
                "INSERT INTO previsoes (registrado_em_ms,config,versao,hipotese,alvo_inicio_ms,alvo_fim_ms,posicao,probabilidade,evidencia,hash)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (now_ms, config, version, hypothesis, target_start_ms, target_end_ms, position, probability, ev, h))
        return cur.lastrowid

    def settle(self, *, now_ms: int, prediction_id: int, gross_return: float, cost: float) -> None:
        with self.db:
            if self.db.execute("SELECT 1 FROM resultados WHERE previsao_id = ?", (prediction_id,)).fetchone():
                return
            self.db.execute("INSERT INTO resultados VALUES (?,?,?,?)", (prediction_id, now_ms, gross_return, cost))

    def pending(self, now_ms: int) -> list[tuple]:
        return self.db.execute("SELECT p.id, p.config, p.alvo_inicio_ms, p.alvo_fim_ms, p.posicao FROM previsoes p "
                               "LEFT JOIN resultados r ON r.previsao_id = p.id WHERE r.previsao_id IS NULL AND p.alvo_fim_ms <= ?",
                               (now_ms,)).fetchall()

    def reports(self, now_ms: int) -> dict:
        row = self.db.execute("SELECT inicio_ms FROM inicio").fetchone()
        if not row:
            return {"estado": "nao_iniciado"}
        start = row[0]
        out = {"inicio_ms": start, "agora_ms": now_ms, "horizontes": {}}
        for name, days in HORIZONS.items():
            end = start + days * DAY_MS
            if now_ms < end:
                out["horizontes"][name] = {"estado": "nao_transcorrido", "faltam_horas": math.ceil((end - now_ms) / 3_600_000)}
                continue
            per = {}
            for config, pos, g, c, prob in self.db.execute(
                    "SELECT p.config, p.posicao, r.retorno_bruto, r.custo, p.probabilidade FROM previsoes p JOIN resultados r ON r.previsao_id = p.id "
                    "WHERE p.alvo_inicio_ms >= ? AND p.alvo_fim_ms <= ?", (start, end)):
                d = per.setdefault(config, {"previsoes": 0, "retorno_liquido": 1.0, "custos": 0.0, "acertos_direcao": 0, "brier": []})
                net = pos * g - c
                d["previsoes"] += 1
                d["retorno_liquido"] *= 1 + net
                d["custos"] += c
                d["acertos_direcao"] += (pos > 0) == (g > 0)
                if prob is not None:
                    d["brier"].append((prob - (1.0 if g > 0 else 0.0)) ** 2)
            for d in per.values():
                d["retorno_liquido_pct"] = (d.pop("retorno_liquido") - 1) * 100
                b = d.pop("brier")
                d["brier"] = sum(b) / len(b) if b else None
            out["horizontes"][name] = {"estado": "concluido", "por_configuracao": per}
        return out
