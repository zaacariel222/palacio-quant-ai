"""Testes do modelo unificado de custos — Fase 05.2 (W3).

Rode:  cd lab/costs && python3 -m unittest test_costs -v

O teste central é ``test_reconciliation_explicit``: ele FALHA se
``equity_final - equity_inicial`` diferir de ``soma(pnl_net)`` ou de
``soma(pnl_gross) - soma(custos)`` além de 1e-6 relativo. Os demais
testes fixam a aritmética de cada componente com valores calculados
à mão (ver COST_MODEL.md §5) e verificam que a v2 reproduz a v1
quando configurada com os mesmos custos.
"""

from __future__ import annotations

import os
import random
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from adapter import compare_v1_v2, run_strategy_v2  # noqa: E402
from cost_model import (  # noqa: E402
    CostModel, LegCost, leg_cost, reconcile,
)
from engine_v2 import ArenaV2  # noqa: E402

sys.path.insert(0, os.path.normpath(os.path.join(_HERE, "..", "..", "quant-arena")))
from data import generate_prices, generate_regime_prices, generate_volumes  # noqa: E402


def _check_reconciliation(test: unittest.TestCase, res: dict,
                          initial: float = 10_000.0) -> None:
    """Invariante de reconciliação, nas duas formas equivalentes.

    Forma fechada (sem posição residual): equity_final - equity_inicial
    == soma(pnl_net) == soma(pnl_gross) - soma(custos).
    Forma geral (vale também com residual não liquidado por teto de
    volume): variação de equity == soma(recebido líquido das vendas)
    - soma(caixa comprometido nas compras) + valor a mercado do residual.
    """
    eq_change = res["equity"][-1] - initial
    sum_net = sum(t.pnl_net for t in res["trades"])
    sum_gross = sum(t.pnl_gross for t in res["trades"])
    sum_costs = sum(t.cost for t in res["trades"])
    residual = res.get("residual_units", 0.0)
    if residual == 0.0:
        test.assertAlmostEqual(eq_change, sum_net, delta=1e-6 * max(1.0, initial),
                               msg="equity_final - equity_inicial != soma(pnl_net)")
        test.assertAlmostEqual(eq_change, sum_gross - sum_costs,
                               delta=1e-6 * max(1.0, initial),
                               msg="equity_final - equity_inicial != soma(pnl_gross) - soma(custos)")
        # Consistência com os fills: soma dos custos das pernas == soma
        # dos custos dos trades (quando não há posição residual).
        fill_costs = sum(f.cost.total for f in res["fills"])
        test.assertAlmostEqual(fill_costs, sum_costs, delta=1e-9)
    # Forma geral por fills (vale sempre, com ou sem residual).
    # caixa_final = initial - buy_cash + sell_net; o restante da equity
    # final é o valor a mercado do residual (0 quando residual == 0).
    buy_cash = sum(f.notional for f in res["fills"] if f.side == "buy")
    sell_net = sum(f.notional - f.cost.total for f in res["fills"]
                   if f.side == "sell")
    cash_final = initial - buy_cash + sell_net
    residual_value = res["equity"][-1] - cash_final
    test.assertGreaterEqual(residual_value, -1e-6)
    if residual == 0.0:
        test.assertAlmostEqual(residual_value, 0.0, delta=1e-6)
    # Consistência por trade: pnl_net == pnl_gross - custo.
    for t in res["trades"]:
        test.assertAlmostEqual(t.pnl_net, t.pnl_gross - t.cost, delta=1e-9)


class TestLegCost(unittest.TestCase):
    def test_decomposition_sums_to_total(self):
        m = CostModel(fee_rate=0.001, slippage_rate=0.0005,
                      half_spread_rate=0.0001, impact_coeff=0.01,
                      compute_cost_per_leg=2.0)
        c = leg_cost(m, 10_000.0, participation=0.5)
        # fee 10 + slippage 5 + spread 1 + impacto 50 + compute 2 = 68
        self.assertAlmostEqual(c.fee, 10.0)
        self.assertAlmostEqual(c.slippage, 5.0)
        self.assertAlmostEqual(c.spread, 1.0)
        self.assertAlmostEqual(c.impact, 50.0)
        self.assertAlmostEqual(c.compute, 2.0)
        self.assertAlmostEqual(c.total, 68.0)
        self.assertAlmostEqual(c.as_dict()["total"], 68.0)

    def test_zero_model_is_zero(self):
        m = CostModel(fee_rate=0.0, slippage_rate=0.0, half_spread_rate=0.0,
                      impact_coeff=0.0, compute_cost_per_leg=0.0)
        self.assertEqual(leg_cost(m, 10_000.0).total, 0.0)

    def test_invalid_params_raise(self):
        with self.assertRaises(ValueError):
            CostModel(fee_rate=-0.001)
        with self.assertRaises(ValueError):
            CostModel(compute_cost_per_leg=-1.0)
        with self.assertRaises(ValueError):
            CostModel(max_volume_fraction=1.5)
        with self.assertRaises(ValueError):
            leg_cost(CostModel(), -100.0)
        with self.assertRaises(ValueError):
            leg_cost(CostModel(), 100.0, participation=1.5)

    def test_named_configs_reproduce_old_engines(self):
        # arena v1 / simulação: sem spread, sem teto, sem impacto.
        v1 = CostModel.arena_v1()
        self.assertEqual(v1.half_spread_rate, 0.0)
        self.assertIsNone(v1.max_volume_fraction)
        # backtest: com metade do spread e teto de 1% do volume.
        bt = CostModel.backtest()
        self.assertAlmostEqual(bt.half_spread_rate, 0.0001)
        self.assertAlmostEqual(bt.max_volume_fraction, 0.01)


class TestReconciliation(unittest.TestCase):
    def test_reconciliation_explicit(self):
        """TESTE DE RECONCILIAÇÃO EXPLÍCITO — falha se o invariante não fechar.

        equity_final - equity_inicial == soma(pnl_net)
        == soma(pnl_gross) - soma(custos).
        """
        prices = generate_regime_prices(252, seed=7)
        volumes = generate_volumes(252, seed=11)
        for model in (CostModel(), CostModel.arena_v1(),
                      CostModel.full(), CostModel(compute_cost_per_leg=5.0)):
            for name in ("trend_following", "mean_reversion", "combined",
                         "buy_and_hold", "momentum"):
                res = run_strategy_v2(name, prices, volumes, cost_model=model)
                _check_reconciliation(self, res)

    def test_reconciliation_random_signals(self):
        rng = random.Random(123)
        prices = generate_prices(200, drift=0.0, volatility=0.03, seed=5)
        for trial in range(5):
            signals = [rng.choice([0, 1]) for _ in prices]
            res = ArenaV2(prices, cost_model=CostModel.full()).run(signals)
            self.assertEqual(res["residual_units"], 0.0)
            _check_reconciliation(self, res)

    def test_reconcile_helper_reports_ok(self):
        r = reconcile(10_000.0, 10_500.0, [600.0], [100.0])
        self.assertTrue(r["ok"])
        self.assertAlmostEqual(r["diff"], 0.0)
        r2 = reconcile(10_000.0, 10_500.0, [600.0], [50.0])
        self.assertFalse(r2["ok"])


class TestHandComputed(unittest.TestCase):
    def test_buy_and_hold_cost_math(self):
        """Exemplo numérico à mão (COST_MODEL.md §5, exemplo 1).

        Capital 10.000, preços 100 -> 105 -> 110, sinais [1, 1, 1]:
        o sinal de i=0 executa no fechamento de i+1 (105) e a posição
        é liquidada no preço final (110). Modelo padrão
        (fee 0,1% + slippage 0,05% + spread 0,01% = 0,16% por perna).
        Custo compra = 16,00; investido = 9.984; qty = 95,085714.
        Bruto venda = 10.459,428571; custo venda = 16,735086;
        caixa final = 10.442,693486; pnl_net = 442,693486.
        """
        prices = [100.0, 105.0, 110.0]
        res = ArenaV2(prices, cost_model=CostModel()).run([1, 1, 1])
        t = res["trades"][0]
        self.assertAlmostEqual(res["equity"][-1], 10_442.693486, places=5)
        self.assertAlmostEqual(t.cost, 16.0 + 16.735086, places=5)
        self.assertAlmostEqual(t.pnl_net, 442.693486, places=5)
        self.assertAlmostEqual(t.pnl_gross, 475.428571, places=5)
        _check_reconciliation(self, res)

    def test_wait_only_zero_costs(self):
        res = ArenaV2([100.0, 101.0, 99.0],
                      cost_model=CostModel()).run([0, 0, 0])
        self.assertEqual(res["trades"], [])
        self.assertEqual(res["total_cost"], 0.0)
        self.assertEqual(res["equity"][-1], 10_000.0)

    def test_compute_cost_is_explicit_and_counted(self):
        """Custo computacional: 5 USDT por perna -> 10 por round-trip.

        Preços 100 -> 105 -> 110; compra a 105, venda a 110.
        qty = (10.000 - 5) / 105 = 95,190476; bruto = 10.470,952381;
        caixa final = 10.470,952381 - 5 = 10.465,952381.
        """
        prices = [100.0, 105.0, 110.0]
        m = CostModel(fee_rate=0.0, slippage_rate=0.0, half_spread_rate=0.0,
                      compute_cost_per_leg=5.0, max_volume_fraction=None)
        res = ArenaV2(prices, cost_model=m).run([1, 1, 1])
        t = res["trades"][0]
        self.assertAlmostEqual(t.cost, 10.0)
        self.assertAlmostEqual(res["equity"][-1], 10_465.952381, places=5)
        _check_reconciliation(self, res)

    def test_spread_increases_cost_and_lowers_equity(self):
        prices = generate_prices(120, drift=0.001, volatility=0.02, seed=42)
        base = run_strategy_v2("trend_following", prices,
                               cost_model=CostModel(half_spread_rate=0.0))
        with_spread = run_strategy_v2("trend_following", prices,
                                      cost_model=CostModel())
        self.assertGreater(with_spread["total_cost"], base["total_cost"])
        self.assertLess(with_spread["equity"][-1], base["equity"][-1])
        _check_reconciliation(self, with_spread)
        _check_reconciliation(self, base)


class TestPartialFills(unittest.TestCase):
    def test_partial_fill_cap_binds_and_reconciles(self):
        # Volumes minúsculos: teto de 1% permite só 1 unidade por período.
        prices = [100.0 + i for i in range(30)]
        volumes = [100.0] * 30  # teto = 1 unidade por período
        m = CostModel(max_volume_fraction=0.01)
        res = ArenaV2(prices, cost_model=m, volumes=volumes).run(
            [1] * 15 + [0] * 15)
        self.assertTrue(any(f.partial for f in res["fills"]),
                        "esperava ao menos uma execução parcial")
        self.assertEqual(res["residual_units"], 0.0)
        _check_reconciliation(self, res)

    def test_no_volumes_means_no_cap(self):
        prices = [100.0, 110.0, 120.0]
        res = ArenaV2(prices, cost_model=CostModel()).run([1, 1, 1])
        self.assertFalse(any(f.partial for f in res["fills"]))
        _check_reconciliation(self, res)


class TestV1Reproduction(unittest.TestCase):
    def test_v2_with_v1_costs_reproduces_v1(self):
        """Com CostModel.arena_v1(), a v2 deve reproduzir a v1 exatamente."""
        for ds_prices in (generate_prices(252, drift=0.001, volatility=0.02, seed=42),
                          generate_regime_prices(252, seed=7),
                          generate_prices(252, drift=-0.001, volatility=0.02, seed=99)):
            volumes = generate_volumes(len(ds_prices), seed=11)
            for name in ("buy_and_hold", "trend_following", "mean_reversion",
                         "breakout", "momentum", "volatility", "volume",
                         "combined", "wait_only"):
                cmp_ = compare_v1_v2(name, ds_prices, volumes)
                self.assertAlmostEqual(cmp_["diff"], 0.0, delta=1e-6,
                                       msg=f"{name}: v2 != v1")
                self.assertEqual(cmp_["v1_n_trades"], cmp_["v2_n_trades"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
