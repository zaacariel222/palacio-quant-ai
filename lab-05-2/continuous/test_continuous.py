"""Testes do worker experimental de operacao continua (Fase 05.2, W5).

Python puro, stdlib, sem rede. Cobrem: fila persistente, trava de
integridade (sem reprocessamento), parada/retomada segura, avaliacao
por janela a partir do ledger, e isolamento de erros por item.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from worker import (
    default_handler, enqueue, evaluate, load_state, request_stop,
    resume, run_cycle, stop_requested,
)

BASE_TIME = 1_800_000_000.0  # epoch fixo para testes deterministas


class WorkerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.queue = self.dir / "queue.jsonl"
        self.state = self.dir / "state.json"
        self.ledger = self.dir / "ledger.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def _ledger_rows(self):
        if not self.ledger.exists():
            return []
        return [json.loads(line) for line in
                self.ledger.read_text(encoding="utf-8").splitlines() if line]

    def test_enqueue_persiste_na_fila(self):
        item = enqueue(self.queue, {"kind": "teste", "note": "a"})
        rows = [json.loads(line) for line in
                self.queue.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], item["id"])
        self.assertEqual(rows[0]["payload"]["kind"], "teste")

    def test_cycle_processa_todos_os_itens_uma_vez(self):
        enqueue(self.queue, {"kind": "a"}, item_id="item-1")
        enqueue(self.queue, {"kind": "b"}, item_id="item-2")
        result = run_cycle(self.queue, self.state, self.ledger,
                           workdir=self.dir, now=BASE_TIME)
        self.assertEqual(result, {"processed": 2, "skipped_duplicates": 0,
                                  "errors": 0, "stopped": False})
        self.assertEqual(len(self._ledger_rows()), 2)
        state = load_state(self.state)
        self.assertEqual(state["processed_count"], 2)
        self.assertEqual(state["cycles_run"], 1)

    def test_trava_de_integridade_nao_reprocessa(self):
        enqueue(self.queue, {"kind": "a"}, item_id="item-1")
        run_cycle(self.queue, self.state, self.ledger,
                  workdir=self.dir, now=BASE_TIME)
        # Segundo ciclo sobre a mesma fila: nada e reprocessado.
        result = run_cycle(self.queue, self.state, self.ledger,
                           workdir=self.dir, now=BASE_TIME)
        self.assertEqual(result["processed"], 0)
        self.assertEqual(result["skipped_duplicates"], 1)
        self.assertEqual(len(self._ledger_rows()), 1)
        # Item duplicado enfileirado depois tambem e ignorado.
        enqueue(self.queue, {"kind": "a-dup"}, item_id="item-1")
        result = run_cycle(self.queue, self.state, self.ledger,
                           workdir=self.dir, now=BASE_TIME)
        self.assertEqual(result["processed"], 0)
        self.assertEqual(result["skipped_duplicates"], 2)
        self.assertEqual(len(self._ledger_rows()), 1)

    def test_estado_sobrevive_a_reinicio(self):
        # Simula reinicio: novo objeto de estado lido do disco.
        enqueue(self.queue, {"kind": "a"}, item_id="item-1")
        run_cycle(self.queue, self.state, self.ledger,
                  workdir=self.dir, now=BASE_TIME)
        state = load_state(self.state)
        self.assertIn("item-1", state["processed_ids"])

    def test_parada_segura_e_retomada(self):
        enqueue(self.queue, {"kind": "a"}, item_id="item-1")
        enqueue(self.queue, {"kind": "b"}, item_id="item-2")
        request_stop(self.dir)
        self.assertTrue(stop_requested(self.dir))
        result = run_cycle(self.queue, self.state, self.ledger,
                           workdir=self.dir, now=BASE_TIME)
        self.assertTrue(result["stopped"])
        self.assertEqual(result["processed"], 0)
        self.assertEqual(len(self._ledger_rows()), 0)
        self.assertTrue(resume(self.dir))
        self.assertFalse(stop_requested(self.dir))
        result = run_cycle(self.queue, self.state, self.ledger,
                           workdir=self.dir, now=BASE_TIME)
        self.assertFalse(result["stopped"])
        self.assertEqual(result["processed"], 2)

    def test_parada_a_meio_da_fila_nao_perde_itens(self):
        calls = {"n": 0}

        def handler(item):
            calls["n"] += 1
            if calls["n"] == 1:
                request_stop(self.dir)  # pedido chega durante o ciclo
            return {"ok": True}

        enqueue(self.queue, {"kind": "a"}, item_id="item-1")
        enqueue(self.queue, {"kind": "b"}, item_id="item-2")
        enqueue(self.queue, {"kind": "c"}, item_id="item-3")
        result = run_cycle(self.queue, self.state, self.ledger,
                           handler=handler, workdir=self.dir,
                           now=BASE_TIME)
        # O item em curso termina; os restantes ficam para a retomada.
        self.assertEqual(result["processed"], 1)
        self.assertTrue(result["stopped"])
        resume(self.dir)
        result = run_cycle(self.queue, self.state, self.ledger,
                           handler=handler, workdir=self.dir,
                           now=BASE_TIME)
        self.assertEqual(result["processed"], 2)
        self.assertEqual(load_state(self.state)["processed_count"], 3)

    def test_erro_num_item_nao_derruba_o_ciclo(self):
        def handler(item):
            if item["id"] == "item-bad":
                raise ValueError("falha sintetica")
            return {"ok": True}

        enqueue(self.queue, {"kind": "a"}, item_id="item-1")
        enqueue(self.queue, {"kind": "bad"}, item_id="item-bad")
        enqueue(self.queue, {"kind": "c"}, item_id="item-3")
        result = run_cycle(self.queue, self.state, self.ledger,
                           handler=handler, workdir=self.dir,
                           now=BASE_TIME)
        self.assertEqual(result["processed"], 2)
        self.assertEqual(result["errors"], 1)
        rows = self._ledger_rows()
        self.assertEqual([r["status"] for r in rows],
                         ["ok", "error", "ok"])

    def test_evaluate_janelas_a_partir_do_ledger(self):
        # 3 entradas escritas diretamente no ledger: uma agora, uma ha
        # 2 h, uma ha 10 dias.
        rows = [
            {"item_id": "a", "started_at": BASE_TIME,
             "finished_at": BASE_TIME, "duration_s": 0.1,
             "status": "ok", "result": {}},
            {"item_id": "b", "started_at": BASE_TIME - 2 * 3600,
             "finished_at": BASE_TIME - 2 * 3600, "duration_s": 0.2,
             "status": "ok", "result": {}},
            {"item_id": "c", "started_at": BASE_TIME - 10 * 86400,
             "finished_at": BASE_TIME - 10 * 86400, "duration_s": 0.3,
             "status": "error", "result": {}},
        ]
        self.ledger.write_text("".join(json.dumps(r) + "\n" for r in rows),
                               encoding="utf-8")
        report = evaluate(self.ledger, now=BASE_TIME)
        self.assertEqual(report["1h"]["entries"], 1)
        self.assertEqual(report["24h"]["entries"], 2)
        self.assertEqual(report["7d"]["entries"], 2)
        self.assertEqual(report["30d"]["entries"], 3)
        self.assertEqual(report["24h"]["success_rate"], 1.0)
        self.assertEqual(report["30d"]["success_rate"], 2 / 3)
        self.assertAlmostEqual(report["30d"]["mean_duration_s"], 0.2)

    def test_evaluate_sem_amostra_nao_inventa_taxa(self):
        report = evaluate(self.ledger, now=BASE_TIME)
        for window in ("1h", "24h", "7d", "30d"):
            self.assertEqual(report[window]["entries"], 0)
            self.assertIsNone(report[window]["success_rate"])
            self.assertIsNone(report[window]["mean_duration_s"])

    def test_default_handler_nao_tem_efeitos_externos(self):
        result = default_handler({"id": "x",
                                  "payload": {"kind": "teste"}})
        self.assertEqual(result["kind"], "teste")
        self.assertIn("sem efeitos externos", result["summary"])


if __name__ == "__main__":
    unittest.main()
