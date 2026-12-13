"""Métricas da Quant Arena — Palácio Quant AI / QUANT RESEARCH LAB.

Python puro, somente stdlib. Nenhuma dependência externa, nenhuma rede,
nenhum dado real. Todas as funções operam sobre séries já calculadas
(retornos, equity, trades) e são determinísticas para a mesma entrada.

Convenções:
- Retornos são simples (não log), por período, em fração (ex.: 0.01 = 1%).
- Sharpe/Sortino usam média / desvio-padrão dos retornos por período,
  sem anualização implícita: o chamador informa ``periods_per_year``
  quando quiser anualizar; o padrão é 1 (retorno por período).
- Taxa livre de risco padrão é 0. Não inventar taxa real.
- Intervalo de confiança por bootstrap: reamostragem com replacement,
  ``random.Random(seed)`` fixo — determinístico.
"""

from __future__ import annotations

import math
import random
import statistics
from typing import Sequence


def net_return(equity: Sequence[float]) -> float:
    """Retorno líquido total: equity_final / equity_inicial - 1."""
    if not equity:
        raise ValueError("equity vazia")
    if equity[0] == 0:
        raise ValueError("equity inicial não pode ser zero")
    return equity[-1] / equity[0] - 1.0


def max_drawdown(equity: Sequence[float]) -> float:
    """Drawdown máximo (fração, >= 0). Ex.: 0.20 = queda de 20% do pico."""
    if not equity:
        raise ValueError("equity vazia")
    peak = equity[0]
    worst = 0.0
    for value in equity:
        if value > peak:
            peak = value
        if peak > 0:
            dd = (peak - value) / peak
            if dd > worst:
                worst = dd
    return worst


def win_rate(trades: Sequence[float]) -> float:
    """Taxa de acerto: fração de trades com lucro > 0. Sem trades -> 0.0."""
    if not trades:
        return 0.0
    wins = sum(1 for t in trades if t > 0)
    return wins / len(trades)


def expectancy(trades: Sequence[float]) -> float:
    """Expectativa matemática por trade: média dos resultados dos trades."""
    if not trades:
        return 0.0
    return sum(trades) / len(trades)


def profit_factor(trades: Sequence[float]) -> float:
    """Profit Factor = soma dos lucros / soma dos prejuízos (em módulo).

    Sem prejuízos e com lucros -> inf. Sem trades ou sem lucros -> 0.0.
    """
    if not trades:
        return 0.0
    gross_profit = sum(t for t in trades if t > 0)
    gross_loss = sum(-t for t in trades if t < 0)
    if gross_loss == 0:
        return math.inf if gross_profit > 0 else 0.0
    return gross_profit / gross_loss


def sharpe_ratio(
    returns: Sequence[float],
    risk_free: float = 0.0,
    periods_per_year: float = 1.0,
) -> float:
    """Sharpe = (média - rf) / desvio-padrão, anualizado por sqrt(N).

    Desvio-padrão zero ou série vazia -> 0.0 (não é "sem risco", é
    "não calculável"; o relatório deve registrar isso).
    """
    if len(returns) < 2:
        return 0.0
    excess = [r - risk_free for r in returns]
    sd = statistics.pstdev(excess)
    if sd == 0:
        return 0.0
    return (statistics.fmean(excess) / sd) * math.sqrt(periods_per_year)


def sortino_ratio(
    returns: Sequence[float],
    risk_free: float = 0.0,
    periods_per_year: float = 1.0,
) -> float:
    """Sortino: como Sharpe, mas o denominador usa só retornos negativos."""
    if len(returns) < 2:
        return 0.0
    excess = [r - risk_free for r in returns]
    downside = [min(0.0, r) for r in excess]
    # Desvio downside: raiz da média dos quadrados dos retornos negativos.
    dd_var = sum(x * x for x in downside) / len(excess)
    dd = math.sqrt(dd_var)
    if dd == 0:
        return 0.0
    return (statistics.fmean(excess) / dd) * math.sqrt(periods_per_year)


def returns_from_equity(equity: Sequence[float]) -> list[float]:
    """Retornos simples por período a partir da curva de equity."""
    out: list[float] = []
    for prev, cur in zip(equity, equity[1:]):
        if prev == 0:
            raise ValueError("equity zero no meio da série")
        out.append(cur / prev - 1.0)
    return out


def bootstrap_ci(
    values: Sequence[float],
    confidence: float = 0.95,
    n_boot: int = 1000,
    seed: int = 42,
) -> tuple[float, float]:
    """Intervalo de confiança da média por bootstrap (percentil).

    Determinístico: usa ``random.Random(seed)`` com seed fixo (padrão 42).
    Retorna (limite_inferior, limite_superior). Série vazia -> (0.0, 0.0).
    """
    if not values:
        return (0.0, 0.0)
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence deve estar entre 0 e 1")
    rng = random.Random(seed)
    n = len(values)
    means: list[float] = []
    for _ in range(n_boot):
        sample = [values[rng.randrange(n)] for _ in range(n)]
        means.append(sum(sample) / n)
    means.sort()
    alpha = (1.0 - confidence) / 2.0
    lo_idx = int(alpha * n_boot)
    hi_idx = min(n_boot - 1, int((1.0 - alpha) * n_boot))
    return (means[lo_idx], means[hi_idx])


def summarize(equity: Sequence[float], trades: Sequence[float]) -> dict:
    """Resumo com todas as métricas principais da arena."""
    rets = returns_from_equity(equity)
    return {
        "net_return": net_return(equity),
        "max_drawdown": max_drawdown(equity),
        "win_rate": win_rate(trades),
        "expectancy": expectancy(trades),
        "profit_factor": profit_factor(trades),
        "sharpe": sharpe_ratio(rets),
        "sortino": sortino_ratio(rets),
        "n_trades": len(trades),
        "final_equity": equity[-1] if equity else 0.0,
        "mean_return_ci_95": bootstrap_ci(rets) if rets else (0.0, 0.0),
    }
