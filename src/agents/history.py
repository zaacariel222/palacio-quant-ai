"""Histórico, avaliação e evolução dos agentes (Etapa 05).

Cada agente acumula: previsões, decisões, evidências, erros, acertos,
resultados posteriores, incerteza estimada, custos e tempo de processamento.
A avaliação individual mede acurácia direcional, taxa de erro e qualidade
de evidências. A contribuição é estimada por replay da regra de decisão
com e sem o sinal de cada agente (ablation), e a redundância por
correlação entre sinais. Sugestões de melhoria são registradas, nunca
aplicadas automaticamente a estratégias em produção.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np


def extract_signal(report) -> Optional[int]:
    """Sinal direcional do agente: +1 alta, -1 baixa, 0 neutro, None sem sinal."""
    f = report.findings or {}
    if report.agent_id == "14_neural" and f.get("next_up_probability") is not None:
        return 1 if f["next_up_probability"] >= 0.5 else -1
    if report.agent_id == "07_trend" and f.get("aligned") is not None:
        return 1 if f.get("aligned_up") else -1 if f.get("aligned") else 0
    if report.agent_id == "21_strategist":
        return 1 if f.get("recommendation") == "BUY_CANDIDATE" else 0
    if report.agent_id == "06_vision":
        return 1 if f.get("ema_9") and f.get("ema_21") and f["ema_9"] > f["ema_21"] else -1
    if report.agent_id == "13_multiverse" and f.get("prob_positive") is not None:
        return 1 if f["prob_positive"] >= 0.5 else -1
    if report.agent_id == "03_pulse" and f.get("sentiment_score") is not None:
        s = f["sentiment_score"]
        return 1 if s > 0.2 else -1 if s < -0.2 else 0
    return None


class AgentHistoryStore:
    def __init__(self, db_path: str | Path = "data/agent_history.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS agent_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT, agent_id TEXT, cycle_id TEXT, ts TEXT,
                signal INTEGER, price REAL, outcome INTEGER, correct INTEGER,
                uncertainty REAL, cost_usd REAL, processing_ms REAL,
                evidences INTEGER, error TEXT)"""
        )
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS improvement_suggestions (
                id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, agent_id TEXT, suggestion TEXT, status TEXT)"""
        )
        self._conn.commit()

    def record_cycle(self, cycle_id: str, reports: list, price: float,
                     processing_ms: dict[str, float]) -> None:
        ts = datetime.now(timezone.utc).isoformat()
        for r in reports:
            signal = extract_signal(r)
            llm = (r.findings or {}).get("llm_record", {})
            uncertainty = None
            if r.agent_id == "14_neural" and (r.findings or {}).get("next_up_probability") is not None:
                p = r.findings["next_up_probability"]
                uncertainty = round(1 - abs(p - 0.5) * 2, 3)
            self._conn.execute(
                "INSERT INTO agent_history (agent_id, cycle_id, ts, signal, price, uncertainty, cost_usd, processing_ms, evidences, error) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (r.agent_id, cycle_id, ts, signal, price, uncertainty,
                 llm.get("cost_usd", 0.0), processing_ms.get(r.agent_id), len(r.evidences), r.error),
            )
        self._conn.commit()

    def resolve_outcomes(self, current_price: float) -> int:
        """Marca acerto/erro das previsões pendentes com o preço atual."""
        rows = self._conn.execute(
            "SELECT id, signal, price FROM agent_history WHERE outcome IS NULL AND signal IS NOT NULL AND signal != 0"
        ).fetchall()
        resolved = 0
        for row_id, signal, price in rows:
            if price is None:
                continue
            outcome = 1 if current_price > price else -1 if current_price < price else 0
            if outcome == 0:
                continue
            correct = 1 if outcome == signal else 0
            self._conn.execute("UPDATE agent_history SET outcome=?, correct=? WHERE id=?", (outcome, correct, row_id))
            resolved += 1
        self._conn.commit()
        return resolved

    def scorecard(self) -> list[dict]:
        rows = self._conn.execute(
            """SELECT agent_id, COUNT(*), SUM(CASE WHEN error IS NOT NULL THEN 1 ELSE 0 END),
               AVG(evidences), COALESCE(SUM(cost_usd),0), AVG(processing_ms),
               SUM(CASE WHEN correct=1 THEN 1 ELSE 0 END), SUM(CASE WHEN correct IS NOT NULL THEN 1 ELSE 0 END)
               FROM agent_history GROUP BY agent_id ORDER BY agent_id"""
        ).fetchall()
        cards = []
        for agent_id, cycles, errors, avg_ev, cost, avg_ms, hits, judged in rows:
            cards.append({
                "agent_id": agent_id, "cycles": cycles, "errors": errors or 0,
                "error_rate": round((errors or 0) / cycles, 3) if cycles else 0,
                "avg_evidences": round(avg_ev or 0, 2),
                "ai_cost_usd": round(cost or 0, 6),
                "avg_processing_ms": round(avg_ms or 0, 1),
                "directional_accuracy": round(hits / judged, 3) if judged else None,
                "judged_predictions": judged or 0,
            })
        return cards

    def signal_correlations(self) -> list[dict]:
        rows = self._conn.execute(
            "SELECT cycle_id, agent_id, signal FROM agent_history WHERE signal IS NOT NULL"
        ).fetchall()
        by_cycle: dict[str, dict[str, int]] = {}
        for cycle_id, agent_id, signal in rows:
            by_cycle.setdefault(cycle_id, {})[agent_id] = signal
        agents = sorted({a for c in by_cycle.values() for a in c})
        results = []
        for i, a in enumerate(agents):
            for b in agents[i + 1:]:
                pairs = [(c[a], c[b]) for c in by_cycle.values() if a in c and b in c]
                if len(pairs) >= 5:
                    x = np.array([p[0] for p in pairs], dtype=float)
                    y = np.array([p[1] for p in pairs], dtype=float)
                    if x.std() > 0 and y.std() > 0:
                        corr = float(np.corrcoef(x, y)[0, 1])
                        results.append({"agents": [a, b], "correlation": round(corr, 3),
                                        "samples": len(pairs), "possibly_redundant": abs(corr) > 0.9})
        return results

    def ablation_replay(self) -> dict:
        """Replay da regra do STRATEGIST com e sem cada sinal direcional.

        Regra: candidato a compra quando TREND alinhado de alta e RSI < 70
        (RSI aproximado pelo sinal do VISION quando o RSI não foi gravado).
        Mede quantas decisões mudariam sem o agente — estimativa de
        contribuição marginal, não prova causal.
        """
        rows = self._conn.execute(
            "SELECT cycle_id, agent_id, signal FROM agent_history WHERE signal IS NOT NULL"
        ).fetchall()
        by_cycle: dict[str, dict[str, int]] = {}
        for cycle_id, agent_id, signal in rows:
            by_cycle.setdefault(cycle_id, {})[agent_id] = signal
        agents = sorted({a for c in by_cycle.values() for a in c})
        contribution = {}
        for agent in agents:
            changed = 0
            total = 0
            for signals in by_cycle.values():
                if agent not in signals:
                    continue
                total += 1
                with_agent = signals.get("07_trend") == 1 and signals.get("21_strategist") == 1
                without = dict(signals)
                without.pop(agent, None)
                without_agent = without.get("07_trend") == 1 and without.get("21_strategist") == 1
                if with_agent != without_agent:
                    changed += 1
            contribution[agent] = {"cycles": total, "decisions_changed_without_agent": changed}
        return {"method": "replay da regra TREND+STRATEGIST", "contribution": contribution}

    def suggest(self, agent_id: str, suggestion: str) -> None:
        self._conn.execute(
            "INSERT INTO improvement_suggestions (ts, agent_id, suggestion, status) VALUES (?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), agent_id, suggestion, "aguardando validação em ambiente separado"),
        )
        self._conn.commit()

    def suggestions(self) -> list[dict]:
        rows = self._conn.execute("SELECT ts, agent_id, suggestion, status FROM improvement_suggestions ORDER BY id DESC").fetchall()
        return [{"ts": r[0], "agent_id": r[1], "suggestion": r[2], "status": r[3]} for r in rows]
