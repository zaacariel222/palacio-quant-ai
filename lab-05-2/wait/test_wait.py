"""Testes do diagnóstico de WAIT e dos contrafactuais — Fase 05.2 (P03).

Rodar a partir de lab/wait/:
    python3 -m unittest test_wait -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from counterfactual import DISCLAIMER, counterfactual
from wait_diagnosis import WaitRecord, diagnose, summarize_diagnoses


class TestWaitDiagnosis(unittest.TestCase):
    def test_falha_conexao_tem_prioridade(self):
        r = diagnose(WaitRecord(decision_id="d1", connection_ok=False,
                                data_complete=False, risk_blocked=True))
        self.assertEqual(r.reason, "falha_conexao")
        self.assertFalse(r.legitimate)

    def test_dados_insuficientes_stale(self):
        r = diagnose(WaitRecord(decision_id="d2", connection_ok=True,
                                data_age_seconds=120.0))
        self.assertEqual(r.reason, "dados_insuficientes")
        self.assertFalse(r.legitimate)

    def test_bloqueio_legitimo_risco(self):
        r = diagnose(WaitRecord(decision_id="d3", connection_ok=True,
                                data_complete=True, risk_blocked=True,
                                risk_reasons=["drawdown no limite"]))
        self.assertEqual(r.reason, "bloqueio_legitimo_risco")
        self.assertTrue(r.legitimate)

    def test_volatilidade(self):
        r = diagnose(WaitRecord(decision_id="d4", connection_ok=True,
                                data_complete=True, volatility_pct=0.12))
        self.assertEqual(r.reason, "volatilidade_excessiva")
        self.assertTrue(r.legitimate)

    def test_custos(self):
        r = diagnose(WaitRecord(decision_id="d5", connection_ok=True,
                                data_complete=True,
                                expected_return_pct=0.002,
                                estimated_cost_pct=0.003))
        self.assertEqual(r.reason, "custos_elevados")
        self.assertTrue(r.legitimate)

    def test_divergencia(self):
        r = diagnose(WaitRecord(decision_id="d6", connection_ok=True,
                                data_complete=True, agents_for=3,
                                agents_against=3))
        self.assertEqual(r.reason, "divergencia_agentes")

    def test_baixa_confianca(self):
        r = diagnose(WaitRecord(decision_id="d7", connection_ok=True,
                                data_complete=True, confidence=0.3))
        self.assertEqual(r.reason, "baixa_confianca")

    def test_vetos_redundantes(self):
        r = diagnose(WaitRecord(
            decision_id="d8", connection_ok=True, data_complete=True,
            vetoes=["sma100", "sma100", "sma100"]))
        self.assertEqual(r.reason, "vetos_redundantes")
        self.assertIn("vetos_redundantes", r.all_matching_reasons)

    def test_ausencia_oportunidade(self):
        r = diagnose(WaitRecord(decision_id="d9", connection_ok=True,
                                data_complete=True,
                                opportunity_present=False))
        self.assertEqual(r.reason, "ausencia_oportunidade")
        self.assertTrue(r.legitimate)

    def test_sem_motivo_registado(self):
        r = diagnose(WaitRecord(decision_id="d10", connection_ok=True,
                                data_complete=True))
        self.assertEqual(r.reason, "ausencia_oportunidade")

    def test_entradas_invalidas(self):
        with self.assertRaises(ValueError):
            diagnose(WaitRecord(decision_id="", connection_ok=True))
        with self.assertRaises(ValueError):
            diagnose(WaitRecord(decision_id="x", confidence=1.5))
        with self.assertRaises(ValueError):
            diagnose("não é um WaitRecord")

    def test_resumo(self):
        ds = [diagnose(WaitRecord(decision_id="a", connection_ok=False)),
              diagnose(WaitRecord(decision_id="b", connection_ok=True,
                                  data_complete=True, risk_blocked=True)),
              diagnose(WaitRecord(decision_id="c", connection_ok=True,
                                  data_complete=True, risk_blocked=True))]
        s = summarize_diagnoses(ds)
        self.assertEqual(s["n"], 3)
        self.assertEqual(s["dominant_reason"], "bloqueio_legitimo_risco")
        self.assertAlmostEqual(s["legitimate_pct"], 100.0 * 2 / 3)
        self.assertAlmostEqual(s["operational_failure_pct"], 100.0 / 3)


class TestCounterfactual(unittest.TestCase):
    def test_buy_com_lucro_ate_take(self):
        prices = [100.0 * (1.01 ** i) for i in range(40)]
        r = counterfactual("c1", "BUY", prices, decision_index=5)
        self.assertEqual(r.exit_reason, "take_profit")
        self.assertTrue(r.would_have_profit)
        self.assertIn("NÃO prova", r.disclaimer)
        self.assertEqual(r.disclaimer, DISCLAIMER)

    def test_buy_com_stop(self):
        prices = [100.0 * (0.99 ** i) for i in range(40)]
        r = counterfactual("c2", "BUY", prices, decision_index=5)
        self.assertEqual(r.exit_reason, "stop_loss")
        self.assertFalse(r.would_have_profit)

    def test_horizonte_sem_stop_nem_take(self):
        prices = [100.0] * 40
        r = counterfactual("c3", "BUY", prices, decision_index=5)
        self.assertEqual(r.exit_reason, "horizon")
        # Preço parado: só custos -> prejuízo líquido de 0,3%.
        self.assertAlmostEqual(r.pnl_pct_net, -0.003, places=6)
        self.assertFalse(r.would_have_profit)

    def test_sell_lucra_na_queda(self):
        prices = [100.0 * (0.99 ** i) for i in range(40)]
        r = counterfactual("c4", "SELL", prices, decision_index=5)
        self.assertEqual(r.exit_reason, "take_profit")
        self.assertTrue(r.would_have_profit)

    def test_sem_execucao_no_fim_da_serie(self):
        prices = [100.0] * 10
        r = counterfactual("c5", "BUY", prices, decision_index=9)
        self.assertEqual(r.exit_reason, "sem_execucao")
        self.assertIsNone(r.pnl_pct_net)

    def test_sem_lookahead_na_entrada(self):
        # A entrada é o preço do candle seguinte à decisão, nunca um
        # preço escolhido depois de ver o resultado.
        prices = [100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0,
                  108.0, 109.0, 110.0]
        r = counterfactual("c6", "BUY", prices, decision_index=2,
                           horizon_bars=2, execute_next_bar=True)
        self.assertEqual(r.entry_price, 103.0)
        r2 = counterfactual("c6", "BUY", prices, decision_index=2,
                            horizon_bars=2, execute_next_bar=False)
        self.assertEqual(r2.entry_price, 102.0)

    def test_entradas_invalidas(self):
        with self.assertRaises(ValueError):
            counterfactual("x", "HOLD", [100.0] * 10, 0)
        with self.assertRaises(ValueError):
            counterfactual("x", "BUY", [100.0] * 10, 99)
        with self.assertRaises(ValueError):
            counterfactual("x", "BUY", [100.0] * 10, 0, horizon_bars=0)
        with self.assertRaises(ValueError):
            counterfactual("", "BUY", [100.0] * 10, 0)


if __name__ == "__main__":
    unittest.main()
