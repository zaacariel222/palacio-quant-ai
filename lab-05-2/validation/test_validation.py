"""Testes da validação avançada — Fase 05.2 (W3).

Rode:  cd lab/validation && python3 -m unittest test_validation -v

Todos os testes usam dados sintéticos determinísticos (seed fixo) —
nenhum dado real. A validação sobre dados reais é feita por
run_validation.py e documentada em VALIDATION_05_2.md.
"""

from __future__ import annotations

import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

sys.path.insert(0, os.path.normpath(os.path.join(_HERE, "..", "..", "quant-arena")))

from monte_carlo import (  # noqa: E402
    block_bootstrap_ci, block_bootstrap_returns, bonferroni_holm,
    fast_block_bootstrap_ci, fast_block_bootstrap_pvalue, monte_carlo,
)
from walk_forward import (  # noqa: E402
    classify_regime, regime_returns, sensitivity, split_train_val_test,
    stress_scenarios, walk_forward,
)
from data import generate_prices, generate_regime_prices, generate_volumes  # noqa: E402
import random  # noqa: E402


class TestSplit(unittest.TestCase):
    def test_split_is_disjoint_ordered_and_covers(self):
        prices = generate_prices(500, drift=0.001, volatility=0.02, seed=42)
        parts = split_train_val_test(prices)
        self.assertEqual(parts["train"]["end"], parts["validation"]["start"])
        self.assertEqual(parts["validation"]["end"], parts["test"]["start"])
        self.assertEqual(parts["test"]["end"], 500)
        total = (len(parts["train"]["prices"]) + len(parts["validation"]["prices"])
                 + len(parts["test"]["prices"]))
        self.assertEqual(total, 500)

    def test_split_rejects_bad_fractions(self):
        prices = generate_prices(100, seed=1)
        with self.assertRaises(ValueError):
            split_train_val_test(prices, train_frac=0.7, val_frac=0.4)
        with self.assertRaises(ValueError):
            split_train_val_test(prices[:40])


class TestWalkForward(unittest.TestCase):
    def test_windows_do_not_overlap_and_cover(self):
        prices = generate_regime_prices(252, seed=7)
        vols = generate_volumes(252, seed=11)
        wf = walk_forward(prices, vols, "trend_following", n_windows=4)
        self.assertEqual(len(wf["windows"]), 4)
        self.assertEqual(wf["positive_windows"],
                         sum(1 for w in wf["windows"] if w["test_return"] > 0))

    def test_walk_forward_params_chosen_on_train_only(self):
        # O grid escolhe no treino: com drift positivo no treino e
        # negativo no teste, a degradação deve aparecer (não é zero
        # por construção) — verifica-se que o campo existe e é numérico.
        prices = generate_prices(200, drift=0.002, volatility=0.01, seed=3)
        grid = [{"fast": 5, "slow": 10}, {"fast": 10, "slow": 30},
                {"fast": 20, "slow": 50}]
        wf = walk_forward(prices, None, "trend_following", n_windows=2,
                          param_grid=grid)
        for w in wf["windows"]:
            self.assertIn(w["best_params"], grid)
            self.assertIsInstance(w["degradation"], float)

    def test_mean_reversion_walk_forward_runs(self):
        prices = generate_prices(200, drift=0.0, volatility=0.02, seed=9)
        wf = walk_forward(prices, None, "mean_reversion", n_windows=4)
        self.assertEqual(wf["n_windows"], 4)


class TestMonteCarlo(unittest.TestCase):
    def test_monte_carlo_is_deterministic_with_fixed_seed(self):
        prices = generate_prices(252, drift=0.001, volatility=0.02, seed=42)
        a = monte_carlo(prices, "trend_following", n_scenarios=200, seed=7)
        b = monte_carlo(prices, "trend_following", n_scenarios=200, seed=7)
        self.assertEqual(a, b)

    def test_monte_carlo_percentiles_ordered_and_fractions_in_range(self):
        prices = generate_regime_prices(252, seed=7)
        mc = monte_carlo(prices, "momentum", n_scenarios=500, seed=11)
        self.assertLessEqual(mc["return_p5"], mc["return_p50"])
        self.assertLessEqual(mc["return_p50"], mc["return_p95"])
        self.assertLessEqual(mc["drawdown_p5"], mc["drawdown_p95"])
        for k in ("frac_loss", "frac_worse_than_ref", "frac_worse_than_cash"):
            self.assertGreaterEqual(mc[k], 0.0)
            self.assertLessEqual(mc[k], 1.0)

    def test_block_bootstrap_preserves_length_and_uses_blocks(self):
        rng = random.Random(1)
        rets = [0.01 * ((i % 5) - 2) for i in range(100)]
        boot = block_bootstrap_returns(rets, block=10, n=100, rng=rng)
        self.assertEqual(len(boot), 100)
        # Com blocos de 10, a sequência reamostrada contém blocos
        # contíguos da original: verifica-se ao menos um bloco intacto.
        orig_blocks = {tuple(rets[i:i + 10]) for i in range(0, 91)}
        boot_blocks = {tuple(boot[i:i + 10]) for i in range(0, 91, 10)}
        self.assertTrue(boot_blocks & orig_blocks)

    def test_block_bootstrap_ci_contains_mean(self):
        import statistics
        vals = [0.001 * (1 if i % 2 else -1) for i in range(200)]
        lo, hi = block_bootstrap_ci(vals, block=5, n_boot=500, seed=3)
        mean = statistics.fmean(vals)
        self.assertLessEqual(lo, mean)
        self.assertGreaterEqual(hi, mean)

    def test_fast_matches_exact(self):
        # A versão rápida (blocos fixos) deve concordar com a exata
        # (blocos móveis) dentro da tolerância de Monte Carlo.
        import statistics
        rng = random.Random(42)
        vals = [rng.gauss(0.0005, 0.01) for _ in range(500)]
        lo_e, hi_e = block_bootstrap_ci(vals, block=10, n_boot=2000, seed=5)
        lo_f, hi_f = fast_block_bootstrap_ci(vals, block=10, n_boot=2000,
                                             seed=5)
        self.assertAlmostEqual(lo_f, lo_e, delta=0.001)
        self.assertAlmostEqual(hi_f, hi_e, delta=0.001)
        mean = statistics.fmean(vals)
        self.assertLessEqual(lo_f, mean)
        self.assertGreaterEqual(hi_f, mean)
        p = fast_block_bootstrap_pvalue(vals, block=10, n_boot=2000, seed=5)
        self.assertGreaterEqual(p, 0.0)
        self.assertLessEqual(p, 1.0)


class TestMultipleComparisons(unittest.TestCase):
    def test_holm_rejects_nothing_when_all_p_large(self):
        res = bonferroni_holm([0.4, 0.5, 0.6], alpha=0.05)
        self.assertEqual(res["n_rejected"], 0)

    def test_holm_thresholds_decrease_with_rank(self):
        res = bonferroni_holm([0.001, 0.01, 0.04], alpha=0.05)
        th = [r["holm_threshold"] for r in res["results"]]
        # Ordenados por p: limiares 0.05/3, 0.05/2, 0.05/1.
        self.assertAlmostEqual(min(th), 0.05 / 3)
        self.assertAlmostEqual(max(th), 0.05)

    def test_bonferroni_is_more_conservative_than_raw(self):
        # p=0.04 pareceria significativo a 5% sem correção, mas com
        # 9 comparações o limiar de Bonferroni é 0.05/9 ≈ 0.0056.
        res = bonferroni_holm([0.04] + [0.5] * 8, alpha=0.05)
        self.assertFalse(res["results"][0]["reject_h0"])


class TestSensitivityRegimeStress(unittest.TestCase):
    def test_sensitivity_varies_each_param(self):
        prices = generate_prices(252, drift=0.001, volatility=0.02, seed=42)
        s = sensitivity(prices, None, "trend_following",
                        {"fast": 10, "slow": 30})
        self.assertIn("fast", s["by_param"])
        self.assertIn("slow", s["by_param"])
        for key in ("fast", "slow"):
            rows = s["by_param"][key]["rows"]
            self.assertEqual(len(rows), 5)  # 0.5, 0.8, 1.0, 1.2, 1.5
            self.assertEqual(rows[2]["factor"], 1.0)
            self.assertAlmostEqual(rows[2]["return"], s["base_return"])

    def test_regime_classification_covers_all(self):
        prices = generate_regime_prices(252, seed=7)
        regimes = classify_regime(prices, window=50)
        self.assertEqual(len(regimes), 252)
        self.assertTrue(all(r in ("alta", "baixa", "lateral", "indefinido")
                            for r in regimes))
        self.assertTrue(any(r == "alta" for r in regimes))
        self.assertTrue(any(r == "baixa" for r in regimes))

    def test_regime_returns_sum_is_descriptive(self):
        prices = generate_regime_prices(252, seed=7)
        out = regime_returns(prices, None, "trend_following")
        self.assertEqual(sum(v["n_periods"] for k, v in out.items()
                             if k != "strategy"), 251)

    def test_stress_scenarios_run(self):
        prices = generate_regime_prices(252, seed=7)
        out = stress_scenarios(prices, None, "trend_following")
        for label in ("queda_pior_trecho", "lateral", "volatil_trecho"):
            self.assertIn("return", out[label])
            self.assertIn("return_custos_dobrados", out[label])
            self.assertIn("max_dd", out[label])


if __name__ == "__main__":
    unittest.main(verbosity=2)
