"""REGIME (29) — Comportamentos de mercado. Quant Research Lab, Fase 05.2.

Missão (AGENT_AUDIT.md §6.3): classificar o regime de mercado em cada
janela e medir como cada agente/estratégia se comporta em cada regime.

Regimes: "tendencia_alta" | "tendencia_baixa" | "lateral" |
"volatil" | "crise".

Guardrails: regime é DESCRIÇÃO, não previsão — nunca afirmar que o
regime "vai continuar". A classificação usa só a janela fornecida
(com atraso declarado: janela mínima de 30 candles) e devolve
confiança explícita (fração de indicadores concordantes).

Indicadores da janela (sobre fechamentos):
- tendência: SMA(10) vs SMA(30) e inclinação da regressão linear.
- volatilidade: desvio-padrão dos retornos e ATR/preço aproximado
  (média de |close - close anterior| / close).
- crise: drawdown dentro da janela >= 15% OU volatilidade extrema.

Ordem de decisão: crise > volatil > tendência (alta/baixa) > lateral.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field

REGIMES = ("tendencia_alta", "tendencia_baixa", "lateral", "volatil", "crise")
MIN_CANDLES = 30
CRISIS_DD = 0.15
CRISIS_VOL = 0.06  # desvio-padrão diário dos retornos (fração)
VOLATILE_VOL = 0.03
TREND_THRESHOLD = 0.02  # SMA10 vs SMA30, em fração


@dataclass
class RegimeClassification:
    regime: str
    confidence: float  # 0..1, fração de indicadores concordantes
    indicators: dict
    window_start: int
    window_end: int
    note: str = ("Regime é descrição da janela, não previsão de "
                 "continuidade.")


def _sma(values: list[float], period: int) -> float:
    return sum(values[-period:]) / period


def _slope(values: list[float]) -> float:
    n = len(values)
    xs = list(range(n))
    mx = (n - 1) / 2.0
    my = sum(values) / n
    num = sum((x - mx) * (v - my) for x, v in zip(xs, values))
    den = sum((x - mx) ** 2 for x in xs)
    return num / den if den else 0.0


def classify(closes: list[float], window_start: int = 0,
             window_end: int | None = None) -> RegimeClassification:
    """Classifica o regime de uma janela de fechamentos."""
    if not isinstance(closes, list) or len(closes) < MIN_CANDLES:
        raise ValueError(f"closes precisa de ao menos {MIN_CANDLES} pontos")
    if any((not isinstance(c, (int, float))) or c <= 0 for c in closes):
        raise ValueError("todos os fechamentos devem ser números > 0")
    if window_end is None:
        window_end = len(closes)
    if not (0 <= window_start < window_end <= len(closes)):
        raise ValueError("janela inválida")
    window = [float(c) for c in closes[window_start:window_end]]
    if len(window) < MIN_CANDLES:
        raise ValueError(f"janela precisa de ao menos {MIN_CANDLES} pontos")

    rets = [window[i + 1] / window[i] - 1 for i in range(len(window) - 1)]
    vol = statistics.pstdev(rets) if len(rets) >= 2 else 0.0
    atr_pct = statistics.fmean(
        [abs(window[i + 1] - window[i]) / window[i]
         for i in range(len(window) - 1)])
    sma10 = _sma(window, 10)
    sma30 = _sma(window, 30)
    trend_gap = (sma10 - sma30) / sma30
    slope = _slope(window)
    slope_pct = slope / window[-1] * len(window)  # variação total implícita
    peak = window[0]
    worst_dd = 0.0
    for v in window:
        peak = max(peak, v)
        worst_dd = max(worst_dd, (peak - v) / peak)

    # Votos de 4 indicadores: tendência (gap + inclinação), vol, crise.
    votes = {"crise": 0, "volatil": 0, "tendencia_alta": 0,
             "tendencia_baixa": 0, "lateral": 0}
    if worst_dd >= CRISIS_DD or vol >= CRISIS_VOL:
        votes["crise"] += 1
    if vol >= VOLATILE_VOL:
        votes["volatil"] += 1
    if trend_gap > TREND_THRESHOLD and slope > 0:
        votes["tendencia_alta"] += 1
    elif trend_gap < -TREND_THRESHOLD and slope < 0:
        votes["tendencia_baixa"] += 1
    else:
        votes["lateral"] += 1
    # A inclinação sozinha conta como segundo voto de tendência.
    if slope_pct > TREND_THRESHOLD and slope > 0:
        votes["tendencia_alta"] += 1
    elif slope_pct < -TREND_THRESHOLD and slope < 0:
        votes["tendencia_baixa"] += 1

    if votes["crise"] >= 1:
        regime, agree = "crise", 1 + votes["crise"]
    elif votes["volatil"] >= 1 and abs(trend_gap) <= TREND_THRESHOLD:
        regime, agree = "volatil", 1 + votes["volatil"]
    elif votes["tendencia_alta"] >= 1:
        regime, agree = "tendencia_alta", votes["tendencia_alta"]
    elif votes["tendencia_baixa"] >= 1:
        regime, agree = "tendencia_baixa", votes["tendencia_baixa"]
    else:
        regime, agree = "lateral", votes["lateral"]
    total_votes = 4
    confidence = round(min(1.0, agree / total_votes), 2)
    return RegimeClassification(
        regime=regime, confidence=confidence,
        indicators={
            "volatility_std": round(vol, 6),
            "atr_pct": round(atr_pct, 6),
            "sma10_vs_sma30_pct": round(trend_gap, 6),
            "slope_pct": round(slope_pct, 6),
            "max_drawdown_in_window": round(worst_dd, 6),
        },
        window_start=window_start, window_end=window_end)


def classify_series(closes: list[float], window: int = 30,
                    step: int = 30) -> list[RegimeClassification]:
    """Classifica janelas sucessivas (não sobrepostas por omissão) e
    devolve também as transições entre elas."""
    if window < MIN_CANDLES:
        raise ValueError(f"window precisa de ao menos {MIN_CANDLES}")
    if step < 1:
        raise ValueError("step deve ser >= 1")
    out = []
    for start in range(0, len(closes) - window + 1, step):
        out.append(classify(closes, start, start + window))
    if not out:
        raise ValueError("série curta demais para uma janela completa")
    return out


def transitions(classifications: list[RegimeClassification]) -> list[dict]:
    """Lista as transições de regime entre classificações sucessivas."""
    if not classifications:
        raise ValueError("classifications vazia")
    out = []
    for prev, cur in zip(classifications, classifications[1:]):
        if prev.regime != cur.regime:
            out.append({
                "from": prev.regime, "to": cur.regime,
                "at_window_start": cur.window_start,
                "confidence": cur.confidence,
            })
    return out
