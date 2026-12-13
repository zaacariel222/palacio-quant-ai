"""Experimento da Quant Arena — FASE 05.

Rode:  python3 run_experiment.py
        (a partir de ~/workspace/quant-research-lab/quant-arena/)

Calcula, sobre dados SINTÉTICOS determinísticos (seeds fixas), as
métricas de todas as estratégias em três períodos distintos, no
trecho fora da amostra (últimos 30% de cada série) e em walk-forward
(4 janelas sequenciais por série). Custos padrão da arena
(taxa 0,1% + slippage 0,05% por operação) em todos os runs.

NÃO é dado real, NÃO é evidência de rentabilidade. Os números servem
apenas para exercitar o procedimento de comparação e são transcritos
para STRATEGY_COMPARISON.md. Nenhum parâmetro foi otimizado nos
dados: todos os valores padrão das estratégias foram fixados antes
dos experimentos.
"""

from __future__ import annotations

from arena import Arena
from data import generate_prices, generate_regime_prices, generate_volumes
from strategies import (
    breakout,
    buy_and_hold,
    combined,
    mean_reversion,
    momentum,
    sma_crossover,
    volatility_strategy,
    volume_strategy,
    wait_only,
)

STRATEGY_FNS = {
    "buy_and_hold": buy_and_hold,
    "trend (sma)": sma_crossover,
    "mean_reversion": mean_reversion,
    "breakout": breakout,
    "momentum": momentum,
    "volatility": volatility_strategy,
    "volume": None,  # precisa de volumes; tratado à parte
    "combined": combined,
    "wait_only (caixa)": wait_only,
}

DATASETS = {
    "A-alta (drift +0,001, vol 0,02, seed 42)": generate_prices(
        252, drift=0.001, volatility=0.02, seed=42
    ),
    "B-regimes (alta/lateral/queda, seed 7)": generate_regime_prices(252, seed=7),
    "C-queda (drift -0,001, vol 0,02, seed 99)": generate_prices(
        252, drift=-0.001, volatility=0.02, seed=99
    ),
}


def _signals(name: str, prices: list[float], volumes: list[float]) -> list[int]:
    if name == "volume":
        return volume_strategy(prices, volumes)
    return STRATEGY_FNS[name](prices)  # type: ignore[operator]


def _run(prices: list[float], volumes: list[float], name: str) -> dict:
    return Arena(prices).run(_signals(name, prices, volumes))


def _fmt_pct(x: float) -> str:
    return f"{x * 100:.2f}%"


def _fmt(x: float) -> str:
    if x == float("inf"):
        return "inf"
    return f"{x:.2f}"


def main() -> None:
    print("== Quant Arena — experimento sintético (FASE 05) ==")
    print("Capital inicial: 10.000 USDT | taxa 0,1% + slippage 0,05% por operação")
    print("Dados sintéticos determinísticos; NÃO são dados reais.\n")

    for ds_name, prices in DATASETS.items():
        volumes = generate_volumes(len(prices), seed=11)
        n = len(prices)
        cut = int(n * 0.7)
        train, test = prices[:cut], prices[cut:]
        test_volumes = volumes[cut:]
        print(f"--- Período {ds_name} (n={n}) ---")
        print(
            "estratégia | ret_liq_total | ret_liq_OOS(30%) | DDmax_total | "
            "acerto | PF | Sharpe | Sortino | expect(USDT) | n_trades | "
            "custos(USDT) | IC95%_media_retorno"
        )
        for name in STRATEGY_FNS:
            full = _run(prices, volumes, name)
            oos = _run(test, test_volumes, name)
            m, mo = full["metrics"], oos["metrics"]
            total_cost = sum(t.cost for t in full["trades"])
            lo, hi = m["mean_return_ci_95"]
            print(
                f"{name} | {_fmt_pct(m['net_return'])} | {_fmt_pct(mo['net_return'])} | "
                f"{_fmt_pct(m['max_drawdown'])} | {_fmt_pct(m['win_rate'])} | "
                f"{_fmt(m['profit_factor'])} | {m['sharpe']:.2f} | {m['sortino']:.2f} | "
                f"{m['expectancy']:.2f} | {m['n_trades']} | {total_cost:.2f} | "
                f"[{lo:.4f}, {hi:.4f}]"
            )
        print()

    print("--- Walk-forward: 4 janelas sequenciais por série ---")
    print("Retorno líquido médio por janela (após custos) e pior janela:")
    for ds_name, prices in DATASETS.items():
        volumes = generate_volumes(len(prices), seed=11)
        n = len(prices)
        chunk = n // 4
        print(f"Período {ds_name}:")
        for name in STRATEGY_FNS:
            window_returns = []
            for w in range(4):
                seg = prices[w * chunk : (w + 1) * chunk]
                seg_vol = volumes[w * chunk : (w + 1) * chunk]
                res = _run(seg, seg_vol, name)
                window_returns.append(res["metrics"]["net_return"])
            mean_ret = sum(window_returns) / len(window_returns)
            worst = min(window_returns)
            wins = sum(1 for r in window_returns if r > 0)
            print(
                f"  {name}: média {_fmt_pct(mean_ret)} | pior {_fmt_pct(worst)} | "
                f"janelas positivas {wins}/4 | por janela: "
                + ", ".join(_fmt_pct(r) for r in window_returns)
            )
        print()

    print("--- Choque de custos (taxa+slippage dobrados) — período B-regimes ---")
    prices = DATASETS["B-regimes (alta/lateral/queda, seed 7)"]
    volumes = generate_volumes(len(prices), seed=11)
    for name in STRATEGY_FNS:
        base = _run(prices, volumes, name)["metrics"]["net_return"]
        stressed = Arena(prices, fee_rate=0.002, slippage_rate=0.001).run(
            _signals(name, prices, volumes)
        )["metrics"]["net_return"]
        print(f"  {name}: base {_fmt_pct(base)} -> custos dobrados {_fmt_pct(stressed)}")
    print()
    print("Fim do experimento. Nenhum valor aqui é evidência de rentabilidade real.")


if __name__ == "__main__":
    main()
