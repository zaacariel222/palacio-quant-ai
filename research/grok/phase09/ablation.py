"""Ferramenta de ablation. Aceita sinais externos por agente.

Sem dados individuais, retorna impedimento.
"""
from __future__ import annotations

from typing import Mapping

import numpy as np

from metrics_v2 import compute_metrics_v2


def ablation(
    returns: np.ndarray,
    agent_signals: Mapping[str, np.ndarray],
) -> dict:
    """Compara cada agente isolado e a combinação."""
    if not agent_signals:
        return {"error": "sem sinais de agentes", "status": "bloqueado"}
    results = {}
    for name, sig in agent_signals.items():
        m = compute_metrics_v2(returns, sig)
        results[name] = {"net_pnl": m.net_pnl, "sharpe": m.sharpe, "trades": m.closed_trades}
    # Combinação: média dos sinais
    stacked = np.stack(list(agent_signals.values()))
    combined = np.sign(stacked.mean(axis=0))
    m_all = compute_metrics_v2(returns, combined)
    results["_combined"] = {"net_pnl": m_all.net_pnl, "sharpe": m_all.sharpe}
    return results
