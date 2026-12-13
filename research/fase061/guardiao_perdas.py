"""Fase 06.1 — departamento experimental contra prejuízos.

Recebe a série de retornos diários líquidos de uma estratégia (histórico de referência + período recente)
e devolve o estado: "consistente", "em_alerta" ou "deteriorada", com cada verificação explicada.
Somente diagnóstico: não desliga, não altera e não promove estratégia; a decisão é do proprietário.

Verificações:
- sequencia_de_perdas: maior sequência recente vs percentil 99 em 10 mil reamostragens da referência;
- deterioracao: CUSUM unilateral da média (queda de desempenho persistente);
- mudanca_de_distribuicao: Kolmogorov-Smirnov (duas amostras) entre referência e recente, p por permutação;
- correlacao_excessiva: correlação com outras estratégias acompanhadas > 0,8;
- aumento_de_custos: custo médio por operação recente > 1,5 × o da referência;
- instabilidade: desvio do Sharpe em janelas de 30 dias > 2 × o da referência;
- divergencia_simulacao: |retorno simulado − retorno observado no teste prospectivo| médio > tolerância;
- degradacao_de_previsao: Brier recente > Brier da referência + 0,02 (se houver probabilidades).
"""
from __future__ import annotations

import numpy as np

SEED = 20261213


def longest_losing_streak(x: np.ndarray) -> int:
    best = cur = 0
    for v in x:
        cur = cur + 1 if v < 0 else 0
        best = max(best, cur)
    return best


def ks_stat(a: np.ndarray, b: np.ndarray) -> float:
    grid = np.sort(np.r_[a, b])
    fa = np.searchsorted(np.sort(a), grid, side="right") / len(a)
    fb = np.searchsorted(np.sort(b), grid, side="right") / len(b)
    return float(np.max(np.abs(fa - fb)))


def cusum_down(x: np.ndarray, mu0: float, sd0: float, k: float = 0.5, h: float = 5.0) -> bool:
    s = 0.0
    for v in (x - mu0) / (sd0 + 1e-12):
        s = min(0.0, s + v + k)
        if s < -h:
            return True
    return False


def rolling_sharpe(x: np.ndarray, n: int = 30) -> np.ndarray:
    if len(x) < n:
        return np.array([])
    w = np.lib.stride_tricks.sliding_window_view(x, n)
    return w.mean(1) / (w.std(1) + 1e-12) * np.sqrt(365)


def diagnose(ref: np.ndarray, recent: np.ndarray, *, others: dict[str, np.ndarray] | None = None,
             cost_ref: float | None = None, cost_recent: float | None = None,
             sim_vs_obs: np.ndarray | None = None, tolerance: float = 0.002,
             brier_ref: float | None = None, brier_recent: float | None = None) -> dict:
    rng = np.random.default_rng(SEED)
    checks: dict[str, dict] = {}
    streaks = [longest_losing_streak(rng.choice(ref, len(recent))) for _ in range(10_000)] if len(ref) and len(recent) else [0]
    lim = float(np.quantile(streaks, 0.99))
    s = longest_losing_streak(recent)
    checks["sequencia_de_perdas"] = {"alerta": s > lim, "observado": s, "limite_p99": lim}
    checks["deterioracao"] = {"alerta": cusum_down(recent, ref.mean(), ref.std()), "media_ref": float(ref.mean()), "media_recente": float(recent.mean())}
    d = ks_stat(ref, recent)
    pooled = np.r_[ref, recent]
    perm = [ks_stat(*np.split(rng.permutation(pooled), [len(ref)])) for _ in range(2000)]
    p = (np.sum(np.array(perm) >= d) + 1) / 2001
    checks["mudanca_de_distribuicao"] = {"alerta": p < 0.01, "ks": d, "p": float(p)}
    if others:
        cor = {k: float(np.corrcoef(recent[-len(o):], o[-len(recent):])[0, 1]) for k, o in others.items() if min(len(o), len(recent)) > 10}
        checks["correlacao_excessiva"] = {"alerta": any(c > 0.8 for c in cor.values()), "correlacoes": cor}
    if cost_ref is not None and cost_recent is not None:
        checks["aumento_de_custos"] = {"alerta": cost_recent > 1.5 * cost_ref, "ref": cost_ref, "recente": cost_recent}
    rs_ref, rs_rec = rolling_sharpe(ref), rolling_sharpe(recent)
    if len(rs_ref) and len(rs_rec):
        checks["instabilidade"] = {"alerta": rs_rec.std() > 2 * rs_ref.std(), "desvio_ref": float(rs_ref.std()), "desvio_recente": float(rs_rec.std())}
    if sim_vs_obs is not None and len(sim_vs_obs):
        m = float(np.mean(np.abs(sim_vs_obs)))
        checks["divergencia_simulacao"] = {"alerta": m > tolerance, "divergencia_media": m, "tolerancia": tolerance}
    if brier_ref is not None and brier_recent is not None:
        checks["degradacao_de_previsao"] = {"alerta": brier_recent > brier_ref + 0.02, "brier_ref": brier_ref, "brier_recente": brier_recent}
    n = sum(c["alerta"] for c in checks.values())
    state = "consistente" if n == 0 else ("em_alerta" if n == 1 else "deteriorada")
    return {"estado": state, "alertas": n, "verificacoes": checks}
