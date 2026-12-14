"""Testes da memoria permanente experimental (Fase 05.2, W5).

Python puro, stdlib, sem rede. Usam apenas decisoes sinteticas.
Cobrem: registo com snapshot congelado, anti-lookahead, resultado
posterior com timestamp proprio, causa provavel, licoes, busca por
decisao/regime, persistencia em ficheiro, e a guarda que recusa
sempre a promocao automatica.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from memory_store import (
    MemoryStore, PromotionRefused, promotion_checklist,
    request_promotion,
)


def synthetic_decision(**overrides):
    decision = {
        "decision_id": "dec-sint-001",
        "symbol": "BTCUSDT",
        "interval": "1h",
        "action": "WAIT",
        "price_decision": 100.0,
        "quantity": None,
        "mode": "regras",
        "model": None,
        "info_snapshot": {
            "last_close": 100.0,
            "sma10": 99.0,
            "sma30": 101.0,
            "rsi": 45.0,
            "volume_vs_avg20": 0.8,
            "news_available": None,
            "cash": 10000.0,
            "positions": [],
        },
        "agents_for": ["CHALLENGER"],
        "agents_against": ["TREND"],
        "agents_absent": ["ORACLE", "PULSE"],
        "risk_approved": False,
        "risk_reasons": ["evidencia insuficiente"],
        "market_conditions": {
            "regime": "range",
            "volatility_atr_pct": 2.5,
            "volume_vs_avg20": 0.8,
            "context_news": False,
        },
    }
    decision.update(overrides)
    return decision


class MemoryStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "memory.jsonl"
        self.store = MemoryStore(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_regista_decisao_sintetica(self):
        record = self.store.record_decision(
            synthetic_decision(), experiment_id="exp-001",
            at="2026-12-13T10:00:00+00:00")
        self.assertEqual(record["experiment_id"], "exp-001")
        self.assertEqual(record["action"], "WAIT")
        self.assertIsNone(record["outcome"])
        self.assertEqual(self.store.count(), 1)
        # Persistencia: o ficheiro existe e tem uma linha JSON.
        lines = self.path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["experiment_id"], "exp-001")

    def test_snapshot_congelado_nao_muda_com_outcome(self):
        record = self.store.record_decision(
            synthetic_decision(), experiment_id="exp-001")
        snapshot_before = dict(record["info_snapshot"])
        updated = self.store.record_outcome(
            "exp-001",
            {"signal_24h": {"price_change_pct": -1.2, "correct": False}},
            probable_cause={
                "hypothesis": "H6",
                "evidence": "preco caiu 1,2% em 24 candles; SMA10/30 "
                            "sem confirmacao de volume",
                "confidence": "baixa — n=1, amostra insuficiente",
                "falsifier": "se os proximos 10 sinais iguais acertarem, "
                             "H6 e refutada para este regime",
            },
            lessons={
                "lesson": "SMA10/30 sem volume nao basta em range.",
                "proposed_change": "Testar filtro de volume em "
                                   "walk-forward.",
                "state": "proposta",
            },
            outcome_at="2026-12-14T10:00:00+00:00")
        self.assertEqual(updated["info_snapshot"], snapshot_before)
        self.assertEqual(updated["outcome_at"], "2026-12-14T10:00:00+00:00")
        self.assertNotIn("price_change_pct",
                         updated["info_snapshot"])
        # E a leitura do disco confirma o mesmo.
        self.assertEqual(self.store.get("exp-001")["info_snapshot"],
                         snapshot_before)

    def test_outcome_no_registo_da_decisao_e_rejeitado(self):
        with self.assertRaises(ValueError):
            self.store.record_decision(synthetic_decision(
                outcome={"signal_24h": {"correct": True}}))

    def test_outcome_duplicado_e_rejeitado(self):
        self.store.record_decision(synthetic_decision(),
                                   experiment_id="exp-001")
        self.store.record_outcome("exp-001", {"signal_24h": {}})
        with self.assertRaises(ValueError):
            self.store.record_outcome("exp-001", {"signal_24h": {}})

    def test_outcome_de_id_desconhecido_e_erro(self):
        with self.assertRaises(KeyError):
            self.store.record_outcome("exp-inexistente", {})

    def test_validacao_de_acao_modo_regime(self):
        with self.assertRaises(ValueError):
            self.store.record_decision(synthetic_decision(action="COMPRAR"))
        with self.assertRaises(ValueError):
            self.store.record_decision(synthetic_decision(mode="magica"))
        with self.assertRaises(ValueError):
            self.store.record_decision(synthetic_decision(
                market_conditions={"regime": "lua"}))
        with self.assertRaises(ValueError):
            bad = synthetic_decision()
            del bad["info_snapshot"]
            self.store.record_decision(bad)

    def test_busca_por_decisao_e_regime(self):
        self.store.record_decision(synthetic_decision(),
                                   experiment_id="exp-001")
        self.store.record_decision(
            synthetic_decision(decision_id="dec-sint-002", action="BUY",
                               market_conditions={"regime": "alta",
                                                  "volatility_atr_pct": 1.0,
                                                  "volume_vs_avg20": 1.5,
                                                  "context_news": True}),
            experiment_id="exp-002")
        self.store.record_decision(
            synthetic_decision(decision_id="dec-sint-003", action="WAIT"),
            experiment_id="exp-003")
        self.assertEqual(len(self.store.search(decision_id="dec-sint-002")), 1)
        self.assertEqual(len(self.store.search(regime="range")), 2)
        self.assertEqual(len(self.store.search(regime="alta")), 1)
        self.assertEqual(len(self.store.search(action="BUY")), 1)
        self.assertEqual(len(self.store.search(symbol="BTCUSDT")), 3)
        self.assertEqual(len(self.store.search(symbol="ETHUSDT")), 0)
        self.assertEqual(len(self.store.search(with_outcome=True)), 0)
        self.store.record_outcome("exp-001", {"signal_24h": {}})
        self.assertEqual(len(self.store.search(with_outcome=True)), 1)
        self.assertEqual(len(self.store.search(with_outcome=False)), 2)

    def test_persistencia_entre_instancias(self):
        self.store.record_decision(synthetic_decision(),
                                   experiment_id="exp-001")
        reopened = MemoryStore(self.path)
        self.assertEqual(reopened.count(), 1)
        self.assertEqual(reopened.get("exp-001")["action"], "WAIT")

    def test_guarda_recusa_sempre_promocao_automatica(self):
        with self.assertRaises(PromotionRefused) as ctx:
            request_promotion("exp-001", "stop adaptativo = 1x ATR")
        refusal = ctx.exception.refusal
        self.assertFalse(refusal["approved"])
        self.assertEqual(refusal["experiment_id"], "exp-001")
        self.assertIn("Isaac Ariel", refusal["reason"])
        criteria = refusal["checklist"]["criteria"]
        self.assertEqual(len(criteria), 6)
        self.assertTrue(all(c["cumprido"] is False for c in criteria))
        self.assertFalse(refusal["checklist"]["approved"])

    def test_checklist_nunca_aprova_sozinho(self):
        checklist = promotion_checklist()
        self.assertFalse(checklist["approved"])
        self.assertTrue(all(c["cumprido"] is False
                            for c in checklist["criteria"]))


if __name__ == "__main__":
    unittest.main()
