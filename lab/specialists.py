"""Oito especialistas de pesquisa (25–32) — atuam só no laboratório.

Módulos determinísticos, sem credenciais, sem execução de operações reais.
Cada especialista lê dados do laboratório e devolve um relatório estruturado.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from . import metrics
from .data import validate_frame


@dataclass
class LabReport:
    specialist: str
    summary: str
    findings: dict = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)


class Sherlock:
    """25 — Investigação das causas dos prejuízos e do WAIT excessivo."""

    def investigate(self, agent_history_db: str | Path, audit_decisions: list[str]) -> LabReport:
        con = sqlite3.connect(f"file:{agent_history_db}?mode=ro", uri=True)
        try:
            cycles = con.execute("SELECT COUNT(DISTINCT cycle_id) FROM agent_history").fetchone()[0]
            total = con.execute("SELECT COUNT(*) FROM agent_history").fetchone()[0]
            no_signal = con.execute("SELECT COUNT(*) FROM agent_history WHERE signal IS NULL").fetchone()[0]
            per_agent = con.execute(
                "SELECT agent_id, SUM(CASE WHEN correct=1 THEN 1 ELSE 0 END), "
                "SUM(CASE WHEN correct IS NOT NULL THEN 1 ELSE 0 END) FROM agent_history "
                "GROUP BY agent_id").fetchall()
        finally:
            con.close()
        wait_frac = audit_decisions.count("WAIT") / len(audit_decisions) if audit_decisions else 0.0
        acc = {a: (c / n if n else None) for a, c, n in per_agent}
        findings = {
            "cycles": cycles, "records": total,
            "records_without_signal_pct": round(100 * no_signal / total, 1) if total else 0,
            "wait_fraction": round(wait_frac, 3),
            "agent_accuracy": {a: (round(v, 3) if v is not None else None) for a, v in acc.items()},
        }
        summary = (
            f"{cycles} ciclos analisados; {findings['records_without_signal_pct']}% dos registros "
            f"não trazem sinal direcional; decisões WAIT = {wait_frac:.0%}. "
            "A porta de decisão depende de um único caminho (alinhamento de tendência + RSI), "
            "sem caminho de venda — causa estrutural do WAIT excessivo.")
        return LabReport("25_SHERLOCK", summary, findings,
                         ["Janela histórica curta (poucos dias); conclusões valem para o regime observado."])


class Darwin:
    """26 — Evolução de estratégias: compara gerações por escore composto."""

    def evaluate_generations(self, arena_rows: list[dict]) -> LabReport:
        ranked = sorted(arena_rows, key=lambda r: r["composite_score"], reverse=True)
        findings = {"ranking": [(r["strategy"], r["composite_score"]) for r in ranked],
                    "overfit_flags": [r["strategy"] for r in arena_rows
                                      if r["train"]["net_return_pct"] > 0 and r["holdout"]["net_return_pct"] < 0]}
        summary = ("Ranking por escore composto (Sharpe, consistência, drawdown, holdout). "
                   f"Sobreajuste suspeito em: {findings['overfit_flags'] or 'nenhuma estratégia'}.")
        return LabReport("26_DARWIN", summary, findings,
                         ["Evolução aqui é seleção experimental; nenhuma estratégia é promovida automaticamente."])


class Argus:
    """27 — Auditoria da qualidade dos dados."""

    def audit(self, frames: dict[str, pd.DataFrame]) -> LabReport:
        findings = {name: validate_frame(f) for name, f in frames.items()}
        bad = {k: v for k, v in findings.items() if v}
        summary = ("Todos os conjuntos íntegros." if not bad
                   else f"Problemas em {len(bad)} conjunto(s): {bad}")
        return LabReport("27_ARGUS", summary, findings,
                         ["Validação estrutural; não detecta erros semânticos da fonte."])


class Tempest:
    """28 — Simulação de crises e cenários extremos (choques sintéticos)."""

    def stress(self, frame: pd.DataFrame, shocks: tuple[float, ...] = (-0.1, -0.2, -0.35)) -> LabReport:
        close = frame["close"].to_numpy(dtype=float)
        base_dd = metrics.max_drawdown(close / close[0])
        findings = {"historical_max_drawdown_pct": round(base_dd * 100, 2), "shocks": {}}
        for shock in shocks:
            shocked = close.copy()
            mid = len(shocked) // 2
            shocked[mid:] *= (1 + shock)
            findings["shocks"][f"{shock:.0%}"] = {
                "resulting_drawdown_pct": round(metrics.max_drawdown(shocked / shocked[0]) * 100, 2),
                "final_change_pct": round(float(shocked[-1] / shocked[0] - 1) * 100, 2),
            }
        return LabReport("28_TEMPEST",
                         "Choques instantâneos aplicados no meio da série para medir sensibilidade.",
                         findings,
                         ["Choques sintéticos não representam crises reais com liquidez reduzida."])


class Regime:
    """29 — Identificação de regimes de mercado (tendência × volatilidade)."""

    def classify(self, frame: pd.DataFrame, window: int = 168) -> LabReport:
        close = frame["close"]
        rets = close.pct_change()
        trend = (close.ewm(span=21, adjust=False).mean() > close.ewm(span=50, adjust=False).mean())
        vol = rets.rolling(window).std()
        vol_med = vol.median()
        labels = []
        for t_up, v in zip(trend, vol):
            if pd.isna(v):
                labels.append("indefinido")
            else:
                labels.append(("alta" if t_up else "baixa") + ("_volatil" if v > vol_med else "_calmo"))
        counts = pd.Series(labels).value_counts(normalize=True).round(3).to_dict()
        return LabReport("29_REGIME", f"Regimes na janela: {counts}",
                         {"regime_share": counts},
                         ["Classificação simples por EMA e volatilidade; regimes reais são mais nuançados."])


class Validator:
    """30 — Validação estatística independente."""

    def validate(self, arena_rows: list[dict]) -> LabReport:
        pvals = [r["train"]["pvalue_vs_zero"] for r in arena_rows]
        sig = metrics.bonferroni(pvals)
        findings = {"bonferroni_significant": {r["strategy"]: bool(s) for r, s in zip(arena_rows, sig)},
                    "holdout_consistent": {r["strategy"]: bool(
                        (r["train"]["net_return_pct"] >= 0) == (r["holdout"]["net_return_pct"] >= 0))
                        for r in arena_rows}}
        summary = ("Significância após correção de Bonferroni e consistência treino×holdout "
                   "calculadas; estratégias sem significância não devem ser promovidas.")
        return LabReport("30_VALIDATOR", summary, findings,
                         ["Amostra pequena limita o poder estatístico; ausência de significância não prova ausência de efeito."])


class Cost:
    """31 — Análise de taxas e custos operacionais."""

    def analyze(self, arena_rows: list[dict]) -> LabReport:
        findings = {r["strategy"]: {"trades": r["train"]["n_trades"],
                                     "costs_usd": r["train"]["total_costs_usd"],
                                     "net_pct": r["train"]["net_return_pct"]} for r in arena_rows}
        worst = max(findings.items(), key=lambda kv: kv[1]["costs_usd"], default=(None, {}))
        summary = (f"Custos de 0,15% por mudança de posição aplicados. Maior custo: "
                   f"{worst[0]} (US$ {worst[1].get('costs_usd', 0):.2f}). "
                   "Estratégias com muitas operações pagam pedágio relevante.")
        return LabReport("31_COST", summary, findings,
                         ["Slippage fixo de 0,05%; em crises o custo real pode ser maior."])


class Judge:
    """32 — Avaliação individual dos 24 agentes (contribuição e redundância)."""

    def judge(self, agent_history_db: str | Path) -> LabReport:
        con = sqlite3.connect(f"file:{agent_history_db}?mode=ro", uri=True)
        try:
            rows = con.execute(
                "SELECT agent_id, cycle_id, signal, correct FROM agent_history "
                "WHERE signal IS NOT NULL").fetchall()
            all_agents = [r[0] for r in con.execute(
                "SELECT DISTINCT agent_id FROM agent_history ORDER BY agent_id")]
        finally:
            con.close()
        signals: dict[str, dict[str, int]] = {}
        correct: dict[str, list[int]] = {}
        for agent, cycle, signal, corr in rows:
            signals.setdefault(agent, {})[cycle] = signal
            if corr is not None:
                correct.setdefault(agent, []).append(corr)
        table = {}
        for agent in all_agents:
            c = correct.get(agent, [])
            acc = float(np.mean(c)) if c else None
            pval = metrics.binomial_pvalue(int(sum(c)), len(c)) if c else None
            table[agent] = {"resolved_signals": len(c),
                            "accuracy": round(acc, 3) if acc is not None else None,
                            "pvalue": round(pval, 4) if pval is not None else None,
                            "emits_signal": agent in signals}
        # redundância: correlação de sinais entre agentes emissores
        emitters = [a for a in all_agents if a in signals]
        redundant = []
        cycles = sorted({c for s in signals.values() for c in s})
        for i, a in enumerate(emitters):
            for b in emitters[i + 1:]:
                pairs = [(signals[a][c], signals[b][c]) for c in cycles
                         if c in signals[a] and c in signals[b]]
                if len(pairs) >= 10:
                    corr = float(np.corrcoef([p[0] for p in pairs], [p[1] for p in pairs])[0, 1])
                    if abs(corr) > 0.9:
                        redundant.append((a, b, round(corr, 3)))
        findings = {"agents": table, "redundant_pairs_abs_corr_gt_0.9": redundant,
                    "agents_without_signal": [a for a in all_agents if a not in signals]}
        summary = (f"{len(emitters)} de {len(all_agents)} agentes emitem sinal direcional; "
                   f"pares redundantes (|corr|>0,9): {redundant or 'nenhum'}.")
        return LabReport("32_JUDGE", summary, findings,
                         ["Acurácia medida contra o próximo preço resolvido pelo sistema; horizonte curto e janela pequena."])


ALL_SPECIALISTS = [Sherlock(), Darwin(), Argus(), Tempest(), Regime(), Validator(), Cost(), Judge()]
