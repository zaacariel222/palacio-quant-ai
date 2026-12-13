"""Fase 06 — memória persistente da pesquisa (SQLite, biblioteca padrão).

Registra hipóteses, experimentos, resultados, decisões e erros. Regras gravadas no próprio banco:
- somente acréscimo: gatilhos recusam UPDATE e DELETE em todas as tabelas;
- nenhum registro pode marcar promoção para produção (CHECK promovida = 0);
- os pesquisadores consultam o histórico (ja_testado, licoes) para não repetir configurações já rejeitadas,
  mas nada aqui altera estratégia, limite de risco ou configuração do sistema operacional.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from pathlib import Path

DEFAULT = Path(__file__).resolve().parent / "runtime" / "memoria.sqlite"
TABLES = ("hipoteses", "experimentos", "resultados", "decisoes", "erros", "veredito_hipoteses", "contexto_mercado", "versoes")

SCHEMA = """
CREATE TABLE IF NOT EXISTS hipoteses (
  id INTEGER PRIMARY KEY, ts REAL NOT NULL, codigo TEXT NOT NULL UNIQUE, texto TEXT NOT NULL,
  criterio TEXT NOT NULL, origem TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS experimentos (
  id INTEGER PRIMARY KEY, ts REAL NOT NULL, config_hash TEXT NOT NULL, config TEXT NOT NULL,
  segmento TEXT NOT NULL, hipotese TEXT, autor TEXT NOT NULL, promovida INTEGER NOT NULL DEFAULT 0 CHECK (promovida = 0));
CREATE TABLE IF NOT EXISTS resultados (
  id INTEGER PRIMARY KEY, ts REAL NOT NULL, experimento_id INTEGER NOT NULL REFERENCES experimentos(id),
  veredito TEXT NOT NULL CHECK (veredito IN ('aprovada_para_teste_prospectivo','rejeitada','inconclusiva','sem_holdout','nao_executado')),
  metricas TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS decisoes (
  id INTEGER PRIMARY KEY, ts REAL NOT NULL, autor TEXT NOT NULL, decisao TEXT NOT NULL, motivo TEXT NOT NULL,
  requer_proprietario INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS erros (
  id INTEGER PRIMARY KEY, ts REAL NOT NULL, origem TEXT NOT NULL, erro TEXT NOT NULL, licao TEXT);
CREATE TABLE IF NOT EXISTS veredito_hipoteses (
  id INTEGER PRIMARY KEY, ts REAL NOT NULL, codigo TEXT NOT NULL,
  veredito TEXT NOT NULL CHECK (veredito IN ('rejeitada','nao_rejeitada','inconclusiva')), motivo TEXT NOT NULL, evidencia TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS contexto_mercado (
  id INTEGER PRIMARY KEY, ts REAL NOT NULL, segmento TEXT NOT NULL, ativo TEXT NOT NULL, descricao TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS versoes (
  id INTEGER PRIMARY KEY, ts REAL NOT NULL, componente TEXT NOT NULL, commit_git TEXT NOT NULL, descricao TEXT NOT NULL);
"""


def _guards(table: str) -> str:
    return (f"CREATE TRIGGER IF NOT EXISTS {table}_sem_update BEFORE UPDATE ON {table} "
            f"BEGIN SELECT RAISE(ABORT, 'memória somente-acréscimo'); END;"
            f"CREATE TRIGGER IF NOT EXISTS {table}_sem_delete BEFORE DELETE ON {table} "
            f"BEGIN SELECT RAISE(ABORT, 'memória somente-acréscimo'); END;")


def config_hash(config: dict) -> str:
    return hashlib.sha256(json.dumps(config, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


class Memory:
    def __init__(self, path: Path | str = DEFAULT):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(SCHEMA + "".join(_guards(t) for t in TABLES))

    def close(self) -> None:
        self.db.close()

    # ---- escrita (somente acréscimo)
    def hypothesis(self, code: str, text: str, criterion: str, origin: str) -> None:
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO hipoteses (ts,codigo,texto,criterio,origem) VALUES (?,?,?,?,?)",
                            (time.time(), code, text, criterion, origin))

    def experiment(self, config: dict, segment: str, author: str, hypothesis: str | None = None) -> int:
        with self.db:
            cur = self.db.execute(
                "INSERT INTO experimentos (ts,config_hash,config,segmento,hipotese,autor) VALUES (?,?,?,?,?,?)",
                (time.time(), config_hash(config), json.dumps(config, sort_keys=True, ensure_ascii=False), segment, hypothesis, author))
        return int(cur.lastrowid)

    def result(self, experiment_id: int, verdict: str, metrics: dict) -> None:
        with self.db:
            self.db.execute("INSERT INTO resultados (ts,experimento_id,veredito,metricas) VALUES (?,?,?,?)",
                            (time.time(), experiment_id, verdict, json.dumps(metrics, ensure_ascii=False, default=float)))

    def decision(self, author: str, decision: str, reason: str) -> None:
        """Toda decisão registrada aqui exige o proprietário para virar mudança real (requer_proprietario = 1)."""
        with self.db:
            self.db.execute("INSERT INTO decisoes (ts,autor,decisao,motivo) VALUES (?,?,?,?)", (time.time(), author, decision, reason))

    def error(self, origin: str, error: str, lesson: str | None = None) -> None:
        with self.db:
            self.db.execute("INSERT INTO erros (ts,origem,erro,licao) VALUES (?,?,?,?)", (time.time(), origin, error, lesson))

    def hypothesis_verdict(self, code: str, verdict: str, reason: str, evidence: str) -> None:
        with self.db:
            self.db.execute("INSERT INTO veredito_hipoteses (ts,codigo,veredito,motivo,evidencia) VALUES (?,?,?,?,?)",
                            (time.time(), code, verdict, reason, evidence))

    def market_context(self, segment: str, asset: str, description: str) -> None:
        with self.db:
            self.db.execute("INSERT INTO contexto_mercado (ts,segmento,ativo,descricao) VALUES (?,?,?,?)", (time.time(), segment, asset, description))

    def version(self, component: str, commit: str, description: str) -> None:
        with self.db:
            self.db.execute("INSERT INTO versoes (ts,componente,commit_git,descricao) VALUES (?,?,?,?)", (time.time(), component, commit, description))

    def winners_and_losers(self) -> dict:
        """Estratégias por veredito, com os critérios que falharam (motivo da rejeição)."""
        out = {"aprovadas": [], "rejeitadas": []}
        for config, verdict, metrics in self.db.execute(
                "SELECT e.config, r.veredito, r.metricas FROM experimentos e JOIN resultados r ON r.experimento_id = e.id"):
            c, m = json.loads(config), json.loads(metrics)
            item = {**c, "falhou_em": [k for k, ok in m.items() if ok is False]}
            (out["aprovadas"] if verdict.startswith("aprovada") else out["rejeitadas"]).append(item)
        return out

    def promote(self, *_args) -> None:
        raise PermissionError("promoção para produção não é feita pela memória nem pelos pesquisadores: decisão do proprietário")

    # ---- leitura (aprendizado)
    def already_tested(self, config: dict, segment: str) -> list[str]:
        """Vereditos anteriores para a mesma configuração e segmento (evita repetir e evita reusar o holdout)."""
        rows = self.db.execute(
            "SELECT r.veredito FROM experimentos e JOIN resultados r ON r.experimento_id = e.id "
            "WHERE e.config_hash = ? AND e.segmento = ? ORDER BY r.id", (config_hash(config), segment)).fetchall()
        return [r[0] for r in rows]

    def lessons(self) -> dict:
        """Resumo para os pesquisadores: taxa de rejeição por família e erros com lição registrada."""
        fam = {}
        for config, verdict in self.db.execute(
                "SELECT e.config, r.veredito FROM experimentos e JOIN resultados r ON r.experimento_id = e.id"):
            f = json.loads(config).get("familia", "?")
            fam.setdefault(f, {"total": 0, "rejeitadas": 0})
            fam[f]["total"] += 1
            fam[f]["rejeitadas"] += verdict == "rejeitada"
        errs = [dict(origem=o, erro=e, licao=l) for o, e, l in self.db.execute("SELECT origem, erro, licao FROM erros WHERE licao IS NOT NULL")]
        return {"por_familia": fam, "erros_com_licao": errs}

    def counts(self) -> dict:
        return {t: self.db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES}
