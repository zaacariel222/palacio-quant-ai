"""Auditoria dos 24 agentes: ablation da porta de decisão e classificação.

A porta atual de decisão (réplica fiel do backend):
  BUY somente se TREND.aligned_up E RSI<70 E GUARDIAN != BLOCK.
A ablation remove um componente por vez e mede, em replay sobre candles
reais, quantas decisões mudam e qual o efeito no resultado simulado.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .arena import run_strategy
from .strategies import Strategy, ema, rsi


def _aligned_up(frame: pd.DataFrame) -> np.ndarray:
    close = frame["close"]
    out = np.ones(len(frame), dtype=bool)
    for factor in (1, 4, 24):
        sampled = close.iloc[::factor]
        up = (ema(sampled, 9) > ema(sampled, 21)).reindex(close.index, method="ffill").fillna(False)
        out &= up.to_numpy()
    return out


class GateVariant(Strategy):
    """Porta de decisão com componentes removíveis (ablation)."""

    def __init__(self, name: str, use_trend: bool = True, use_rsi: bool = True,
                 use_guardian: bool = True, trend_majority: bool = False):
        self.name = name
        self.use_trend, self.use_rsi, self.use_guardian = use_trend, use_rsi, use_guardian
        self.trend_majority = trend_majority
        self.description = f"ablation: trend={use_trend} rsi={use_rsi} guardian={use_guardian}"

    def positions(self, frame):
        close = frame["close"]
        cond = np.ones(len(frame), dtype=bool)
        if self.use_trend:
            if self.trend_majority:
                votes = np.zeros(len(frame))
                for factor in (1, 4, 24):
                    sampled = close.iloc[::factor]
                    up = (ema(sampled, 9) > ema(sampled, 21)).reindex(close.index, method="ffill").fillna(False)
                    votes += up.to_numpy().astype(float)
                cond &= votes >= 2
            else:
                cond &= _aligned_up(frame)
        if self.use_rsi:
            cond &= rsi(close).to_numpy() < 70
        if self.use_guardian:
            # Réplica simplificada do GUARDIAN: bloqueia em volatilidade extrema
            # (ATR% acima de 8%, limite do risk_limits.yaml de produção).
            tr = (frame["high"] - frame["low"]) / close
            atr_pct = tr.rolling(14).mean().to_numpy() * 100
            cond &= ~(atr_pct > 8.0)
        return np.where(cond, 1.0, 0.0)


def ablation_report(frame: pd.DataFrame, symbol: str) -> list[dict]:
    variants = [
        GateVariant("porta_completa"),
        GateVariant("sem_trend", use_trend=False),
        GateVariant("sem_rsi", use_rsi=False),
        GateVariant("sem_guardian", use_guardian=False),
        GateVariant("trend_maioria", trend_majority=True),
        GateVariant("sem_trend_sem_rsi", use_trend=False, use_rsi=False),
    ]
    rows = []
    base_pos = variants[0].positions(frame)
    for v in variants:
        pos = v.positions(frame)
        result = run_strategy(v, frame, symbol)
        rows.append({
            "variant": v.name,
            "buy_candles": int(pos.sum()),
            "buy_share_pct": round(float(pos.mean()) * 100, 2),
            "decisions_changed_vs_base": int((pos != base_pos).sum()),
            "net_return_pct": round(result.net_return_pct, 3),
            "n_trades": result.n_trades,
            "sharpe": round(result.sharpe, 3),
            "max_drawdown_pct": round(result.max_drawdown_pct, 3),
        })
    return rows


# Classificação de inteligência dos 24 agentes (baseada no código do backend:
# implementations.py, llm_providers.py e YAMLs em config/agents/).
AGENT_CLASSIFICATION: dict[str, dict] = {
    "01_atlas": {"name": "ATLAS", "type": "matemática/dados reais", "emits_signal": False},
    "02_oracle": {"name": "ORACLE", "type": "dados reais (RSS) + camada LLM opcional", "emits_signal": False},
    "03_pulse": {"name": "PULSE", "type": "dados reais (Fear&Greed) + LLM opcional", "emits_signal": True},
    "04_leviathan": {"name": "LEVIATHAN", "type": "dados reais (on-chain)", "emits_signal": False},
    "05_macro": {"name": "MACRO", "type": "dados reais (BLS/Treasury)", "emits_signal": False},
    "06_vision": {"name": "VISION", "type": "matemática (EMA/MACD/RSI)", "emits_signal": True},
    "07_trend": {"name": "TREND", "type": "matemática (EMA multiperíodo) — porta de decisão", "emits_signal": True},
    "08_volume": {"name": "VOLUME", "type": "matemática", "emits_signal": False},
    "09_flow": {"name": "FLOW", "type": "matemática", "emits_signal": False},
    "10_levels": {"name": "LEVELS", "type": "matemática", "emits_signal": False},
    "11_einstein": {"name": "EINSTEIN", "type": "matemática/estatística", "emits_signal": False},
    "12_chronos": {"name": "CHRONOS", "type": "matemática (backtest)", "emits_signal": False},
    "13_multiverse": {"name": "MULTIVERSE", "type": "matemática (Monte Carlo)", "emits_signal": True},
    "14_neural": {"name": "NEURAL", "type": "ML real (regressão logística NumPy)", "emits_signal": True},
    "15_guardian": {"name": "GUARDIAN", "type": "regras de risco (veto)", "emits_signal": False},
    "16_capital": {"name": "CAPITAL", "type": "regras/matemática", "emits_signal": False},
    "17_shield": {"name": "SHIELD", "type": "regras/matemática", "emits_signal": False},
    "18_sentinel": {"name": "SENTINEL", "type": "monitoramento (regras)", "emits_signal": False},
    "19_supervisor": {"name": "SUPERVISOR", "type": "síntese + LLM opcional", "emits_signal": False},
    "20_challenger": {"name": "CHALLENGER", "type": "auditoria adversarial + LLM opcional", "emits_signal": False},
    "21_strategist": {"name": "STRATEGIST", "type": "regras (porta TREND+RSI) + LLM opcional", "emits_signal": False},
    "22_magnus": {"name": "MAGNUS", "type": "regras de decisão + LLM opcional", "emits_signal": False},
    "23_executor": {"name": "EXECUTOR", "type": "execução simulada (carteira virtual)", "emits_signal": False},
    "24_auditor": {"name": "AUDITOR", "type": "relatórios + LLM opcional", "emits_signal": False},
}
