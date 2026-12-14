"""Runner da validação avançada — Fase 05.2 (W3).

Rode:  cd lab/validation && python3 run_validation.py [--quick]

- Lê os datasets REAIS de ../data/datasets (source=real_binance) e os
  SINTÉTICOS da Fase 05 (quant-arena/data.py), sempre em tabelas
  separadas e etiquetadas — nunca misturados.
- Divide cada série em treino (60%) / validação (20%) / teste final
  (20%, reserva inédita). O teste final só é tocado na avaliação
  final, com o procedimento congelado (parâmetros padrão fixados
  antes; o walk-forward escolhe parâmetros só no treino).
- Roda: OOS por estratégia, walk-forward (4 janelas), Monte Carlo
  (10.000 cenários, seed fixo, bloco 10) sobre os últimos 252 fechos
  do segmento de teste, bootstrap em blocos (IC 95%), sensibilidade
  ±20–50%, estresse (queda/lateral/volátil + custos dobrados),
  avaliação por regime e correção de Holm-Bonferroni (9 estratégias).
- Compara todas as estratégias com caixa (wait_only) e buy-and-hold.
- Escreve results_validation.json (números exatos) e imprime as
  tabelas. VALIDATION_05_2.md é escrito a partir destes números.

--quick: Monte Carlo com 500 cenários e bootstrap com 500 reamostras,
para teste do runner (os números --quick NÃO entram no relatório).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_LAB = os.path.normpath(os.path.join(_HERE, ".."))
_COSTS = os.path.join(_LAB, "costs")
_DATA = os.path.join(_LAB, "data")
_ARENA = os.path.normpath(os.path.join(_HERE, "..", "..", "quant-arena"))
for _p in (_HERE, _COSTS, _DATA, _ARENA):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cost_model import CostModel  # noqa: E402
from engine_v2 import ArenaV2  # noqa: E402
from monte_carlo import (  # noqa: E402
    bonferroni_holm, fast_block_bootstrap_ci,
    fast_block_bootstrap_pvalue, monte_carlo,
)
from walk_forward import (  # noqa: E402
    regime_returns, sensitivity, split_train_val_test, stress_scenarios,
    walk_forward,
)
from binance_import import load_dataset  # noqa: E402
import strategies as strategies_v1  # noqa: E402
from data import (  # noqa: E402
    generate_prices, generate_regime_prices, generate_volumes,
)
from metrics import bootstrap_ci as bootstrap_ci_iid  # noqa: E402

STRATEGIES = ["buy_and_hold", "trend_following", "mean_reversion",
              "breakout", "momentum", "volatility", "volume",
              "combined", "wait_only"]
# Custo de avaliação: modelo padrão (0,16%/perna), SEM teto de volume.
# Motivo: o teto de 1% do volume é um teste de liquidez, não de
# estratégia — e nos volumes sintéticos da Fase 05 (ordem de 1000
# unidades arbitrárias) ele impede o fecho de posições, distorcendo
# a comparação com a Fase 05. Nos dados reais o teto não ata (volumes
# reais >> posição de 10.000 USDT). O efeito do teto é medido à parte
# em lab/costs (testes de execução parcial) — ver VALIDATION_05_2.md.
EVAL_COST = CostModel(max_volume_fraction=None)
PARAMS = {
    "trend_following": {"fast": 10, "slow": 30},
    "mean_reversion": {"window": 20, "threshold": 0.5},
}
GRID_TREND = [{"fast": 5, "slow": 15}, {"fast": 10, "slow": 30},
              {"fast": 20, "slow": 50}]


def _signals(name, prices, volumes):
    if name == "volume":
        return strategies_v1.volume_strategy(prices, volumes)
    return strategies_v1.STRATEGIES[name](prices)


def _run(name, prices, volumes, cost_model=None):
    res = ArenaV2(prices, cost_model=cost_model or EVAL_COST,
                  volumes=volumes).run(_signals(name, prices, volumes))
    eq = res["equity"]
    rets = [eq[i] / eq[i - 1] - 1.0 for i in range(1, len(eq))]
    return res, rets


def _dd(equity):
    peak = equity[0]
    worst = 0.0
    for v in equity:
        peak = max(peak, v)
        worst = max(worst, (peak - v) / peak if peak > 0 else 0.0)
    return worst


def _bootstrap_pvalue_mean_gt_zero(rets, n_boot=2000, block=10, seed=20261213):
    """P-valor bootstrap (blocos) para H0: média dos retornos <= 0.

    p = fração das médias reamostradas <= 0. Unilateral, a favor da
    estratégia. Método registrado; não é p-valor de teste-t. Usa a
    versão rápida (médias de bloco); ver monte_carlo.py.
    """
    return fast_block_bootstrap_pvalue(rets, block=block, n_boot=n_boot,
                                       seed=seed)


def evaluate_dataset(label, prices, volumes, source, quick=False):
    """Avaliação completa de UMA série. O segmento de teste só é usado
    aqui, com parâmetros fixados antes (nenhuma otimização nele)."""
    n_boot = 500 if quick else 2000
    n_mc = 500 if quick else 10_000
    parts = split_train_val_test(prices, volumes)
    test = parts["test"]
    trainval_prices = prices[:parts["validation"]["end"]]
    trainval_vols = volumes[:parts["validation"]["end"]] if volumes else None

    out = {"label": label, "source": source, "n": len(prices),
           "train_n": len(parts["train"]["prices"]),
           "validation_n": len(parts["validation"]["prices"]),
           "test_n": len(test["prices"]),
           "n_mc": n_mc, "n_boot": n_boot,
           "strategies": {}}

    # 1) OOS no teste final (parâmetros padrão, fixados antes).
    pvals = []
    for name in STRATEGIES:
        res, rets = _run(name, test["prices"], test["volumes"])
        lo, hi = fast_block_bootstrap_ci(rets, block=10, n_boot=n_boot)
        p = _bootstrap_pvalue_mean_gt_zero(rets, n_boot=n_boot)
        pvals.append(p)
        out["strategies"][name] = {
            "oos_return": res["equity"][-1] / res["equity"][0] - 1.0,
            "oos_max_dd": _dd(res["equity"]),
            "oos_n_trades": len(res["trades"]),
            "oos_total_cost": res["total_cost"],
            "oos_mean_return": statistics.fmean(rets) if rets else 0.0,
            "oos_ci95_block": [lo, hi],
            "oos_p_value": p,
        }
    holm = bonferroni_holm(pvals, alpha=0.05)
    for name, h in zip(STRATEGIES, holm["results"]):
        out["strategies"][name]["holm_reject_h0"] = h["reject_h0"]
        out["strategies"][name]["holm_threshold"] = h["holm_threshold"]
    out["holm_n_rejected"] = holm["n_rejected"]

    # 2) Walk-forward sobre treino+validação (o teste final não entra).
    out["walk_forward"] = {}
    for name in ("trend_following", "mean_reversion", "combined",
                 "buy_and_hold"):
        grid = GRID_TREND if name == "trend_following" else None
        out["walk_forward"][name] = walk_forward(
            trainval_prices, trainval_vols, name, n_windows=4,
            cost_model=EVAL_COST, param_grid=grid)

    # 3) Monte Carlo sobre os últimos 252 fechos do teste final.
    mc_prices = test["prices"][-252:]
    out["monte_carlo"] = {}
    for name in ("trend_following", "mean_reversion", "combined",
                 "buy_and_hold", "momentum"):
        out["monte_carlo"][name] = monte_carlo(
            mc_prices, name, n_scenarios=n_mc, block=10,
            cost_model=EVAL_COST)

    # 4) Sensibilidade ±20–50% (treino+validação; tendência e reversão).
    out["sensitivity"] = {}
    for name, base in PARAMS.items():
        out["sensitivity"][name] = sensitivity(
            trainval_prices, trainval_vols, name, base,
            cost_model=EVAL_COST)

    # 5) Estresse + regime (teste final, descritivo).
    out["stress"] = {}
    out["regime"] = {}
    for name in ("trend_following", "mean_reversion", "combined",
                 "buy_and_hold"):
        out["stress"][name] = stress_scenarios(test["prices"],
                                               test["volumes"], name,
                                               cost_model=EVAL_COST)
        out["regime"][name] = regime_returns(test["prices"],
                                             test["volumes"], name,
                                             cost_model=EVAL_COST)
    return out


def _fmt_pct(x):
    return f"{x * 100:.2f}%"


def print_table(out):
    print(f"\n=== {out['label']} | source={out['source']} | n={out['n']} "
          f"(treino {out['train_n']} / val {out['validation_n']} / "
          f"teste {out['test_n']}) ===")
    print("OOS no teste final (reserva inédita, custos padrão 0,16%/perna):")
    print("estratégia | ret_OOS | DDmax | trades | custos | IC95%_bloco | p | Holm")
    for name in STRATEGIES:
        s = out["strategies"][name]
        lo, hi = s["oos_ci95_block"]
        print(f"{name} | {_fmt_pct(s['oos_return'])} | {_fmt_pct(s['oos_max_dd'])} | "
              f"{s['oos_n_trades']} | {s['oos_total_cost']:.2f} | "
              f"[{lo:.4f}, {hi:.4f}] | {s['oos_p_value']:.3f} | "
              f"{'REJEITA H0' if s['holm_reject_h0'] else 'não'}")
    print(f"Holm-Bonferroni (9 estratégias, alfa 0,05): "
          f"{out['holm_n_rejected']} rejeições de H0.")
    print("Walk-forward (treino+validação, 4 janelas):")
    for name, wf in out["walk_forward"].items():
        print(f"  {name}: média teste {_fmt_pct(wf['mean_test_return'])} | "
              f"pior {_fmt_pct(wf['worst_test_return'])} | "
              f"positivas {wf['positive_windows']}/4 | "
              f"degradação média {_fmt_pct(wf['mean_degradation'])}")
    print(f"Monte Carlo ({out.get('n_mc', 10000)} cenários, últimos 252 fechos do teste):")
    for name, mc in out["monte_carlo"].items():
        print(f"  {name}: p5 {_fmt_pct(mc['return_p5'])} | p50 "
              f"{_fmt_pct(mc['return_p50'])} | p95 {_fmt_pct(mc['return_p95'])} | "
              f"fração com prejuízo {mc['frac_loss']:.2%} | "
              f"pior que buy-and-hold {mc['frac_worse_than_ref']:.2%}")


def real_datasets(data_dir):
    """Datasets reais: 1h e 1d por símbolo (fechos + volumes)."""
    out = []
    manifest_path = os.path.join(data_dir, "manifest.json")
    if not os.path.exists(manifest_path):
        return out
    with open(manifest_path) as f:
        manifest = json.load(f)
    for fname in sorted(manifest.get("datasets", {})):
        if not (fname.endswith("_1h.csv") or fname.endswith("_1d.csv")):
            continue
        ds = load_dataset(os.path.join(data_dir, fname))
        if ds["source"] != "real_binance":
            continue
        out.append((fname.replace(".csv", ""), ds["closes"], ds["volumes"]))
    return out


def synthetic_datasets():
    return [
        ("SINT-A-alta", generate_prices(252, drift=0.001, volatility=0.02, seed=42),
         generate_volumes(252, seed=11)),
        ("SINT-B-regimes", generate_regime_prices(252, seed=7),
         generate_volumes(252, seed=11)),
        ("SINT-C-queda", generate_prices(252, drift=-0.001, volatility=0.02, seed=99),
         generate_volumes(252, seed=11)),
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--out", default=os.path.join(_HERE, "results_validation.json"))
    args = ap.parse_args()

    results = {"quick": args.quick, "datasets": []}
    real = real_datasets(os.path.join(_LAB, "data", "datasets"))
    if not real:
        print("AVISO: nenhum dataset real encontrado em lab/data/datasets "
              "(manifest ausente ou sem source=real_binance).")
    for label, closes, vols in real:
        out = evaluate_dataset(f"REAL-{label}", closes, vols, "real_binance",
                               quick=args.quick)
        results["datasets"].append(out)
        print_table(out)
    for label, closes, vols in synthetic_datasets():
        out = evaluate_dataset(label, closes, vols, "synthetic",
                               quick=args.quick)
        results["datasets"].append(out)
        print_table(out)

    with open(args.out, "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nResultados escritos em {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
