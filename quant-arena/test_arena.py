"""Testes unitários da Quant Arena — stdlib (unittest) apenas.

Rode:  python3 -m unittest -v
       (a partir de ~/workspace/quant-research-lab/quant-arena/)

Cobertura: métricas, custos, drawdown, execução sem look-ahead,
determinismo dos dados sintéticos e das estratégias.
"""

import math
import unittest

from arena import INITIAL_CAPITAL, Arena
from data import generate_prices, generate_regime_prices, generate_volumes
from metrics import (
    bootstrap_ci,
    expectancy,
    max_drawdown,
    net_return,
    profit_factor,
    sharpe_ratio,
    sortino_ratio,
    win_rate,
)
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


class TestMetrics(unittest.TestCase):
    def test_net_return(self):
        self.assertAlmostEqual(net_return([100.0, 110.0]), 0.10)
        self.assertAlmostEqual(net_return([100.0, 90.0]), -0.10)
        self.assertAlmostEqual(net_return([100.0]), 0.0)

    def test_net_return_rejects_empty(self):
        with self.assertRaises(ValueError):
            net_return([])

    def test_max_drawdown(self):
        # Pico 110 -> vale 80: queda de 30/110 = 27,27% (pior que 120 -> 90 = 25%).
        self.assertAlmostEqual(
            max_drawdown([100, 110, 80, 120, 90]), 30 / 110, places=6
        )
        self.assertAlmostEqual(max_drawdown([100, 110, 120]), 0.0)
        self.assertAlmostEqual(max_drawdown([100]), 0.0)

    def test_win_rate_and_expectancy(self):
        trades = [100.0, -50.0, 20.0, -10.0]
        self.assertAlmostEqual(win_rate(trades), 0.5)
        self.assertAlmostEqual(expectancy(trades), 15.0)
        self.assertEqual(win_rate([]), 0.0)
        self.assertEqual(expectancy([]), 0.0)

    def test_profit_factor(self):
        self.assertAlmostEqual(profit_factor([100.0, -50.0]), 2.0)
        self.assertEqual(profit_factor([100.0]), math.inf)
        self.assertEqual(profit_factor([]), 0.0)
        self.assertEqual(profit_factor([-10.0]), 0.0)

    def test_sharpe_zero_volatility_is_zero(self):
        # Série constante: desvio zero -> não calculável -> 0.0.
        self.assertEqual(sharpe_ratio([0.01, 0.01, 0.01]), 0.0)
        self.assertEqual(sharpe_ratio([]), 0.0)
        self.assertEqual(sharpe_ratio([0.01]), 0.0)

    def test_sharpe_positive_for_positive_mean(self):
        self.assertGreater(sharpe_ratio([0.02, -0.01, 0.03, 0.01]), 0.0)

    def test_sortino_ignores_upside(self):
        # Só ganhos: downside zero -> 0.0 (não calculável).
        self.assertEqual(sortino_ratio([0.01, 0.02, 0.03]), 0.0)
        self.assertGreater(sortino_ratio([0.05, -0.01, 0.05, -0.02]), 0.0)

    def test_bootstrap_ci_deterministic(self):
        values = [0.01, -0.02, 0.03, 0.0, 0.015]
        lo1, hi1 = bootstrap_ci(values, seed=42)
        lo2, hi2 = bootstrap_ci(values, seed=42)
        self.assertEqual((lo1, hi1), (lo2, hi2))
        self.assertLessEqual(lo1, hi1)
        # A média amostral (0,007) deve estar dentro do IC 95% tipicamente.
        self.assertLessEqual(lo1, 0.007)
        self.assertGreaterEqual(hi1, 0.007)

    def test_bootstrap_ci_empty(self):
        self.assertEqual(bootstrap_ci([]), (0.0, 0.0))


class TestArenaExecution(unittest.TestCase):
    def test_wait_only_never_trades_and_keeps_capital(self):
        prices = generate_prices(50)
        result = Arena(prices).run(wait_only(prices))
        self.assertEqual(result["trades"], [])
        self.assertEqual(result["metrics"]["final_equity"], INITIAL_CAPITAL)
        self.assertEqual(result["metrics"]["net_return"], 0.0)
        self.assertEqual(result["metrics"]["max_drawdown"], 0.0)

    def test_buy_and_hold_zero_cost_matches_price_ratio(self):
        prices = [100.0, 110.0, 121.0, 115.0]
        # Execução no período seguinte: compra a 110, segura até 115.
        result = Arena(prices, fee_rate=0.0, slippage_rate=0.0).run(
            buy_and_hold(prices)
        )
        self.assertEqual(len(result["trades"]), 1)
        expected = INITIAL_CAPITAL * (115.0 / 110.0)
        self.assertAlmostEqual(result["metrics"]["final_equity"], expected)
        self.assertAlmostEqual(result["metrics"]["net_return"], 115.0 / 110.0 - 1.0)

    def test_costs_reduce_equity(self):
        prices = [100.0, 110.0, 121.0, 115.0]
        free = Arena(prices, fee_rate=0.0, slippage_rate=0.0).run(buy_and_hold(prices))
        paid = Arena(prices, fee_rate=0.001, slippage_rate=0.0005).run(
            buy_and_hold(prices)
        )
        self.assertLess(
            paid["metrics"]["final_equity"], free["metrics"]["final_equity"]
        )
        # Custo total do único trade: 0,15% na compra + 0,15% na venda.
        self.assertGreater(paid["trades"][0].cost, 0.0)

    def test_round_trip_pnl_accounts_both_legs(self):
        # Compra a 100 (execução no preço seguinte), vende a 100: só há custo.
        prices = [90.0, 100.0, 100.0, 100.0]
        signals = [1, 1, 0, 0]
        result = Arena(prices, fee_rate=0.001, slippage_rate=0.0).run(signals)
        self.assertEqual(len(result["trades"]), 1)
        self.assertLess(result["trades"][0].pnl, 0.0)
        self.assertAlmostEqual(
            result["metrics"]["final_equity"],
            INITIAL_CAPITAL + result["trades"][0].pnl,
        )

    def test_no_look_ahead(self):
        # O sinal do último período não pode gerar trade: não há preço seguinte.
        prices = [100.0, 101.0, 102.0]
        result = Arena(prices).run([0, 0, 1])
        self.assertEqual(result["trades"], [])
        self.assertEqual(result["metrics"]["final_equity"], INITIAL_CAPITAL)

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            Arena([])
        with self.assertRaises(ValueError):
            Arena([100.0, -5.0])
        with self.assertRaises(ValueError):
            Arena([100.0, 101.0], fee_rate=-0.01)
        with self.assertRaises(ValueError):
            Arena([100.0, 101.0]).run([1])
        with self.assertRaises(ValueError):
            Arena([100.0, 101.0]).run([2, 0])

    def test_equity_length_matches_prices(self):
        prices = generate_prices(60)
        result = Arena(prices).run(sma_crossover(prices))
        self.assertEqual(len(result["equity"]), len(prices))
        self.assertEqual(result["equity"][0], INITIAL_CAPITAL)

    def test_pnl_sum_reconciles_with_equity(self):
        # Soma dos PnLs dos trades = equity final - capital inicial.
        prices = generate_regime_prices(120)
        for fn in (buy_and_hold, sma_crossover, mean_reversion, wait_only):
            result = Arena(prices).run(fn(prices))
            self.assertAlmostEqual(
                sum(result["trade_pnls"]),
                result["metrics"]["final_equity"] - INITIAL_CAPITAL,
                places=6,
            )


class TestStrategiesAndData(unittest.TestCase):
    def test_strategies_return_same_length_and_binary_signals(self):
        prices = generate_prices(80)
        for fn in (buy_and_hold, sma_crossover, mean_reversion, wait_only):
            signals = fn(prices)
            self.assertEqual(len(signals), len(prices))
            self.assertTrue(all(s in (0, 1) for s in signals))

    def test_data_deterministic_same_seed(self):
        self.assertEqual(generate_prices(50, seed=42), generate_prices(50, seed=42))
        self.assertNotEqual(
            generate_prices(50, seed=42), generate_prices(50, seed=7)
        )

    def test_data_positive_prices(self):
        self.assertTrue(all(p > 0 for p in generate_prices(252)))
        self.assertTrue(all(p > 0 for p in generate_regime_prices(252)))

    def test_sma_crossover_needs_valid_windows(self):
        with self.assertRaises(ValueError):
            sma_crossover([100.0] * 10, fast=30, slow=10)

    def test_new_strategies_return_same_length_and_binary(self):
        prices = generate_prices(80)
        volumes = generate_volumes(80)
        for fn in (breakout, momentum, volatility_strategy, combined):
            signals = fn(prices)
            self.assertEqual(len(signals), len(prices))
            self.assertTrue(all(s in (0, 1) for s in signals))
        signals = volume_strategy(prices, volumes)
        self.assertEqual(len(signals), len(prices))
        self.assertTrue(all(s in (0, 1) for s in signals))

    def test_breakout_triggers_on_new_high(self):
        # Série subindo sempre: após a janela, o rompimento deve comprar.
        prices = [100.0 + i for i in range(30)]
        self.assertEqual(breakout(prices)[-1], 1)
        # Série caindo sempre: deve ficar fora.
        falling = [130.0 - i for i in range(30)]
        self.assertEqual(breakout(falling)[-1], 0)

    def test_momentum_follows_past_return(self):
        rising = [100.0 + i for i in range(30)]
        self.assertEqual(momentum(rising)[-1], 1)
        falling = [130.0 - i for i in range(30)]
        self.assertEqual(momentum(falling)[-1], 0)

    def test_volatility_strategy_rejects_bad_windows(self):
        with self.assertRaises(ValueError):
            volatility_strategy([100.0] * 40, short=30, long=10)

    def test_volume_strategy_without_volumes_is_cash_only(self):
        prices = generate_prices(50)
        self.assertEqual(volume_strategy(prices), [0] * len(prices))

    def test_volume_strategy_spike_with_rise_buys(self):
        prices = [100.0] * 25 + [101.0]
        volumes = [1000.0] * 25 + [5000.0]
        self.assertEqual(volume_strategy(prices, volumes)[-1], 1)
        with self.assertRaises(ValueError):
            volume_strategy(prices, [1000.0])

    def test_combined_is_majority_vote(self):
        prices = generate_prices(80, seed=5)
        trend = sma_crossover(prices)
        mom = momentum(prices)
        brk = breakout(prices)
        expected = [1 if (t + m + b) >= 2 else 0 for t, m, b in zip(trend, mom, brk)]
        self.assertEqual(combined(prices), expected)

    def test_generate_volumes_deterministic_and_positive(self):
        self.assertEqual(generate_volumes(30, seed=3), generate_volumes(30, seed=3))
        self.assertTrue(all(v > 0 for v in generate_volumes(30)))

    def test_full_run_all_reference_strategies(self):
        # Smoke test: todas as estratégias rodam e produzem métricas.
        prices = generate_prices(252, seed=123)
        for fn in (buy_and_hold, sma_crossover, mean_reversion, wait_only):
            result = Arena(prices).run(fn(prices))
            m = result["metrics"]
            self.assertIn("sharpe", m)
            self.assertIn("sortino", m)
            self.assertIn("max_drawdown", m)
            self.assertGreaterEqual(m["max_drawdown"], 0.0)


if __name__ == "__main__":
    unittest.main()
