"""TEMPEST (28) — Testes extremos. Quant Research Lab, Fase 05.2.

Missão (AGENT_AUDIT.md §6.3): submeter estratégias e o ciclo a cenários
extremos dirigidos e medir o que quebra primeiro.

Cenários (só simulação; nenhum altera limites reais):
- "crash": queda súbita de ``drop_pct`` num ponto da série.
- "gap": salto instantâneo de ``gap_pct`` (para cima ou para baixo).
- "iliquidez": custo extra por operação (spread alargado).
- "latencia": sinais executados ``delay_bars`` depois (execução tardia).
- "falha_fonte": dados indisponíveis a partir de um ponto -> WAIT
  (sem posição nova; posição existente mantida até o fim da série).

A estratégia é uma função ``signals_fn(prices) -> list[int]`` (0/1) ou
uma lista de sinais já calculada. A execução segue a arena: o sinal de
``i`` executa no preço de ``i+1`` (sem look-ahead). O ponto de quebra é
o primeiro cenário (ordenado por severidade declarada) cujo drawdown
excede ``dd_limit``.
"""
from __future__ import annotations

from dataclasses import dataclass, field

SCENARIOS = ("crash", "gap", "iliquidez", "latencia", "falha_fonte")


@dataclass
class ScenarioResult:
    scenario: str
    params: dict
    net_return: float
    max_drawdown: float
    n_trades: int
    n_waits: int
    breaks_limit: bool
    breaking_point: str = ""


def _max_drawdown(equity: list[float]) -> float:
    peak, worst = equity[0], 0.0
    for v in equity:
        peak = max(peak, v)
        if peak > 0:
            worst = max(worst, (peak - v) / peak)
    return worst


def _run(prices: list[float], signals: list[int], fee: float,
         slippage: float, extra_cost: float = 0.0) -> tuple[list[float], int]:
    """Execução estilo arena; retorna (equity, n_trades)."""
    cash, units, position = 10_000.0, 0.0, 0
    equity = [cash]
    n_trades = 0
    cost_rate = fee + slippage + extra_cost
    for i in range(len(prices) - 1):
        desired = signals[i]
        exec_price = prices[i + 1]
        if desired != position:
            n_trades += 1
            if desired == 1:
                investable = cash * (1 - cost_rate)
                units = investable / exec_price
                cash = 0.0
                position = 1
            else:
                cash = units * exec_price * (1 - cost_rate)
                units = 0.0
                position = 0
        equity.append(cash + units * exec_price)
    if position == 1:
        cash = units * prices[-1] * (1 - cost_rate)
        equity[-1] = cash
    return equity, n_trades


def _apply(prices: list[float], scenario: str, params: dict) -> list[float]:
    out = list(prices)
    if scenario == "crash":
        drop = params.get("drop_pct", 0.2)
        at = params.get("at", len(out) // 2)
        if not 0 < drop < 1:
            raise ValueError("drop_pct deve estar entre 0 e 1")
        if not 0 <= at < len(out):
            raise ValueError("at fora da série")
        for i in range(at, len(out)):
            out[i] = out[i] * (1 - drop)
    elif scenario == "gap":
        jump = params.get("gap_pct", -0.1)
        at = params.get("at", len(out) // 2)
        if not -1 < jump < 1 or jump == 0:
            raise ValueError("gap_pct deve estar entre -1 e 1, diferente de 0")
        if not 0 <= at < len(out):
            raise ValueError("at fora da série")
        for i in range(at, len(out)):
            out[i] = out[i] * (1 + jump)
    return out


def stress_test(prices: list[float], signals: list[int] | None = None,
                signals_fn=None, fee: float = 0.001,
                slippage: float = 0.0005, dd_limit: float = 0.10,
                scenarios: list[dict] | None = None) -> dict:
    """Roda os cenários de stress sobre preços e sinais.

    ``scenarios``: lista de {"scenario": nome, "params": {...}}; se
    omitida, usa o conjunto padrão (crash 20%, gap -10%, iliquidez
    +0,5%, latência 2 barras, falha de fonte a meio).
    """
    if not prices or len(prices) < 10:
        raise ValueError("prices precisa de ao menos 10 pontos")
    if any(p <= 0 for p in prices):
        raise ValueError("todos os preços devem ser > 0")
    if fee < 0 or slippage < 0:
        raise ValueError("fee e slippage devem ser >= 0")
    if not 0 < dd_limit < 1:
        raise ValueError("dd_limit deve estar entre 0 e 1")
    if signals is None and signals_fn is None:
        raise ValueError("informe signals ou signals_fn")
    if signals is not None and len(signals) != len(prices):
        raise ValueError("signals deve ter o mesmo comprimento de prices")
    if signals is not None and any(s not in (0, 1) for s in signals):
        raise ValueError("signals devem ser 0 ou 1")
    if signals is None:
        signals = signals_fn(list(prices))
        if len(signals) != len(prices):
            raise ValueError("signals_fn deve devolver len(prices) sinais")

    if scenarios is None:
        scenarios = [
            {"scenario": "crash", "params": {"drop_pct": 0.2}},
            {"scenario": "gap", "params": {"gap_pct": -0.10}},
            {"scenario": "iliquidez", "params": {"extra_cost": 0.005}},
            {"scenario": "latencia", "params": {"delay_bars": 2}},
            {"scenario": "falha_fonte", "params": {"at": len(prices) // 2}},
        ]
    results: list[ScenarioResult] = []
    for spec in scenarios:
        name = spec.get("scenario")
        if name not in SCENARIOS:
            raise ValueError(f"cenário desconhecido: {name!r}")
        params = dict(spec.get("params", {}))
        n_waits = 0
        if name in ("crash", "gap"):
            sim_prices = _apply(prices, name, params)
            equity, n_trades = _run(sim_prices, signals, fee, slippage)
        elif name == "iliquidez":
            extra = params.get("extra_cost", 0.005)
            if extra < 0:
                raise ValueError("extra_cost deve ser >= 0")
            equity, n_trades = _run(prices, signals, fee, slippage, extra)
        elif name == "latencia":
            delay = params.get("delay_bars", 1)
            if not isinstance(delay, int) or delay < 1:
                raise ValueError("delay_bars deve ser inteiro >= 1")
            shifted = [0] * delay + list(signals[:-delay])
            equity, n_trades = _run(prices, shifted, fee, slippage)
        else:  # falha_fonte
            at = params.get("at", len(prices) // 2)
            if not 0 <= at < len(prices):
                raise ValueError("at fora da série")
            frozen = list(signals)
            n_waits = len(prices) - at
            for i in range(at, len(prices)):
                frozen[i] = frozen[at - 1] if at > 0 else 0
            equity, n_trades = _run(prices, frozen, fee, slippage)
        dd = _max_drawdown(equity)
        net = equity[-1] / equity[0] - 1
        breaks = dd > dd_limit
        results.append(ScenarioResult(
            scenario=name, params=params, net_return=round(net, 6),
            max_drawdown=round(dd, 6), n_trades=n_trades, n_waits=n_waits,
            breaks_limit=breaks,
            breaking_point=(f"drawdown {dd:.1%} excede o limite {dd_limit:.0%}"
                            if breaks else ""),
        ))
    worst = max(results, key=lambda r: r.max_drawdown)
    return {
        "results": results,
        "worst_scenario": worst.scenario,
        "worst_drawdown": worst.max_drawdown,
        "n_breaking": sum(1 for r in results if r.breaks_limit),
        "dd_limit": dd_limit,
        "note": "Simulação apenas. Travões recomendados vão para revisão "
                "humana antes de qualquer adoção; nenhum limite real foi alterado.",
    }
