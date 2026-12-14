"""Monte Carlo (10.000 cenários) e bootstrap em blocos — Fase 05.2 (W3).

Quant Research Lab — Palácio Quant AI. Python puro, stdlib apenas.
Seed fixo (determinístico): o mesmo seed produz sempre os mesmos
cenários. Sem rede, sem credenciais, sem dinheiro real.

Método (block bootstrap, preserva autocorrelação de curto prazo):
- Calculam-se os retornos log da série de referência.
- Cada cenário reamostra BLOCOS contíguos de retornos (tamanho
  ``block``) até reconstruir uma série do mesmo comprimento, e
  reconstrói os preços a partir do preço inicial.
- A estratégia roda em cada cenário com o motor v2 (custos unificados).
- Reportam-se: percentis 5/50/95 do retorno final e do drawdown
  máximo, fração de cenários com prejuízo, fração piores que
  buy-and-hold e que o caixa.

Limite declarado: reamostrar destrói a estrutura de longo prazo e
os regimes; é um teste de robustez, não uma previsão (ver
SCIENTIFIC_VALIDATION.md §4).
"""

from __future__ import annotations

import math
import os
import random
import statistics
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_COSTS = os.path.normpath(os.path.join(_HERE, "..", "costs"))
if _COSTS not in sys.path:
    sys.path.insert(0, _COSTS)
_ARENA = os.path.normpath(os.path.join(_HERE, "..", "..", "quant-arena"))
if _ARENA not in sys.path:
    sys.path.insert(0, _ARENA)

from cost_model import CostModel  # noqa: E402
from engine_v2 import ArenaV2  # noqa: E402
import strategies as strategies_v1  # noqa: E402

DEFAULT_SEED = 20261213
DEFAULT_SCENARIOS = 10_000


def _percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        raise ValueError("série vazia")
    idx = min(len(sorted_values) - 1, max(0, int(pct * len(sorted_values))))
    return sorted_values[idx]


def block_bootstrap_returns(returns: list[float], block: int,
                            n: int, rng: random.Random) -> list[float]:
    """Reamostra blocos contíguos de retornos até ter ``n`` retornos."""
    if block < 1:
        raise ValueError("block deve ser >= 1")
    if len(returns) < block:
        raise ValueError("série curta demais para o bloco")
    starts = list(range(0, len(returns) - block + 1))
    out: list[float] = []
    while len(out) < n:
        s = starts[rng.randrange(len(starts))]
        out.extend(returns[s:s + block])
    return out[:n]


def _signals(name: str, prices: list[float],
             volumes: list[float] | None) -> list[int]:
    if name == "volume":
        return strategies_v1.volume_strategy(prices, volumes)
    return strategies_v1.STRATEGIES[name](prices)


def _max_dd(equity: list[float]) -> float:
    peak = equity[0]
    worst = 0.0
    for v in equity:
        peak = max(peak, v)
        worst = max(worst, (peak - v) / peak if peak > 0 else 0.0)
    return worst


def monte_carlo(prices: list[float], strategy: str,
                volumes: list[float] | None = None,
                n_scenarios: int = DEFAULT_SCENARIOS, block: int = 10,
                seed: int = DEFAULT_SEED,
                cost_model: CostModel | None = None,
                reference: str = "buy_and_hold") -> dict:
    """Monte Carlo por block bootstrap dos retornos log.

    Roda ``strategy`` em ``n_scenarios`` séries reamostradas e compara
    com a referência (buy-and-hold no MESMO cenário) e com o caixa.
    """
    cost_model = cost_model or CostModel()
    if len(prices) < 50:
        raise ValueError("série curta demais para Monte Carlo")
    if block < 1 or block > len(prices) // 2:
        raise ValueError("block inválido")
    rng = random.Random(seed)
    log_rets = [math.log(prices[i] / prices[i - 1])
                for i in range(1, len(prices))]
    n_rets = len(log_rets)
    start_price = prices[0]

    rets_final: list[float] = []
    dds: list[float] = []
    n_loss = 0
    n_worse_than_ref = 0
    n_worse_than_cash = 0
    for _ in range(n_scenarios):
        boot = block_bootstrap_returns(log_rets, block, n_rets, rng)
        scen = [start_price]
        for r in boot:
            scen.append(scen[-1] * math.exp(r))
        res = ArenaV2(scen, cost_model=cost_model).run(_signals(strategy, scen, None))
        ret = res["equity"][-1] / res["equity"][0] - 1.0
        rets_final.append(ret)
        dds.append(_max_dd(res["equity"]))
        if ret < 0:
            n_loss += 1
        ref = ArenaV2(scen, cost_model=cost_model).run(
            _signals(reference, scen, None))
        ref_ret = ref["equity"][-1] / ref["equity"][0] - 1.0
        if ret < ref_ret:
            n_worse_than_ref += 1
        if ret < 0:  # caixa = 0
            n_worse_than_cash += 1
    rets_sorted = sorted(rets_final)
    dds_sorted = sorted(dds)
    return {
        "strategy": strategy,
        "n_scenarios": n_scenarios,
        "block": block,
        "seed": seed,
        "return_p5": _percentile(rets_sorted, 0.05),
        "return_p50": _percentile(rets_sorted, 0.50),
        "return_p95": _percentile(rets_sorted, 0.95),
        "mean_return": statistics.fmean(rets_final),
        "drawdown_p5": _percentile(dds_sorted, 0.05),
        "drawdown_p50": _percentile(dds_sorted, 0.50),
        "drawdown_p95": _percentile(dds_sorted, 0.95),
        "frac_loss": n_loss / n_scenarios,
        "frac_worse_than_ref": n_worse_than_ref / n_scenarios,
        "frac_worse_than_cash": n_worse_than_cash / n_scenarios,
    }


def block_bootstrap_ci(values: list[float], block: int = 10,
                       n_boot: int = 2000, confidence: float = 0.95,
                       seed: int = DEFAULT_SEED) -> tuple[float, float]:
    """IC da média por bootstrap em blocos (para séries temporais).

    Diferente do bootstrap iid da Fase 05 (metrics.bootstrap_ci), este
    preserva a dependência de curto prazo. Determinístico (seed fixo).
    Implementação exata (reamostra os retornos); para séries longas,
    prefira ``fast_block_bootstrap_mean`` (mesmo método, médias de
    bloco pré-calculadas).
    """
    if not values:
        return (0.0, 0.0)
    rng = random.Random(seed)
    n = len(values)
    means: list[float] = []
    for _ in range(n_boot):
        sample = block_bootstrap_returns(values, block, n, rng)
        means.append(sum(sample) / n)
    means.sort()
    alpha = (1.0 - confidence) / 2.0
    lo = means[int(alpha * n_boot)]
    hi = means[min(n_boot - 1, int((1.0 - alpha) * n_boot))]
    return (lo, hi)


def fast_block_bootstrap_mean(values: list[float], block: int = 10,
                              n_boot: int = 2000,
                              seed: int = DEFAULT_SEED) -> list[float]:
    """Médias reamostradas por bootstrap em blocos — versão rápida.

    Mesmo método do ``block_bootstrap_ci`` (blocos contíguos de
    tamanho ``block``, com reposição), mas reamostra MÉDIAS DE BLOCO
    pré-calculadas em vez de reconstruir a série: a média de uma
    amostra bootstrap é a média das médias dos blocos sorteados
    (blocos de igual tamanho; o resto final, se houver, é descartado
    no cálculo das médias, o que é conservador). Determinístico.
    Usado pelo runner para séries longas (n até 1000); o teste
    ``test_fast_matches_exact`` verifica a concordância com a versão
    exata dentro da tolerância de Monte Carlo.
    """
    n = len(values)
    if n == 0:
        return []
    if block < 1:
        raise ValueError("block deve ser >= 1")
    n_blocks = n // block
    if n_blocks < 2:
        raise ValueError("série curta demais para o bloco")
    trimmed = values[:n_blocks * block]
    block_means = [sum(trimmed[i * block:(i + 1) * block]) / block
                   for i in range(n_blocks)]
    rng = random.Random(seed)
    out: list[float] = []
    for _ in range(n_boot):
        picks = rng.choices(block_means, k=n_blocks)
        out.append(sum(picks) / n_blocks)
    return out


def fast_block_bootstrap_ci(values: list[float], block: int = 10,
                            n_boot: int = 2000, confidence: float = 0.95,
                            seed: int = DEFAULT_SEED) -> tuple[float, float]:
    """IC 95% da média por bootstrap em blocos (versão rápida)."""
    means = sorted(fast_block_bootstrap_mean(values, block, n_boot, seed))
    if not means:
        return (0.0, 0.0)
    alpha = (1.0 - confidence) / 2.0
    lo = means[int(alpha * n_boot)]
    hi = means[min(n_boot - 1, int((1.0 - alpha) * n_boot))]
    return (lo, hi)


def fast_block_bootstrap_pvalue(values: list[float], block: int = 10,
                                n_boot: int = 2000,
                                seed: int = DEFAULT_SEED) -> float:
    """P-valor bootstrap (blocos) para H0: média <= 0 (versão rápida).

    p = fração das médias reamostradas <= 0. Unilateral, a favor da
    estratégia. Mesmo método de ``fast_block_bootstrap_ci``.
    """
    means = fast_block_bootstrap_mean(values, block, n_boot, seed)
    if not means:
        return 1.0
    return sum(1 for m in means if m <= 0) / len(means)


def bonferroni_holm(p_values: list[float], alpha: float = 0.05) -> dict:
    """Correção de Holm-Bonferroni para múltiplas comparações.

    Recebe p-valores (um por estratégia testada) e devolve, para cada
    um (na ordem original), se rejeita H0 após a correção, e o limiar
    de Holm aplicado. Sem correção, testar 9 estratégias a 5% daria
    ~37% de chance de ao menos um falso positivo.
    """
    m = len(p_values)
    if m == 0:
        return {"alpha": alpha, "m": 0, "results": []}
    order = sorted(range(m), key=lambda i: p_values[i])
    results: list[dict] = [None] * m  # type: ignore[list-item]
    rejected_so_far = True
    for rank, idx in enumerate(order):
        threshold = alpha / (m - rank)
        reject = rejected_so_far and (p_values[idx] <= threshold)
        rejected_so_far = rejected_so_far and reject
        results[idx] = {"p_value": p_values[idx], "holm_threshold": threshold,
                        "reject_h0": bool(reject)}
    return {"alpha": alpha, "m": m, "results": results,
            "n_rejected": sum(1 for r in results if r["reject_h0"])}
