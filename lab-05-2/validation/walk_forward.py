"""Walk-forward, OOS, sensibilidade, estresse e regime — Fase 05.2 (W3).

Quant Research Lab — Palácio Quant AI. Python puro, stdlib apenas.
Sem rede, sem credenciais, sem dinheiro real.

Contratos:
- As séries são listas de preços de fechamento, em ordem temporal,
  com ``source`` declarado ("real_binance" ou "synthetic") — nunca
  misturar as duas sem etiquetar.
- Treino/validação/teste final são intervalos disjuntos e ordenados:
  nenhuma informação do teste entra no treino (nem estatísticas
  globais). O teste final (reserva inédita) só é tocado pela função
  ``final_holdout_eval`` e uma única vez por experimento.
- Parâmetros só são escolhidos no treino (grid sobre o treino) e
  aplicados no teste seguinte — ver ``walk_forward``.
"""

from __future__ import annotations

import math
import os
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


def split_train_val_test(prices: list[float], volumes: list[float] | None = None,
                         train_frac: float = 0.6, val_frac: float = 0.2):
    """Divide em treino/validação/teste-final (ordem temporal, disjuntos).

    O teste final é a reserva inédita: nunca usada para escolher
    parâmetros ou estratégias. Devolve dict com os três segmentos
    (preços e volumes) e os índices de corte.
    """
    if not 0 < train_frac < 1 or not 0 < val_frac < 1:
        raise ValueError("frações devem estar em (0, 1)")
    if train_frac + val_frac >= 1.0:
        raise ValueError("train_frac + val_frac deve ser < 1")
    n = len(prices)
    cut1 = int(n * train_frac)
    cut2 = int(n * (train_frac + val_frac))
    if cut2 - cut1 < 30 or n - cut2 < 30:
        raise ValueError("série curta demais para treino/val/teste")
    def seg(a, b):
        return {"prices": prices[a:b],
                "volumes": volumes[a:b] if volumes is not None else None,
                "start": a, "end": b}
    return {"train": seg(0, cut1), "validation": seg(cut1, cut2),
            "test": seg(cut2, n), "n": n}


def _run(name: str, prices: list[float], volumes: list[float] | None,
         cost_model: CostModel, **params) -> dict:
    """Roda uma estratégia (da Fase 05, por nome) no motor v2."""
    if name == "volume":
        signals = strategies_v1.volume_strategy(prices, volumes)
    elif name == "trend_following" and params:
        signals = strategies_v1.sma_crossover(
            prices, fast=params.get("fast", 10), slow=params.get("slow", 30))
    elif name == "mean_reversion" and params:
        signals = strategies_v1.mean_reversion(
            prices, window=params.get("window", 20),
            threshold=params.get("threshold", 0.5))
    else:
        signals = strategies_v1.STRATEGIES[name](prices)
    res = ArenaV2(prices, cost_model=cost_model, volumes=volumes).run(signals)
    return res


def _net_return(res: dict) -> float:
    eq = res["equity"]
    return eq[-1] / eq[0] - 1.0


def _max_dd(res: dict) -> float:
    peak = res["equity"][0]
    worst = 0.0
    for v in res["equity"]:
        peak = max(peak, v)
        worst = max(worst, (peak - v) / peak if peak > 0 else 0.0)
    return worst


def walk_forward(prices: list[float], volumes: list[float] | None,
                 strategy: str, n_windows: int = 4,
                 cost_model: CostModel | None = None,
                 param_grid: list[dict] | None = None) -> dict:
    """Walk-forward com janelas treino->teste sem sobreposição.

    A série é dividida em ``n_windows`` janelas sequenciais. Em cada
    janela, a primeira metade é treino (escolha de parâmetros no grid,
    só no treino) e a segunda metade é teste. Reporta, por janela,
    retorno treino/teste e a degradação treino->teste (sobreajuste).
    Sem grid, usa os parâmetros padrão da estratégia.
    """
    cost_model = cost_model or CostModel()
    n = len(prices)
    if n_windows < 2:
        raise ValueError("n_windows deve ser >= 2")
    chunk = n // n_windows
    if chunk < 20:
        raise ValueError("janelas curtas demais")
    windows = []
    for w in range(n_windows):
        seg = prices[w * chunk:(w + 1) * chunk]
        seg_vol = volumes[w * chunk:(w + 1) * chunk] if volumes else None
        half = len(seg) // 2
        train, test = seg[:half], seg[half:]
        train_vol = seg_vol[:half] if seg_vol else None
        test_vol = seg_vol[half:] if seg_vol else None
        # Escolha de parâmetros SÓ no treino.
        best_params: dict = {}
        best_train = None
        grid = param_grid or [{}]
        for params in grid:
            r = _run(strategy, train, train_vol, cost_model, **params)
            ret = _net_return(r)
            if best_train is None or ret > best_train:
                best_train, best_params = ret, params
        test_res = _run(strategy, test, test_vol, cost_model, **best_params)
        train_res = _run(strategy, train, train_vol, cost_model, **best_params)
        windows.append({
            "window": w,
            "train_return": _net_return(train_res),
            "test_return": _net_return(test_res),
            "degradation": _net_return(train_res) - _net_return(test_res),
            "test_max_dd": _max_dd(test_res),
            "test_n_trades": len(test_res["trades"]),
            "best_params": best_params,
        })
    test_rets = [w["test_return"] for w in windows]
    return {
        "strategy": strategy,
        "n_windows": n_windows,
        "windows": windows,
        "mean_test_return": statistics.fmean(test_rets),
        "worst_test_return": min(test_rets),
        "positive_windows": sum(1 for r in test_rets if r > 0),
        "mean_degradation": statistics.fmean([w["degradation"] for w in windows]),
    }


def sensitivity(prices: list[float], volumes: list[float] | None,
                strategy: str, base_params: dict,
                variations: list[float] | None = None,
                cost_model: CostModel | None = None) -> dict:
    """Sensibilidade: varia cada parâmetro ±20–50% em torno da base.

    ``variations``: fatores multiplicativos (padrão [0.5, 0.8, 1.0, 1.2, 1.5]).
    Parâmetros inteiros são arredondados; janelas inválidas são ignoradas.
    Devolve o retorno por variação e a amplitude (pior/melhor).
    """
    cost_model = cost_model or CostModel()
    variations = variations or [0.5, 0.8, 1.0, 1.2, 1.5]
    base_res = _run(strategy, prices, volumes, cost_model, **base_params)
    base_ret = _net_return(base_res)
    results: dict = {"strategy": strategy, "base_params": base_params,
                     "base_return": base_ret, "by_param": {}}
    for key, val in base_params.items():
        rows = []
        for f in variations:
            new_val = val * f
            if isinstance(val, int):
                new_val = max(2, int(round(new_val)))
            params = dict(base_params)
            params[key] = new_val
            try:
                r = _run(strategy, prices, volumes, cost_model, **params)
                rows.append({"factor": f, "value": new_val,
                             "return": _net_return(r)})
            except ValueError:
                continue
        rets = [r["return"] for r in rows]
        results["by_param"][key] = {
            "rows": rows,
            "worst": min(rets) if rets else None,
            "best": max(rets) if rets else None,
            "range": (max(rets) - min(rets)) if rets else None,
            "sign_flips": sum(1 for r in rets if (r > 0) != (base_ret > 0)),
        }
    return results


def classify_regime(prices: list[float], window: int = 50) -> list[str]:
    """Classifica cada período em alta/baixa/lateral (critério pré-fixado).

    Alta: preço acima da SMA(window) e SMA a subir; baixa: abaixo e a
    descer; lateral: o resto. Sem dados suficientes -> "indefinido".
    """
    out: list[str] = []
    for i in range(len(prices)):
        if i < window:
            out.append("indefinido")
            continue
        sma = statistics.fmean(prices[i - window + 1:i + 1])
        prev_sma = statistics.fmean(prices[i - window:i]) if i >= window else sma
        if prices[i] > sma and sma >= prev_sma:
            out.append("alta")
        elif prices[i] < sma and sma <= prev_sma:
            out.append("baixa")
        else:
            out.append("lateral")
    return out


def regime_returns(prices: list[float], volumes: list[float] | None,
                   strategy: str, cost_model: CostModel | None = None) -> dict:
    """Retorno da estratégia por regime (alta/baixa/lateral), medido
    sobre a curva de equity do run completo, segmentada por regime
    do período. É descritivo, não um backtest por regime."""
    cost_model = cost_model or CostModel()
    res = _run(strategy, prices, volumes, cost_model)
    regimes = classify_regime(prices)
    eq = res["equity"]
    per = {"alta": [], "baixa": [], "lateral": [], "indefinido": []}
    for i in range(1, len(eq)):
        per[regimes[i]].append(eq[i] / eq[i - 1] - 1.0)
    out = {}
    for name, rets in per.items():
        out[name] = {
            "n_periods": len(rets),
            "total_return": math.prod([1 + r for r in rets]) - 1.0 if rets else 0.0,
            "mean_return": statistics.fmean(rets) if rets else 0.0,
        }
    out["strategy"] = strategy
    return out


def stress_scenarios(prices: list[float], volumes: list[float] | None,
                     strategy: str, cost_model: CostModel | None = None) -> dict:
    """Cenários de estresse sobre a série dada (trechos adversos reais).

    - queda: os 30% finais se a série cai neles, senão o pior trecho
      de 30% (menor retorno acumulado);
    - lateral: trecho de 30% com menor |retorno| acumulado;
    - volátil: trecho de 30% com maior volatilidade realizada.
    Cada cenário roda a estratégia com custos (padrão e dobrados).
    """
    cost_model = cost_model or CostModel()
    n = len(prices)
    w = max(30, n // 3)
    def window_return(a, b):
        return prices[b - 1] / prices[a] - 1.0
    def window_vol(a, b):
        rets = [prices[i] / prices[i - 1] - 1.0 for i in range(a + 1, b)]
        return statistics.pstdev(rets) if len(rets) > 1 else 0.0
    starts = range(0, n - w + 1)
    worst = min(starts, key=lambda a: window_return(a, a + w))
    flat = min(starts, key=lambda a: abs(window_return(a, a + w)))
    volatile = max(starts, key=lambda a: window_vol(a, a + w))
    out = {"strategy": strategy, "window": w}
    doubled = CostModel(fee_rate=cost_model.fee_rate * 2,
                        slippage_rate=cost_model.slippage_rate * 2,
                        half_spread_rate=cost_model.half_spread_rate * 2,
                        impact_coeff=cost_model.impact_coeff,
                        max_volume_fraction=cost_model.max_volume_fraction,
                        compute_cost_per_leg=cost_model.compute_cost_per_leg * 2)
    for label, a in (("queda_pior_trecho", worst), ("lateral", flat),
                     ("volatil_trecho", volatile)):
        seg = prices[a:a + w]
        seg_vol = volumes[a:a + w] if volumes else None
        base = _run(strategy, seg, seg_vol, cost_model)
        stress = _run(strategy, seg, seg_vol, doubled)
        out[label] = {
            "start": a, "return": _net_return(base),
            "max_dd": _max_dd(base), "n_trades": len(base["trades"]),
            "return_custos_dobrados": _net_return(stress),
        }
    return out
