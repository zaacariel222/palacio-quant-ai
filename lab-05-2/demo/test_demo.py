"""Testes do ambiente de demonstracao (Fase 05.2, W5).

Python puro, stdlib, sem rede. Verificam: determinismo, rotulo de
demonstracao em toda saida, presenca dos 8 especialistas, da arena e
do diagnostico WAIT — sempre sobre dados sinteticos.
"""

from __future__ import annotations

import unittest

from demo import (
    LABEL, SPECIALISTS, arena_demo, generate_prices, render_text,
    run_demo, specialists_demo, wait_diagnosis_demo,
)


class DemoTest(unittest.TestCase):
    def test_dados_sinteticos_sao_deterministicos(self):
        self.assertEqual(generate_prices(seed=42), generate_prices(seed=42))
        self.assertNotEqual(generate_prices(seed=42),
                            generate_prices(seed=43))
        self.assertEqual(len(generate_prices(n=252)), 252)

    def test_rotulo_em_toda_saida(self):
        result = run_demo()
        self.assertEqual(result["label"], LABEL)
        self.assertIn(LABEL, result["disclaimer"])
        text = render_text(result)
        self.assertIn(LABEL, text)
        for spec in result["specialists"]:
            self.assertIn(LABEL, spec["note"])
        self.assertIn(LABEL, result["wait_diagnosis"]["note"])

    def test_arena_tem_tres_estrategias(self):
        prices = generate_prices()
        arena = arena_demo(prices)
        self.assertEqual(set(arena),
                         {"buy_and_hold", "sma_crossover_10_30", "wait_only"})
        for metrics in arena.values():
            self.assertIn("net_return_pct", metrics)
            self.assertIn("trades", metrics)
            self.assertIn("max_drawdown_pct", metrics)
        # wait_only nunca opera: retorno 0 e drawdown 0.
        self.assertEqual(arena["wait_only"]["trades"], 0)
        self.assertEqual(arena["wait_only"]["net_return_pct"], 0.0)
        self.assertEqual(arena["wait_only"]["max_drawdown_pct"], 0.0)
        # buy_and_hold opera exatamente uma vez (uma compra, sem venda).
        self.assertEqual(arena["buy_and_hold"]["trades"], 1)

    def test_arena_e_deterministica(self):
        self.assertEqual(run_demo()["arena"], run_demo()["arena"])

    def test_oito_especialistas_presentes(self):
        self.assertEqual(len(SPECIALISTS), 8)
        names = [name for name, _ in SPECIALISTS]
        for expected in ("SHERLOCK", "DARWIN", "ARGUS", "TEMPEST", "REGIME",
                         "VALIDATOR", "COST", "JUDGE"):
            self.assertTrue(any(expected in name for name in names),
                            expected)
        verdicts = specialists_demo(generate_prices())
        self.assertEqual(len(verdicts), 8)
        self.assertTrue(all(v["verdict"] for v in verdicts))

    def test_diagnostico_wait_soma_fecha(self):
        wait = wait_diagnosis_demo(generate_prices())
        self.assertEqual(wait["wait_count"], sum(wait["reasons"].values()))
        self.assertLessEqual(wait["wait_count"], wait["periods_evaluated"])
        self.assertEqual(wait["periods_evaluated"], 252 - 30)
        self.assertIsNotNone(wait["wait_rate_pct"])

    def test_texto_menciona_arena_especialistas_e_wait(self):
        text = render_text(run_demo())
        self.assertIn("Quant Arena", text)
        self.assertIn("SHERLOCK", text)
        self.assertIn("JUDGE", text)
        self.assertIn("Diagnostico WAIT", text)
        self.assertIn("NAO E RESULTADO DE MERCADO", text)


if __name__ == "__main__":
    unittest.main()
