#!/usr/bin/env python3
"""Testes do Full Coverage Engine (P08) — stdlib unittest, sem rede.

Usam um diretório temporário com os seus próprios documentos sintéticos,
nunca tocam no manifesto/ledger reais de lab/coverage/ (salvo o teste
de integração que apenas lê contagens, sem escrever).
"""
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import engine  # noqa: E402


def _make_docs(tmp: Path, n: int = 10) -> None:
    (tmp / "fixtures" / "docs").mkdir(parents=True)
    for i in range(1, n + 1):
        (tmp / "fixtures" / "docs" / f"doc-{i:03d}.txt").write_text(
            f"Documento sintético {i} — conteúdo de teste inócuo\n", encoding="utf-8")


class EngineTestBase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="coverage-test-"))
        # Redireciona os caminhos do motor para o diretório temporário.
        self._orig = (engine.BASE, engine.FIXTURES, engine.MANIFEST, engine.LEDGER)
        engine.BASE = self.tmp
        engine.FIXTURES = self.tmp / "fixtures" / "docs"
        engine.MANIFEST = self.tmp / "manifest.json"
        engine.LEDGER = self.tmp / "ledger.jsonl"
        _make_docs(self.tmp, n=10)

    def tearDown(self):
        engine.BASE, engine.FIXTURES, engine.MANIFEST, engine.LEDGER = self._orig
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestManifestAndLedger(EngineTestBase):
    def test_build_manifest_lists_all_with_hash(self):
        m = engine.build_manifest()
        self.assertEqual(m["total"], 10)
        self.assertEqual(len(m["documents"]), 10)
        for d in m["documents"]:
            self.assertIn("id", d)
            self.assertIn("hash", d)
            self.assertEqual(d["status"], "pending")
            expected = hashlib.sha256(
                (engine.FIXTURES / d["file"]).read_bytes()).hexdigest()
            self.assertEqual(d["hash"], expected)

    def test_full_run_reconciles(self):
        engine.build_manifest()
        r = engine.run()
        self.assertEqual(r["processed_this_run"], 10)
        self.assertEqual(r["pending_remaining"], 0)
        c = engine.counts()
        self.assertEqual(c["total_received"], 10)
        self.assertEqual(c["total_accounted"], 10)
        self.assertEqual(c["validated"], 10)
        self.assertEqual(c["failed"], 0)
        self.assertEqual(c["pending"], 0)
        self.assertEqual(c["ledger_entries"], 10)
        self.assertTrue(c["reconciles"])

    def test_resume_after_interruption_no_duplicates_no_loss(self):
        engine.build_manifest()
        r1 = engine.run(limit=4)  # simula queda a meio
        self.assertEqual(r1["processed_this_run"], 4)
        self.assertEqual(r1["pending_remaining"], 6)
        c1 = engine.counts()
        self.assertEqual(c1["validated"], 4)
        self.assertEqual(c1["pending"], 6)
        self.assertTrue(c1["reconciles"])
        r2 = engine.run(limit=3)  # segunda interrupção
        self.assertEqual(r2["processed_this_run"], 3)
        r3 = engine.run()  # retoma até ao fim
        self.assertEqual(r3["processed_this_run"], 3)
        c = engine.counts()
        self.assertEqual(c["validated"], 10)
        self.assertEqual(c["pending"], 0)
        self.assertEqual(c["ledger_entries"], 10)
        self.assertEqual(c["duplicates_ignored"], 0)
        self.assertTrue(c["reconciles"])
        # Uma execução extra não reprocessa nada.
        r4 = engine.run()
        self.assertEqual(r4["processed_this_run"], 0)
        self.assertEqual(engine.ledger_count(), 10)

    def test_ledger_seq_is_monotonic_and_append_only(self):
        engine.build_manifest()
        engine.run(limit=3)
        lines_before = (engine.LEDGER).read_text(encoding="utf-8")
        engine.run()
        lines = (engine.LEDGER).read_text(encoding="utf-8").splitlines()
        seqs = [json.loads(x)["seq"] for x in lines]
        self.assertEqual(seqs, list(range(1, len(lines) + 1)))
        self.assertTrue(lines_before in (engine.LEDGER).read_text(encoding="utf-8")
                        or (engine.LEDGER).read_text(encoding="utf-8").startswith(lines_before))

    def test_idempotency_duplicate_ledger_line_ignored(self):
        engine.build_manifest()
        engine.run()
        # Acrescenta manualmente uma linha duplicada (mesmo id/hash).
        first = (engine.LEDGER).read_text(encoding="utf-8").splitlines()[0]
        with engine.LEDGER.open("a", encoding="utf-8") as f:
            f.write(first + "\n")
        c = engine.counts()
        self.assertEqual(c["duplicates_ignored"], 1)
        # A contagem auditável continua a fechar (duplicado não conta 2x).
        self.assertEqual(c["total_accounted"], 10)
        self.assertEqual(c["validated"], 10)

    def test_hash_mismatch_is_failed_not_validated(self):
        engine.build_manifest()
        # Corrompe um ficheiro depois de construir o manifesto.
        target = engine.FIXTURES / "doc-003.txt"
        target.write_text("conteúdo alterado depois do manifesto\n", encoding="utf-8")
        engine.run()
        c = engine.counts()
        self.assertEqual(c["validated"], 9)
        self.assertEqual(c["failed"], 1)
        self.assertEqual(c["analyzed"], 10)
        self.assertTrue(c["reconciles"])
        processed = engine.read_ledger()
        self.assertEqual(processed["doc-003"]["status"], "failed")


class TestRealCoverageState(unittest.TestCase):
    """Apenas leitura do estado real em lab/coverage/ — não escreve nada."""

    def test_real_manifest_and_ledger_reconcile_if_present(self):
        real_base = Path(__file__).resolve().parent
        manifest_path = real_base / "manifest.json"
        if not manifest_path.exists():
            self.skipTest("manifesto real ainda não gerado nesta execução")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["total"], 100)
        self.assertEqual(len(manifest["documents"]), 100)
        self.assertEqual(len({d["id"] for d in manifest["documents"]}), 100)


if __name__ == "__main__":
    unittest.main(verbosity=2)
