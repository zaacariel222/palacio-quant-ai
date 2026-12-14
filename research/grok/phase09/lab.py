"""FASE 09 — Laboratório de alta performance quantitativa.

Experimentos executáveis e reproduzíveis. Simulação apenas.
Não altera o motor de risco oficial. Não executa operações reais.

Foco: retorno líquido após custos realistas, não métricas isoladas.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np

# Custos realistas para crypto (spread + fees + slippage)
COST_PER_TRADE = 0.003  # 0.30%


@dataclass
class Result:
    name: str
    gross_return: float
    net_return: float
    max_drawdown: float
    win_rate: float
    profit_factor: float
    expectancy: float
    sharpe: float
    sortino: float
    costs: float
    n_trades: int
    exposure: float
    n_obs: int


def _metrics(returns: np.ndarray, signals: np.ndarray, cost: float = COST_PER_TRADE) -> Result:
    """Calcula métricas líquidas a partir de retornos e sinais (+1/0/-1)."""
    r = np.asarray(returns, dtype=float)
    s = np.asarray(signals, dtype=float)
    n = len(r)
    # Posição defasada (evita look-ahead)
    pos = np.zeros(n)
    pos[1:] = s[:-1]
    # Custos nas mudanças de posição
    changes = np.abs(np.diff(pos, prepend=0))
    trade_costs = changes * cost
    net = pos * r - trade_costs
    gross = pos * r

    equity = np.cumprod(1 + net)
    peak = np.maximum.accumulate(equity)
    dd = (equity - peak) / np.maximum(peak, 1e-12)
    max_dd = float(np.min(dd))

    wins = net[net > 0]
    losses = net[net < 0]
    win_rate = float(len(wins) / max(len(wins) + len(losses), 1))
    pf = float(wins.sum() / max(-losses.sum(), 1e-12)) if len(losses) else float("inf")
    expectancy = float(net.mean()) if n else 0.0

    std = float(net.std(ddof=1)) if n > 1 else 0.0
    sharpe = float(net.mean() / std * np.sqrt(252)) if std > 0 else 0.0
    downside = net[net < 0]
    dstd = float(downside.std(ddof=1)) if len(downside) > 1 else 0.0
    sortino = float(net.mean() / dstd * np.sqrt(252)) if dstd > 0 else 0.0

    n_trades = int(changes.sum())
    exposure = float(np.mean(np.abs(pos)))

    return Result(
        name="",
        gross_return=float(gross.sum()),
        net_return=float(net.sum()),
        max_drawdown=max_dd,
        win_rate=win_rate,
        profit_factor=pf,
        expectancy=expectancy,
        sharpe=sharpe,
        sortino=sortino,
        costs=float(trade_costs.sum()),
        n_trades=n_trades,
        exposure=exposure,
        n_obs=n,
    )


def _regime_data(n: int = 1000, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    """Gera preços com regimes (tendência / range / alta vol)."""
    rng = np.random.default_rng(seed)
    regimes = np.zeros(n, dtype=int)
    # 0=trend up, 1=range, 2=trend down, 3=high vol
    block = n // 4
    regimes[:block] = 0
    regimes[block : 2 * block] = 1
    regimes[2 * block : 3 * block] = 2
    regimes[3 * block :] = 3

    rets = np.zeros(n)
    for i in range(n):
        if regimes[i] == 0:
            rets[i] = rng.normal(0.0008, 0.012)
        elif regimes[i] == 1:
            rets[i] = rng.normal(0.0, 0.008)
        elif regimes[i] == 2:
            rets[i] = rng.normal(-0.0006, 0.012)
        else:
            rets[i] = rng.normal(0.0, 0.025)
    return rets, regimes


# --- Estratégias simples ---

def strategy_buy_hold(rets: np.ndarray) -> np.ndarray:
    return np.ones(len(rets))


def strategy_cash(rets: np.ndarray) -> np.ndarray:
    return np.zeros(len(rets))


def strategy_momentum(rets: np.ndarray, lookback: int = 20) -> np.ndarray:
    s = np.zeros(len(rets))
    for i in range(lookback, len(rets)):
        s[i] = 1.0 if rets[i - lookback : i].sum() > 0 else -1.0
    return s


def strategy_mean_reversion(rets: np.ndarray, lookback: int = 20) -> np.ndarray:
    s = np.zeros(len(rets))
    for i in range(lookback, len(rets)):
        z = (rets[i] - rets[i - lookback : i].mean()) / max(rets[i - lookback : i].std(), 1e-8)
        s[i] = -1.0 if z > 1.5 else (1.0 if z < -1.5 else 0.0)
    return s


def strategy_breakout(rets: np.ndarray, lookback: int = 20) -> np.ndarray:
    s = np.zeros(len(rets))
    prices = np.cumprod(1 + rets)
    for i in range(lookback, len(rets)):
        hi = prices[i - lookback : i].max()
        lo = prices[i - lookback : i].min()
        if prices[i] > hi:
            s[i] = 1.0
        elif prices[i] < lo:
            s[i] = -1.0
    return s


def strategy_vol_filter(rets: np.ndarray, lookback: int = 20, thresh: float = 0.02) -> np.ndarray:
    s = np.zeros(len(rets))
    for i in range(lookback, len(rets)):
        vol = rets[i - lookback : i].std()
        mom = rets[i - lookback : i].sum()
        if vol < thresh:
            s[i] = 1.0 if mom > 0 else -1.0
    return s


def strategy_regime_adaptive(rets: np.ndarray, regimes: np.ndarray) -> np.ndarray:
    """Usa o regime verdadeiro (oracle) — limite superior de adaptação."""
    s = np.zeros(len(rets))
    for i in range(len(rets)):
        if regimes[i] == 0:
            s[i] = 1.0
        elif regimes[i] == 2:
            s[i] = -1.0
        else:
            s[i] = 0.0
    return s


STRATEGIES: dict[str, Callable] = {
    "buy_hold": strategy_buy_hold,
    "cash": strategy_cash,
    "momentum_20": lambda r: strategy_momentum(r, 20),
    "mean_rev_20": lambda r: strategy_mean_reversion(r, 20),
    "breakout_20": lambda r: strategy_breakout(r, 20),
    "vol_filter": lambda r: strategy_vol_filter(r),
}


def run_experiment(seed: int = 42, n: int = 1000) -> list[Result]:
    rets, regimes = _regime_data(n=n, seed=seed)
    results = []
    for name, fn in STRATEGIES.items():
        sig = fn(rets)
        res = _metrics(rets, sig)
        res.name = name
        results.append(res)
    # Oracle de regime (não é estratégia real)
    oracle = _metrics(rets, strategy_regime_adaptive(rets, regimes))
    oracle.name = "regime_oracle"
    results.append(oracle)
    return results


def ablation_wait_dependence(seed: int = 42, n: int = 1000) -> dict:
    """Compara estratégia com e sem excesso de WAIT (sinais zero)."""
    rets, _ = _regime_data(n=n, seed=seed)
    base = strategy_momentum(rets, 20)
    # Versão com mais WAIT (só opera quando sinal é forte)
    sparse = base.copy()
    sparse[np.abs(base) < 1] = 0  # já é ±1
    # Força mais zeros
    rng = np.random.default_rng(seed)
    mask = rng.random(len(sparse)) < 0.5
    sparse[mask] = 0

    full = _metrics(rets, base)
    full.name = "momentum_full"
    sparse_res = _metrics(rets, sparse)
    sparse_res.name = "momentum_sparse_wait"
    return {"full": full, "sparse": sparse_res}


def loss_conditions(seed: int = 42, n: int = 1000) -> dict:
    """Investiga condições que tornam estratégias deficitárias."""
    rets, regimes = _regime_data(n=n, seed=seed)
    # Entrada atrasada: sinal defasado extra
    mom = strategy_momentum(rets, 20)
    delayed = np.zeros_like(mom)
    delayed[5:] = mom[:-5]
    # Excesso de operações: sinal ruidoso
    rng = np.random.default_rng(seed)
    noisy = mom.copy()
    flip = rng.random(len(noisy)) < 0.15
    noisy[flip] *= -1

    return {
        "baseline_mom": _metrics(rets, mom),
        "delayed_entry": _metrics(rets, delayed),
        "noisy_excess_trades": _metrics(rets, noisy),
        "by_regime": {
            int(r): _metrics(rets[regimes == r], mom[regimes == r])
            for r in np.unique(regimes)
        },
    }
