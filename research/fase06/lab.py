"""Fase 06 — laboratório de estratégias (somente simulação).

Regras fixadas no PRE_REGISTRO.md:
- sinal no fechamento do candle t, execução na ABERTURA de t+1 (sem antecipação);
- só compra (posição de 0 a 1), sem alavancagem;
- custos sempre positivos: taxa + deslizamento/meio spread + impacto por liquidez.
Nada aqui envia ordem ou altera configuração do sistema operacional.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent / "data"
HOUR = 3_600_000
DAY = 86_400_000
TF_HOURS = {"1h": 1, "4h": 4, "1d": 24}


# ---------------------------------------------------------------- dados
@dataclass
class Bars:
    symbol: str
    tf: str
    t: np.ndarray   # abertura, ms UTC
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    v: np.ndarray
    qv: np.ndarray  # volume em USDT

    def __len__(self) -> int:
        return len(self.t)


def load(symbol: str, data_dir: Path = DATA) -> Bars:
    raw = np.loadtxt(data_dir / f"{symbol}_1h.csv", delimiter=",", skiprows=1)
    return Bars(symbol, "1h", raw[:, 0].astype(np.int64), *(raw[:, i] for i in range(1, 7)))


def resample(b: Bars, tf: str) -> Bars:
    """Agrega candles de 1 h em 4 h ou 1 dia com fronteiras em UTC. Candle incompleto no fim é descartado."""
    if tf == "1h":
        return b
    step = TF_HOURS[tf] * HOUR
    key = b.t // step
    starts = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    ends = np.r_[starts[1:], len(key)]
    complete_last = (b.t[-1] + HOUR) % step == 0
    if not complete_last:
        starts, ends = starts[:-1], ends[:-1]
    return Bars(
        b.symbol, tf, key[starts] * step, b.o[starts], np.maximum.reduceat(b.h, starts)[: len(starts)],
        np.minimum.reduceat(b.l, starts)[: len(starts)], b.c[ends - 1],
        np.add.reduceat(b.v, starts)[: len(starts)], np.add.reduceat(b.qv, starts)[: len(starts)],
    )


# ---------------------------------------------------------------- indicadores causais
def sma(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        cs = np.cumsum(np.r_[0.0, x])
        out[n - 1:] = (cs[n:] - cs[:-n]) / n
    return out


def rolling_max(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        w = np.lib.stride_tricks.sliding_window_view(x, n)
        out[n - 1:] = w.max(axis=1)
    return out


def rolling_min(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        w = np.lib.stride_tricks.sliding_window_view(x, n)
        out[n - 1:] = w.min(axis=1)
    return out


def rsi(c: np.ndarray, n: int = 14) -> np.ndarray:
    d = np.diff(c, prepend=c[0])
    up, dn = np.clip(d, 0, None), np.clip(-d, 0, None)
    a = 1 / n
    au, ad = np.empty(len(c)), np.empty(len(c))
    au[0], ad[0] = up[0], dn[0]
    for i in range(1, len(c)):  # média de Wilder, recursiva e causal
        au[i] = au[i - 1] + a * (up[i] - au[i - 1])
        ad[i] = ad[i - 1] + a * (dn[i] - ad[i - 1])
    out = 100 - 100 / (1 + au / np.where(ad == 0, np.nan, ad))
    out[ad == 0] = 100.0
    out[:n] = np.nan
    return out


def realized_vol(c: np.ndarray, n: int) -> np.ndarray:
    r = np.diff(np.log(c), prepend=np.nan)
    out = np.full(len(c), np.nan)
    if len(c) > n:
        w = np.lib.stride_tricks.sliding_window_view(r[1:], n)
        out[n:] = w.std(axis=1, ddof=1)
    return out


def rolling_percentile_rank(x: np.ndarray, n: int) -> np.ndarray:
    """Fração dos últimos n valores (incluindo o atual) menores ou iguais ao atual."""
    out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        w = x[i - n + 1: i + 1]
        if not np.isnan(w).any():
            out[i] = (w <= x[i]).mean()
    return out


# ---------------------------------------------------------------- estratégias (posição no fechamento de t)
def _hold(enter: np.ndarray, exit_: np.ndarray) -> np.ndarray:
    pos = np.zeros(len(enter))
    on = False
    for i in range(len(enter)):
        if not on and enter[i]:
            on = True
        elif on and exit_[i]:
            on = False
        pos[i] = 1.0 if on else 0.0
    return pos


def signal(family: str, b: Bars, p) -> np.ndarray:
    c = b.c
    nan0 = lambda cond: np.where(np.isnan(cond.astype(float)), 0.0, cond.astype(float))
    if family == "tendencia":
        f, s = sma(c, p[0]), sma(c, p[1])
        return np.where(np.isnan(s), 0.0, (f > s).astype(float))
    if family == "momentum":
        past = np.r_[np.full(p, np.nan), c[:-p]]
        return np.where(np.isnan(past), 0.0, (c > past).astype(float))
    if family == "reversao":
        r = rsi(c)
        return _hold(np.nan_to_num(r, nan=100) < p, np.nan_to_num(r, nan=0) > 55)
    if family == "rompimento":
        hi = np.r_[np.nan, rolling_max(b.h, p)[:-1]]          # máxima dos N candles ANTERIORES
        lo = np.r_[np.nan, rolling_min(b.l, p // 2)[:-1]]
        return _hold(np.nan_to_num(c > hi), np.nan_to_num(c < lo))
    if family == "volatilidade":
        rank = rolling_percentile_rank(realized_vol(c, 20), 250)
        return np.where(np.isnan(rank), 0.0, (rank <= p).astype(float))
    if family == "volume":
        m = sma(c, p)
        vr = b.v / np.r_[np.nan, sma(b.v, 20)[:-1]]
        return _hold(np.nan_to_num((c > m) & (vr > 1)), np.nan_to_num(c < m))
    if family == "regime":
        m = sma(c, p)
        return np.where(np.isnan(m), 0.0, (c > m).astype(float))
    if family == "combinacao":
        votes = signal("tendencia", b, (20, 50)) + signal("momentum", b, 60) + signal("rompimento", b, 55)
        return (votes >= p).astype(float)
    raise ValueError(family)


GRIDS = {
    "tendencia": [(10, 30), (20, 50), (50, 200)],
    "momentum": [20, 60, 120],
    "reversao": [25, 30, 35],
    "rompimento": [20, 55, 100],
    "volatilidade": [0.3, 0.5, 0.7],
    "volume": [20, 50, 100],
    "regime": [100, 200, 300],
    "combinacao": [2, 3],
}


def relative_strength(daily: dict[str, Bars], k: int, lookback: int = 60, every: int = 7):
    """Força relativa no diário: a cada 7 dias, os k ativos de maior retorno em 60 dias (se > 0), pesos iguais.
    Devolve {símbolo: posição no fechamento de cada dia} alinhada ao calendário comum."""
    days = np.unique(np.concatenate([b.t for b in daily.values()]))
    closes = {s: dict(zip(b.t.tolist(), b.c.tolist())) for s, b in daily.items()}
    first = {s: b.t[0] for s, b in daily.items()}
    weights = {s: np.zeros(len(days)) for s in daily}
    current: dict[str, float] = {}
    for i, d in enumerate(days):
        if i % every == 0:
            scores = {}
            for s in daily:
                past = d - lookback * DAY
                if d - first[s] >= 200 * DAY and d in closes[s] and past in closes[s]:
                    scores[s] = closes[s][d] / closes[s][past] - 1
            best = [s for s, v in sorted(scores.items(), key=lambda kv: -kv[1])[:k] if v > 0]
            current = {s: 1.0 / k for s in best}
        for s in daily:
            weights[s][i] = current.get(s, 0.0) if d in closes[s] else 0.0
    return days, weights


# ---------------------------------------------------------------- custos e simulação
COSTS = {  # (taxa por lado, deslizamento + meio spread por lado, multiplicador do impacto)
    "normal": (0.0010, 0.0005, 1.0),
    "elevado": (0.0010, 0.0015, 2.0),
    "extremo": (0.0010, 0.0050, 4.0),
}
ORDER_USDT = 10_000.0
IMPACT_BPS = 0.0010  # 10 bps × √(ordem / volume médio por hora)


def cost_per_unit(b: Bars, scenario: str) -> np.ndarray:
    fee, slip, mult = COSTS[scenario]
    if fee <= 0 or slip <= 0:
        raise ValueError("custo zero não é permitido nesta fase")
    hourly = b.qv / TF_HOURS[b.tf]
    n = max(1, 30 * 24 // TF_HOURS[b.tf])
    avg = np.r_[np.nan, sma(hourly, n)[:-1]]  # média dos 30 dias ANTERIORES
    avg = np.where(np.isnan(avg) | (avg <= 0), np.nanmedian(hourly[: n + 1]) if len(hourly) else 1.0, avg)
    return fee + slip + IMPACT_BPS * mult * np.sqrt(ORDER_USDT / avg)


@dataclass
class Result:
    t: np.ndarray          # abertura de cada candle de retorno
    gross: np.ndarray      # retorno bruto por candle (posição × variação abertura→abertura)
    cost: np.ndarray       # custo por candle (fração do capital)
    pos: np.ndarray        # posição mantida durante o candle
    turnover: float

    @property
    def net(self) -> np.ndarray:
        return self.gross - self.cost


def simulate(b: Bars, target: np.ndarray, scenario: str = "normal", min_hold: int = 0) -> Result:
    """target[t] decidido no fechamento de t; executado na abertura de t+1; rende abertura(t+1)→abertura(t+2)."""
    if min_hold:
        target = apply_min_hold(target, min_hold)
    held = np.r_[0.0, target[:-1]]                   # posição durante o candle i (decidida no fechamento de i-1)
    ret = np.r_[b.o[1:] / b.o[:-1] - 1, 0.0]          # abertura i → abertura i+1
    change = np.abs(np.diff(np.r_[0.0, held]))
    cost = change * cost_per_unit(b, scenario)
    return Result(b.t, held * ret, cost, held, float(change.sum()))


def apply_min_hold(target: np.ndarray, n: int) -> np.ndarray:
    out = target.copy()
    last_change = -10**9
    for i in range(1, len(out)):
        if out[i] != out[i - 1] and i - last_change < n:
            out[i] = out[i - 1]
        elif out[i] != out[i - 1]:
            last_change = i
    return out


# ---------------------------------------------------------------- métricas
def daily(t: np.ndarray, r: np.ndarray, start: int, end: int) -> tuple[np.ndarray, np.ndarray]:
    """Retornos compostos por dia UTC dentro de [start, end)."""
    m = (t >= start) & (t < end)
    if not m.any():
        return np.array([], dtype=np.int64), np.array([])
    day = t[m] // DAY
    lr = np.log1p(r[m])
    u, idx = np.unique(day, return_inverse=True)
    return u * DAY, np.expm1(np.bincount(idx, weights=lr))


def trades(res: Result, start: int, end: int) -> list[float]:
    """Resultado líquido de cada operação (de entrada a saída) dentro do segmento."""
    m = (res.t >= start) & (res.t < end)
    pos, net = res.pos[m], res.net[m]
    out, acc, on = [], 0.0, False
    for p, r in zip(pos, net):
        if p > 0:
            acc = (1 + acc) * (1 + r) - 1
            on = True
        elif on:
            out.append(acc + r)  # custo da saída cai no candle em que a posição zera
            acc, on = 0.0, False
    if on:
        out.append(acc)
    return out


def metrics(res: Result, start: int, end: int) -> dict:
    _, dn = daily(res.t, res.net, start, end)
    _, dg = daily(res.t, res.gross, start, end)
    m = (res.t >= start) & (res.t < end)
    tr = trades(res, start, end)
    wins = [x for x in tr if x > 0]
    losses = [x for x in tr if x <= 0]
    eq = np.cumprod(1 + dn) if len(dn) else np.array([1.0])
    dd = float(np.max(1 - eq / np.maximum.accumulate(np.r_[1.0, eq])[1:])) if len(dn) else 0.0
    sd = dn.std(ddof=1) if len(dn) > 1 else 0.0
    down = math.sqrt(np.mean(np.minimum(dn, 0) ** 2)) if len(dn) else 0.0
    return {
        "dias": int(len(dn)),
        "retorno_liquido_pct": float((np.prod(1 + dn) - 1) * 100) if len(dn) else 0.0,
        "retorno_bruto_pct": float((np.prod(1 + dg) - 1) * 100) if len(dg) else 0.0,
        "custos_pct_do_capital": float(res.cost[m].sum() * 100),
        "rotatividade": float(np.abs(np.diff(np.r_[0.0, res.pos[m]])).sum()),
        "operacoes": len(tr),
        "acerto_pct": len(wins) / len(tr) * 100 if tr else None,
        "expectativa_pct": float(np.mean(tr) * 100) if tr else None,
        "fator_de_lucro": float(sum(wins) / -sum(losses)) if losses and sum(losses) < 0 else None,
        "drawdown_max_pct": dd * 100,
        "sharpe": float(dn.mean() / sd * math.sqrt(365)) if sd > 0 else None,
        "sortino": float(dn.mean() / down * math.sqrt(365)) if down > 0 else None,
        "exposicao_pct": float(res.pos[m].mean() * 100) if m.any() else 0.0,
    }
