"""Testes dos 8 especialistas (25–32) — Quant Research Lab, Fase 05.2.

Rodar a partir de lab/specialists/ (ou de lab/):
    python3 -m unittest test_specialists -v
    python3 -m unittest discover -s . -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import argus
import cost
import darwin
import judge
import regime
import sherlock
import tempest
import validator
from registry import EXPERIMENTAL_SPECIALISTS, get, list_all, resolve


def _candles(closes, step_ms=3_600_000, start=0):
    return [{"open_time": start + i * step_ms, "open": c, "high": c * 1.001,
             "low": c * 0.999, "close": c, "volume": 10.0}
            for i, c in enumerate(closes)]


class TestSherlock(unittest.TestCase):
    def test_sem_perda(self):
        r = sherlock.investigate({"trade_id": "t1", "pnl": 50.0})
        self.assertEqual(r.primary_cause, "sem_perda")

    def test_custo_dominante(self):
        r = sherlock.investigate({"trade_id": "t2", "pnl": -10.0, "cost": 8.0})
        self.assertEqual(r.primary_cause, "custo")
        self.assertIn("custo", r.evidence[1])

    def test_stop_antecipado_com_recuperacao(self):
        r = sherlock.investigate({
            "trade_id": "t3", "pnl": -30.0, "exit_reason": "stop_loss",
            "entry_price": 100.0, "price_24_after_exit": 105.0})
        self.assertEqual(r.primary_cause, "stop_antecipado")

    def test_dados_degradados(self):
        r = sherlock.investigate({"trade_id": "t4", "pnl": -20.0,
                                  "data_degraded": True})
        self.assertEqual(r.primary_cause, "dados")

    def test_regime_lateral(self):
        r = sherlock.investigate({"trade_id": "t5", "pnl": -15.0,
                                  "regime": "lateral", "action": "BUY"})
        self.assertEqual(r.primary_cause, "regime_inadequado")

    def test_desconhecida_sem_evidencia(self):
        r = sherlock.investigate({"trade_id": "t6", "pnl": -5.0})
        self.assertEqual(r.primary_cause, "desconhecida")
        self.assertEqual(r.confidence, "baixa")

    def test_entrada_invalida(self):
        with self.assertRaises(ValueError):
            sherlock.investigate({"pnl": -1.0})
        with self.assertRaises(ValueError):
            sherlock.investigate({"trade_id": "x", "pnl": "ruim"})

    def test_many_e_taxa_atribuicao(self):
        out = sherlock.investigate_many([
            {"trade_id": "a", "pnl": -10.0, "cost": 9.0},
            {"trade_id": "b", "pnl": 5.0},
            {"trade_id": "c", "pnl": -3.0},
        ])
        self.assertEqual(out["n_trades"], 3)
        self.assertEqual(out["n_losses"], 2)
        self.assertAlmostEqual(out["attribution_rate"], 0.5)


class TestDarwin(unittest.TestCase):
    @staticmethod
    def _fitness(params, window):
        # Ótimo conhecido em (10, 30); janela ignorada (determinístico).
        return -abs(params["sma_fast"] - 10) - abs(params["sma_slow"] - 30)

    def test_evolui_e_melhora(self):
        res = darwin.evolve(
            {"sma_fast": (5, 20), "sma_slow": (20, 50)},
            self._fitness, train_windows=[[1], [2]], n_generations=5,
            population_size=12, seed=7)
        self.assertEqual(len(res.generations), 5)
        self.assertLessEqual(res.generations[-1]["best_train"],
                             0)  # fitness <= 0 por construção
        self.assertGreaterEqual(res.generations[-1]["best_train"],
                                res.generations[0]["best_train"])
        self.assertFalse(res.test_evaluated)
        self.assertIsNone(res.best.fitness_test)

    def test_teste_nunca_seleciona(self):
        # O teste só é avaliado no fim, sobre o melhor de treino.
        res = darwin.evolve(
            {"sma_fast": (5, 20), "sma_slow": (20, 50)},
            self._fitness, train_windows=[[1]], test_windows=[[9]],
            n_generations=3, population_size=8, seed=7)
        self.assertTrue(res.test_evaluated)
        self.assertIsNotNone(res.best.fitness_test)

    def test_deterministico(self):
        kw = dict(param_ranges={"sma_fast": (5, 20)},
                  fitness_fn=lambda p, w: -abs(p["sma_fast"] - 10),
                  train_windows=[[1]], n_generations=4,
                  population_size=8, seed=3)
        a = darwin.evolve(**kw)
        b = darwin.evolve(**kw)
        self.assertEqual(a.best.params, b.best.params)

    def test_entradas_invalidas(self):
        with self.assertRaises(ValueError):
            darwin.evolve({}, self._fitness, [[1]])
        with self.assertRaises(ValueError):
            darwin.evolve({"x": (5, 5)}, self._fitness, [[1]])
        with self.assertRaises(ValueError):
            darwin.evolve({"x": (1, 5)}, self._fitness, [],
                          n_generations=1)
        with self.assertRaises(ValueError):
            darwin.evolve({"x": (1, 5)}, self._fitness, [[1]],
                          n_generations=0)
        with self.assertRaises(ValueError):
            darwin.evolve({"x": (1, 5)}, self._fitness, [[1]],
                          population_size=3)


class TestArgus(unittest.TestCase):
    def test_serie_integra(self):
        closes = [100.0 + 0.1 * i for i in range(40)]
        rep = argus.audit_candles(_candles(closes), 3_600_000)
        self.assertEqual(rep.verdict, "integra")
        self.assertEqual(rep.n_gaps, 0)
        self.assertEqual(rep.n_duplicates, 0)

    def test_lacuna(self):
        candles = _candles([100.0] * 4)
        del candles[2]  # falta um candle -> lacuna de 1
        rep = argus.audit_candles(candles, 3_600_000)
        self.assertEqual(rep.n_gaps, 1)
        self.assertEqual(rep.verdict, "degradada")
        self.assertAlmostEqual(rep.coverage_pct, 75.0)

    def test_duplicado_e_inutilizavel(self):
        candles = _candles([100.0] * 4)
        candles.append(dict(candles[1]))
        rep = argus.audit_candles(candles, 3_600_000)
        self.assertEqual(rep.n_duplicates, 1)
        self.assertEqual(rep.verdict, "inutilizavel")

    def test_outlier(self):
        closes = [100.0] * 29 + [150.0]
        rep = argus.audit_candles(_candles(closes), 3_600_000)
        self.assertGreaterEqual(rep.n_outliers, 1)

    def test_entradas_invalidas(self):
        with self.assertRaises(ValueError):
            argus.audit_candles([], 3_600_000)
        with self.assertRaises(ValueError):
            argus.audit_candles(_candles([100.0] * 5), 0)

    def test_quotes_desatualizadas(self):
        rep = argus.audit_quotes(
            [{"price": 100.0, "observed_at": 1000.0},
             {"price": 101.0, "observed_at": 900.0}],
            max_age_seconds=60.0, now_ts=2000.0)
        self.assertEqual(rep.verdict, "inutilizavel")
        self.assertTrue(any(i.kind == "stale" for i in rep.issues))

    def test_quotes_ok(self):
        rep = argus.audit_quotes(
            [{"price": 100.0, "observed_at": 1000.0}],
            max_age_seconds=60.0, now_ts=1010.0)
        self.assertEqual(rep.verdict, "integra")


class TestTempest(unittest.TestCase):
    def setUp(self):
        self.prices = [100.0 * (1.01 ** i) for i in range(60)]
        self.signals = [1] * 60

    def test_crash_quebra_limite(self):
        out = tempest.stress_test(self.prices, signals=self.signals)
        crash = [r for r in out["results"] if r.scenario == "crash"][0]
        self.assertTrue(crash.breaks_limit)
        self.assertGreaterEqual(out["worst_drawdown"], 0.19)
        self.assertGreaterEqual(out["n_breaking"], 1)

    def test_cenario_desconhecido(self):
        with self.assertRaises(ValueError):
            tempest.stress_test(
                self.prices, signals=self.signals,
                scenarios=[{"scenario": "meteoro", "params": {}}])

    def test_sinais_invalidos(self):
        with self.assertRaises(ValueError):
            tempest.stress_test(self.prices, signals=[1] * 10)
        with self.assertRaises(ValueError):
            tempest.stress_test(self.prices, signals=[2] * 60)

    def test_latencia_com_signals_fn(self):
        out = tempest.stress_test(
            self.prices,
            signals_fn=lambda p: [1 if p[i] > p[i - 1] else 0
                                  for i in range(len(p))],
            scenarios=[{"scenario": "latencia", "params": {"delay_bars": 1}}])
        self.assertEqual(len(out["results"]), 1)


class TestRegime(unittest.TestCase):
    def test_tendencia_alta(self):
        closes = [100.0 * (1.01 ** i) for i in range(40)]
        r = regime.classify(closes)
        self.assertEqual(r.regime, "tendencia_alta")
        self.assertGreater(r.confidence, 0)

    def test_tendencia_baixa(self):
        # Queda suave (-0,3%/candle): tendência de baixa, sem drawdown
        # de crise (>= 15%) na janela.
        closes = [100.0 * (0.997 ** i) for i in range(40)]
        r = regime.classify(closes)
        self.assertEqual(r.regime, "tendencia_baixa")

    def test_lateral(self):
        closes = [100.0 + (0.1 if i % 2 else -0.1) for i in range(40)]
        r = regime.classify(closes)
        self.assertEqual(r.regime, "lateral")

    def test_crise(self):
        closes = [100.0] * 15 + [100.0 - (i * 20.0 / 14) for i in range(15)]
        r = regime.classify(closes)
        self.assertEqual(r.regime, "crise")

    def test_janela_curta_erro(self):
        with self.assertRaises(ValueError):
            regime.classify([100.0] * 10)

    def test_transicoes(self):
        up = [100.0 * (1.01 ** i) for i in range(30)]
        down = [up[-1] * (0.99 ** i) for i in range(30)]
        series = up + down
        cls = regime.classify_series(series, window=30, step=30)
        self.assertEqual(len(cls), 2)
        tr = regime.transitions(cls)
        self.assertTrue(all(t["from"] != t["to"] for t in tr))


class TestValidator(unittest.TestCase):
    def _aprovado(self):
        return {
            "name": "sma_10_30_v1", "provenance": "darwin",
            "test_trades": [10.0] * 35 + [-5.0] * 5,
            "train_return": 0.20, "test_return": 0.15,
            "cost_per_trade": 1.0,
            "holdout_used_for_selection": False,
            "walk_forward_windows": [{"return": 0.05}, {"return": 0.03},
                                     {"return": -0.01}, {"return": 0.04}],
        }

    def test_aprovado(self):
        v = validator.validate(self._aprovado())
        self.assertEqual(v.verdict, "aprovado")
        self.assertTrue(all(c.passed for c in v.criteria))

    def test_reprovado_amostra_pequena(self):
        c = self._aprovado()
        c["test_trades"] = [10.0] * 10
        v = validator.validate(c)
        self.assertEqual(v.verdict, "reprovado")

    def test_reprovado_conflito_validator(self):
        c = self._aprovado()
        c["provenance"] = "validator"
        v = validator.validate(c)
        self.assertEqual(v.verdict, "reprovado")

    def test_reprovado_holdout_contaminado(self):
        c = self._aprovado()
        c["holdout_used_for_selection"] = True
        v = validator.validate(c)
        self.assertEqual(v.verdict, "reprovado")

    def test_reprovado_expectativa_negativa(self):
        c = self._aprovado()
        c["test_trades"] = [-10.0] * 35 + [5.0] * 5
        v = validator.validate(c)
        self.assertEqual(v.verdict, "reprovado")

    def test_restricoes_quando_falha_secundaria(self):
        c = self._aprovado()
        c["cost_per_trade"] = 9.0  # custos dobrados comem a média 8.125
        v = validator.validate(c)
        self.assertEqual(v.verdict, "aprovado_com_restricoes")

    def test_sem_nome_erro(self):
        with self.assertRaises(ValueError):
            validator.validate({})


class TestCost(unittest.TestCase):
    def test_execution_cost(self):
        c = cost.execution_cost(10_000.0)
        self.assertAlmostEqual(c["fee"], 10.0)
        self.assertAlmostEqual(c["slippage"], 5.0)
        self.assertAlmostEqual(c["total"], 15.0)

    def test_cost_per_trade(self):
        b = cost.cost_per_trade(10_000.0)
        self.assertAlmostEqual(b.fee, 20.0)
        self.assertAlmostEqual(b.slippage, 10.0)
        self.assertAlmostEqual(b.spread, 2.0)
        self.assertAlmostEqual(b.total_usd, 32.0)
        self.assertAlmostEqual(b.breakeven_return_pct, 0.0032)

    def test_custo_desconhecido_declarado(self):
        b = cost.cost_per_trade(10_000.0, data_cost_usd=None)
        self.assertIn("data_cost_usd", b.unknown_components)

    def test_ai_call_cost(self):
        self.assertAlmostEqual(
            cost.ai_call_cost("claude-haiku-5-5", 1_000_000, 0), 0.1)
        self.assertAlmostEqual(
            cost.ai_call_cost("claude-sonnet-5-5", 0, 1_000_000), 10.0)
        with self.assertRaises(ValueError):
            cost.ai_call_cost("grok", 100, 100)  # sem preço registado

    def test_budget(self):
        r = cost.budget_check(1.5)
        self.assertTrue(r["within_budget"])
        self.assertAlmostEqual(r["remaining_usd"], 0.5)
        r2 = cost.budget_check(2.5)
        self.assertFalse(r2["within_budget"])

    def test_cost_per_agent(self):
        out = cost.cost_per_agent([
            {"agent": "TREND", "ai_cost_usd": 0.5, "trade_cost_usd": 3.0,
             "n_decisions": 10},
            {"agent": "TREND", "ai_cost_usd": None, "trade_cost_usd": 1.0,
             "n_decisions": 5},
        ])
        self.assertAlmostEqual(out["TREND"]["total_usd"], 4.5)
        self.assertIn("ai_cost_usd", out["TREND"]["unknown"])

    def test_entradas_invalidas(self):
        with self.assertRaises(ValueError):
            cost.execution_cost(-100.0)
        with self.assertRaises(ValueError):
            cost.execution_cost(100.0, fee_rate=-0.1)


class TestJudge(unittest.TestCase):
    def _bom(self):
        return {"agent": "TREND", "n_judged": 50, "accuracy": 0.60,
                "ablation": {"decision_change_rate": 0.25,
                             "return_delta_oos": -0.02},
                "cost_per_decision": 0.01, "cost_reference": 0.05,
                "missing_rate": 0.05}

    def test_promover_ou_manter(self):
        s = judge.score_agent(self._bom())
        self.assertIn(s.verdict, ("promover", "manter"))
        self.assertGreaterEqual(s.score, 40)

    def test_conflito_de_interesses(self):
        rec = self._bom()
        rec["feeds_judge"] = True
        s = judge.score_agent(rec)
        self.assertEqual(s.verdict, "excluido")
        self.assertIsNone(s.score)

    def test_sem_dados(self):
        s = judge.score_agent({"agent": "X"})
        self.assertEqual(s.verdict, "sem_dados")
        self.assertIsNone(s.score)

    def test_suspender_por_missing(self):
        rec = self._bom()
        rec["missing_rate"] = 0.8
        s = judge.score_agent(rec)
        self.assertEqual(s.verdict, "suspender")

    def test_fundir_por_irrelevancia(self):
        rec = self._bom()
        rec["ablation"] = {"decision_change_rate": 0.01,
                           "return_delta_oos": 0.01}
        rec["accuracy"] = 0.50
        s = judge.score_agent(rec)
        self.assertEqual(s.verdict, "fundir")

    def test_ranking(self):
        out = judge.rank_agents([self._bom(), {"agent": "Y",
                                               "feeds_judge": True}])
        self.assertEqual(len(out["ranking"]), 1)
        self.assertEqual(len(out["excluded"]), 1)

    def test_entrada_invalida(self):
        with self.assertRaises(ValueError):
            judge.score_agent({})
        with self.assertRaises(ValueError):
            judge.rank_agents([])


class TestRegistry(unittest.TestCase):
    def test_oito_especialistas(self):
        self.assertEqual(len(list_all()), 8)
        self.assertEqual(sorted(EXPERIMENTAL_SPECIALISTS), list(range(25, 33)))

    def test_get_25_sherlock(self):
        meta = get(25)
        self.assertEqual(meta["codename"], "SHERLOCK")
        self.assertEqual(meta["entrypoint"], "investigate")

    def test_limite_oficial_respeitado(self):
        with self.assertRaises(ValueError):
            get(24)
        with self.assertRaises(ValueError):
            get(33)

    def test_resolve_todos(self):
        for n in range(25, 33):
            module, entry = resolve(n)
            self.assertTrue(callable(entry), f"especialista {n} sem entrypoint")


if __name__ == "__main__":
    unittest.main()
