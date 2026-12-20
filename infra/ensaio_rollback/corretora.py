"""Corretora FALSA em HTTP para o ensaio de rollback (a mesma `tests/fake_testnet.py` dos testes)."""
import itertools
import json
import sys
import threading
import time
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, "/testes")
from fake_testnet import FakeTestnet  # noqa: E402

fake, trava, atraso = FakeTestnet(), threading.Lock(), [0.0]
for letra in "abcdefgh":
    fake.nova_conta(letra.upper() * 64, letra * 64)


class Pedido(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _responder(self, status, corpo):
        try:
            self.send_response(status)
            self.end_headers()
            self.wfile.write(corpo)
        except OSError:
            pass  # o processo foi morto enquanto esperava

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["content-length"])))
        if self.path == "/binance":
            headers = {("X-MBX-APIKEY" if k.lower() == "x-mbx-apikey" else k): v for k, v in d["headers"].items()}
            with trava:
                status, corpo = fake(d["method"], d["url"], headers, 10)
            if d["method"] == "POST":
                time.sleep(atraso[0])  # a ordem já executou; a resposta demora
            return self._responder(status, corpo)
        with trava:
            if "preco" in d:
                fake.precos.update({s: Decimal(p) for s, p in d["preco"].items()})
            if "proximo_id" in d:
                fake._ids = itertools.count(d["proximo_id"])
            atraso[0] = d.get("atraso", atraso[0])
            estado = {k: c["ordens"] for k, c in fake.contas.items()}
        self._responder(200, json.dumps({"ordens": estado, "enviadas": len(fake.enviadas)}).encode())


ThreadingHTTPServer(("0.0.0.0", 9000), Pedido).serve_forever()
