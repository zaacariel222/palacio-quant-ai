"""Testes do importador Binance — Fase 05.2 (W3).

Rode:  cd lab/data && python3 -m unittest test_binance_import -v

Nenhum teste toca na rede real: o transporte é substituído por um
stub local (fixture). A rede real só é usada por binance_import.py
quando corrido diretamente — ver DATA_ACQUISITION.md.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
import urllib.error

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import binance_import as bi  # noqa: E402

NOW = 1_797_166_800_000  # 2026-12-13T13:00:00Z, alinhado à hora cheia
STEP = 3_600_000  # 1h


def _candle(open_ms: int, close: float = 100.0, vol: float = 10.0) -> list:
    return [open_ms, f"{close:.2f}", f"{close + 1:.2f}", f"{close - 1:.2f}",
            f"{close:.2f}", f"{vol:.4f}", open_ms + STEP - 1,
            "1000.0", 50, "5.0", "500.0", "0"]


class FakeResp:
    def __init__(self, payload, headers=None):
        self._payload = payload
        self.headers = headers or {}

    def read(self):
        return json.dumps(self._payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class TestValidate(unittest.TestCase):
    def test_valid_candles_pass(self):
        rows = [_candle(NOW - 3 * STEP, 100), _candle(NOW - 2 * STEP, 101),
                _candle(NOW - STEP, 102)]
        valid, rejected, gaps = bi.validate_candles(rows, STEP, now_ms=NOW)
        self.assertEqual(len(valid), 3)
        self.assertEqual(rejected, 0)
        self.assertEqual(gaps, [])

    def test_rejects_bad_candles(self):
        good = _candle(NOW - 2 * STEP, 100)
        bad_high = _candle(NOW - STEP, 100)
        bad_high[2] = "50.00"  # high < close
        bad_zero = _candle(NOW - 3 * STEP, 100)
        bad_zero[4] = "0.00"
        bad_align = _candle(NOW - 4 * STEP + 1, 100)  # open_time desalinhado
        valid, rejected, gaps = bi.validate_candles(
            [good, bad_high, bad_zero, bad_align], STEP, now_ms=NOW)
        self.assertEqual(len(valid), 1)
        self.assertEqual(rejected, 3)

    def test_rejects_future_candle(self):
        future = _candle(NOW + STEP, 100)  # close_time no futuro
        valid, rejected, gaps = bi.validate_candles([future], STEP, now_ms=NOW)
        self.assertEqual(len(valid), 0)
        self.assertEqual(rejected, 1)

    def test_gap_detection(self):
        rows = [_candle(NOW - 4 * STEP, 100), _candle(NOW - STEP, 103)]
        valid, rejected, gaps = bi.validate_candles(rows, STEP, now_ms=NOW)
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0]["missing"], 2)


class TestFetchWithStub(unittest.TestCase):
    def setUp(self):
        self._orig = bi._http_get_json
        self.calls = []

    def tearDown(self):
        bi._http_get_json = self._orig

    def _stub(self, pages):
        """pages: lista de páginas a devolver por chamada, em ordem."""
        state = {"i": 0}

        def fake(url, timeout=30.0):
            self.calls.append(url)
            page = pages[min(state["i"], len(pages) - 1)]
            state["i"] += 1
            return page, {"x-mbx-used-weight-1m": "4"}
        return fake

    def test_fetch_paginates_backwards(self):
        # Página 1: 1000 candles (página cheia -> há mais histórico);
        # página 2: 2 candles mais antigos (página curta -> fim).
        page1 = [_candle(NOW - (1000 - k) * STEP, 100 + k * 0.01)
                 for k in range(1000)]
        page2 = [_candle(NOW - 1002 * STEP, 90.0),
                 _candle(NOW - 1001 * STEP, 91.0)]
        bi._http_get_json = self._stub([page1, page2])
        orig_now = bi._now_ms
        bi._now_ms = lambda: NOW
        try:
            client = bi.BinanceClient("https://stub.invalid")
            rows, report = client.fetch_closed("BTCUSDT", "1h", 1002)
        finally:
            bi._now_ms = orig_now
        self.assertEqual(len(rows), 1002)
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(rows[0][0], NOW - 1002 * STEP)
        self.assertEqual(rows[-1][0], NOW - STEP)
        self.assertEqual(report["source"], "real_binance")
        self.assertEqual(report["gaps"], [])
        self.assertEqual(report["incomplete_excluded"], 0)

    def test_fetch_drops_incomplete_candle(self):
        # Página curta (fim do histórico) com um candle em formação.
        page1 = [_candle(NOW - STEP, 102), _candle(NOW, 103)]
        bi._http_get_json = self._stub([page1])
        orig_now = bi._now_ms
        bi._now_ms = lambda: NOW
        try:
            client = bi.BinanceClient("https://stub.invalid")
            rows, report = client.fetch_closed("BTCUSDT", "1h", 10)
        finally:
            bi._now_ms = orig_now
        self.assertEqual(len(rows), 1)  # o candle em formação foi excluído
        self.assertEqual(report["incomplete_excluded"], 1)
        self.assertEqual(report["rows"], 1)
        self.assertEqual(report["source"], "real_binance")
        self.assertEqual(len(self.calls), 1)

    def test_retry_then_success_on_500(self):
        # O retry vive dentro de _http_get_json; o stub é o urlopen.
        import io
        attempts = {"n": 0}
        orig_urlopen = urllib.request.urlopen
        orig_sleep = bi.time.sleep
        bi.time.sleep = lambda s: None

        def flaky_urlopen(req, timeout=30.0):
            attempts["n"] += 1
            if attempts["n"] == 1:
                raise urllib.error.HTTPError(
                    req.full_url, 500, "err", {}, io.BytesIO(b""))
            return FakeResp({"serverTime": NOW})

        urllib.request.urlopen = flaky_urlopen
        try:
            client = bi.BinanceClient("https://stub.invalid")
            self.assertEqual(client.server_time(), NOW)
        finally:
            urllib.request.urlopen = orig_urlopen
            bi.time.sleep = orig_sleep
        self.assertEqual(attempts["n"], 2)

    def test_fail_fast_on_451(self):
        import io
        orig_urlopen = urllib.request.urlopen

        def blocked(req, timeout=30.0):
            raise urllib.error.HTTPError(
                req.full_url, 451, "restricted", {},
                io.BytesIO(b'{"code":0,"msg":"restricted"}'))

        urllib.request.urlopen = blocked
        try:
            client = bi.BinanceClient("https://stub.invalid")
            with self.assertRaises(bi.BinanceImportError):
                client.server_time()
        finally:
            urllib.request.urlopen = orig_urlopen


class TestSaveLoad(unittest.TestCase):
    def test_save_and_load_roundtrip_with_source(self):
        rows = [_candle(NOW - 2 * STEP, 100), _candle(NOW - STEP, 101)]
        report = {"source": "real_binance", "symbol": "BTCUSDT",
                  "interval": "1h", "retrieved_at": "2026-12-13T13:58:00+00:00",
                  "rows": 2, "gaps": [], "duplicates": 0, "rejected": 0,
                  "incomplete_excluded": 0}
        with tempfile.TemporaryDirectory() as d:
            csv_path, manifest_path = bi.save_dataset(rows, report, d)
            self.assertTrue(os.path.exists(csv_path))
            with open(manifest_path) as f:
                manifest = json.load(f)
            self.assertEqual(manifest["datasets"]["BTCUSDT_1h.csv"]["source"],
                             "real_binance")
            ds = bi.load_dataset(csv_path)
            self.assertEqual(ds["source"], "real_binance")
            self.assertEqual(ds["closes"], [100.0, 101.0])
            self.assertEqual(ds["rows"], 2)

    def test_load_without_manifest_is_unknown_never_real(self):
        rows = [_candle(NOW - STEP, 100)]
        with tempfile.TemporaryDirectory() as d:
            csv_path = os.path.join(d, "X_1h.csv")
            import csv as _csv
            with open(csv_path, "w", newline="") as f:
                w = _csv.writer(f)
                w.writerow(bi.CSV_COLUMNS)
                w.writerow(rows[0])
            ds = bi.load_dataset(csv_path)
            self.assertEqual(ds["source"], "unknown")


if __name__ == "__main__":
    unittest.main(verbosity=2)
