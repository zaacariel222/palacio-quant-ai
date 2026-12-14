"""Testes da inteligência coletiva — Fase 05.2 (P07).

Rodar a partir de lab/collective/:
    python3 -m unittest test_collective -v
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import scorecard
from scorecard import (AgentRecord, accuracy_by_regime,
                       bootstrap_ci, build_scorecard,
                       correlation_between_agents, cost_per_agent,
                       inconsistency, independent_evidence,
                       required_sample_size, required_sample_size_mean)


def _records(n=40, agent="TREND", regime="lateral", correct_pattern=None):
    out = []
    for i in range(n):
        correct = (i % 2) if correct_pattern is None else correct_pattern[i % len(correct_pattern)]
        out.append(AgentRecord(
            agent=agent, regime=regime, correct=correct,
            return_pct=0.01 if correct else -0.01,
            cost_usd=0.02,
            sources=["binance_candles"] if i % 3 else
            ["binance_candles", "rss"]))
    return out


class TestSampleSize(unittest.TestCase):
    def test_trinta_nao_basta_para_5pp(self):
        # Detectar 5 p.p. de vantagem com poder 80%: 784, não 30.
        self.assertEqual(required_sample_size(p=0.5, delta=0.05), 784)
        self.assertGreater(required_sample_size(p=0.5, delta=0.05), 30)

    def test_delta_maior_exige_menos(self):
        self.assertLess(required_sample_size(p=0.5, delta=0.10),
                        required_sample_size(p=0.5, delta=0.05))

    def test_media(self):
        n = required_sample_size_mean(sigma=0.02, delta=0.01)
        self.assertGreater(n, 30)

    def test_entradas_invalidas(self):
        with self.assertRaises(ValueError):
            required_sample_size(p=1.5)
        with self.assertRaises(ValueError):
            required_sample_size_mean(sigma=0, delta=0.01)


class TestBootstrap(unittest.TestCase):
    def test_ci_contem_media(self):
        vals = [0.01] * 20 + [-0.01] * 20
        lo, hi = bootstrap_ci(vals)
        self.assertLessEqual(lo, 0.0)
        self.assertGreaterEqual(hi, 0.0)

    def test_ci_vazio(self):
        self.assertEqual(bootstrap_ci([]), (0.0, 0.0))

    def test_deterministico(self):
        vals = [0.02, -0.01, 0.03, 0.0, -0.02]
        self.assertEqual(bootstrap_ci(vals), bootstrap_ci(vals))


class TestAccuracyByRegime(unittest.TestCase):
    def test_insuficiente_com_n30(self):
        out = accuracy_by_regime(_records(n=30), delta=0.05)
        lat = out["lateral"]
        self.assertEqual(lat["n"], 30)
        self.assertEqual(lat["required_n"], 784)
        self.assertFalse(lat["sufficient"])
        self.assertIn("inconclusivo", lat["conclusion"])

    def test_suficiente_com_n800(self):
        out = accuracy_by_regime(_records(n=800), delta=0.05)
        self.assertTrue(out["lateral"]["sufficient"])

    def test_por_regime_separado(self):
        recs = _records(n=10, regime="tendencia_alta") + \
            _records(n=10, regime="lateral")
        out = accuracy_by_regime(recs)
        self.assertEqual(set(out), {"tendencia_alta", "lateral"})

    def test_entrada_invalida(self):
        with self.assertRaises(ValueError):
            accuracy_by_regime([])
        with self.assertRaises(ValueError):
            accuracy_by_regime([AgentRecord("A", "lateral", correct=2)])


class TestInconsistency(unittest.TestCase):
    def test_unanime(self):
        out = inconsistency({"A": [1, 1, 1], "B": [1, 1, 1]})
        self.assertEqual(out["pairwise_disagreement_rate"], 0.0)
        self.assertEqual(out["no_consensus_rate"], 0.0)

    def test_totalmente_opostos(self):
        out = inconsistency({"A": [1, 1], "B": [-1, -1]})
        self.assertEqual(out["pairwise_disagreement_rate"], 1.0)
        self.assertEqual(out["no_consensus_rate"], 1.0)

    def test_parcial(self):
        out = inconsistency({"A": [1, 0, 1], "B": [1, 1, 1],
                             "C": [0, 1, 1]})
        self.assertGreater(out["pairwise_disagreement_rate"], 0.0)
        self.assertLess(out["pairwise_disagreement_rate"], 1.0)

    def test_entradas_invalidas(self):
        with self.assertRaises(ValueError):
            inconsistency({"A": [1, 1]})
        with self.assertRaises(ValueError):
            inconsistency({"A": [1, 1], "B": [1]})
        with self.assertRaises(ValueError):
            inconsistency({"A": [2, 1], "B": [1, 1]})


class TestCorrelation(unittest.TestCase):
    def test_identicos(self):
        out = correlation_between_agents({"A": [1, 0, 1, 0],
                                          "B": [1, 0, 1, 0]})
        self.assertAlmostEqual(out["pairs"]["A x B"], 1.0)
        self.assertIn("A x B", out["redundant_pairs"])

    def test_opostos(self):
        out = correlation_between_agents({"A": [1, 0, 1, 0],
                                          "B": [0, 1, 0, 1]})
        self.assertAlmostEqual(out["pairs"]["A x B"], -1.0)

    def test_constante_sem_correlacao(self):
        out = correlation_between_agents({"A": [1, 1, 1, 1],
                                          "B": [1, 0, 1, 0]})
        self.assertEqual(out["pairs"]["A x B"], 0.0)


class TestCostAndEvidence(unittest.TestCase):
    def test_cost_per_agent(self):
        out = cost_per_agent(_records(n=10, agent="TREND"))
        self.assertAlmostEqual(out["TREND"]["total_usd"], 0.2)
        self.assertAlmostEqual(out["TREND"]["cost_per_signal"], 0.02)

    def test_independent_evidence(self):
        recs = [AgentRecord("A", "lateral", 1, sources=["binance_candles"])
                for _ in range(8)]
        recs += [AgentRecord("A", "lateral", 1,
                             sources=["binance_candles", "rss"])
                 for _ in range(2)]
        out = independent_evidence(recs)
        self.assertAlmostEqual(out["single_source_rate"], 0.8)
        self.assertIn("H20", out["warning"])

    def test_cost_invalido(self):
        with self.assertRaises(ValueError):
            cost_per_agent([AgentRecord("A", "lateral", 1, cost_usd=-1.0)])


class TestBuildScorecard(unittest.TestCase):
    def test_completo(self):
        recs = _records(n=40, agent="TREND") + \
            _records(n=40, agent="VISION", regime="tendencia_alta")
        signals = {"TREND": [1, 0, 1, -1] * 10,
                   "VISION": [1, 1, 0, -1] * 10}
        card = build_scorecard(recs, signals=signals)
        self.assertEqual(card["n_records"], 80)
        self.assertEqual(card["required_n_for_delta"], 784)
        self.assertIn("lateral", card["accuracy_by_regime"])
        self.assertIn("inconsistency", card)
        self.assertIn("correlation", card)
        self.assertIn("TREND", card["return_by_agent"])
        # sigma=0,01 e delta=0,01 -> n necessário = 8; n=40 é suficiente.
        self.assertTrue(card["return_by_agent"]["TREND"]["sufficient_for_mean"])
        self.assertEqual(card["return_by_agent"]["TREND"]["required_n_mean"], 8)

    def test_media_insuficiente_quando_volatil(self):
        # Retornos +-10%: sigma=0,10, delta=0,01 -> n necessário = 784.
        recs = [AgentRecord("TREND", "lateral", 1,
                            return_pct=0.10 if i % 2 else -0.10)
                for i in range(40)]
        card = build_scorecard(recs)
        self.assertEqual(
            card["return_by_agent"]["TREND"]["required_n_mean"], 784)
        self.assertFalse(
            card["return_by_agent"]["TREND"]["sufficient_for_mean"])

    def test_sem_registros_erro(self):
        with self.assertRaises(ValueError):
            build_scorecard([])


class TestGuardNoLimitWrites(unittest.TestCase):
    def test_sem_funcao_de_escrita_de_limites(self):
        """Guarda P07: nenhuma função de escrita de limites no módulo."""
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "scorecard.py")
        with open(path, encoding="utf-8") as f:
            src = f.read()
        forbidden = ["set_limit", "write_limit", "update_limit",
                     "alter_limit", "change_limit", "delete_limit",
                     "risk_limits", "PALACIO_AI_MAX_DAILY_USD"]
        for name in forbidden:
            self.assertNotIn(name, src, f"nome proibido no módulo: {name}")
        # E nenhuma função definida além das de leitura/cálculo.
        defined = re.findall(r"^def (\w+)", src, flags=re.M)
        allowed = {"required_sample_size", "required_sample_size_mean",
                   "bootstrap_ci", "accuracy_by_regime", "inconsistency",
                   "_pearson", "correlation_between_agents",
                   "cost_per_agent", "independent_evidence",
                   "build_scorecard"}
        self.assertEqual(set(defined), allowed)


if __name__ == "__main__":
    unittest.main()
