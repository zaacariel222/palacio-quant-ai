"""Runner da FASE 09. Executa experimentos e imprime ranking.

Uso:
    PYTHONPATH=. python research/grok/phase09/run_experiments.py
"""
from __future__ import annotations

from lab import ablation_wait_dependence, loss_conditions, run_experiment


def _fmt(r) -> str:
    return (
        f"{r.name:20} net={r.net_return:+.4f} gross={r.gross_return:+.4f} "
        f"dd={r.max_drawdown:.2%} sharpe={r.sharpe:.2f} trades={r.n_trades} "
        f"exp={r.exposure:.2%} costs={r.costs:.4f}"
    )


def main() -> None:
    print("=== FASE 09 — Ranking de estratégias (seed=42, n=1000) ===")
    results = run_experiment(seed=42, n=1000)
    results.sort(key=lambda x: x.net_return, reverse=True)
    for r in results:
        print(_fmt(r))

    print("\n=== Investigação de prejuízos ===")
    losses = loss_conditions()
    print(f"baseline_mom     net={losses['baseline_mom'].net_return:+.4f} trades={losses['baseline_mom'].n_trades}")
    print(f"delayed_entry    net={losses['delayed_entry'].net_return:+.4f} trades={losses['delayed_entry'].n_trades}")
    print(f"noisy_excess     net={losses['noisy_excess_trades'].net_return:+.4f} trades={losses['noisy_excess_trades'].n_trades}")

    print("\n=== Ablation WAIT ===")
    abl = ablation_wait_dependence()
    print(f"full             net={abl['full'].net_return:+.4f} trades={abl['full'].n_trades}")
    print(f"sparse_wait      net={abl['sparse'].net_return:+.4f} trades={abl['sparse'].n_trades}")

    print("\n=== Conclusão ===")
    best = results[0]
    bh = next(r for r in results if r.name == "buy_hold")
    if best.net_return <= bh.net_return and best.name != "buy_hold":
        print("Nenhuma estratégia superou buy-and-hold líquido nesta simulação.")
    else:
        print(f"Melhor: {best.name} (net={best.net_return:+.4f})")
    print("Simulação apenas. Não constitui evidência de retorno real.")


if __name__ == "__main__":
    main()
