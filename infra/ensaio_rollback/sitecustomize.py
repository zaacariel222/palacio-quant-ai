"""SÓ NO ENSAIO (entra por PYTHONPATH; o código das versões não muda). Desvia a Testnet para a corretora FALSA,
recusa qualquer outro destino e, se pedido, congela o processo num comando SQL para ele ser morto ali."""
import json
import os
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request

_abrir = urllib.request.urlopen


def _urlopen(pedido, *args, **kwargs):
    if isinstance(pedido, str):
        pedido = urllib.request.Request(pedido)
    destino = urllib.parse.urlsplit(pedido.full_url).hostname
    if destino in ("127.0.0.1", "localhost", "corretora"):
        return _abrir(pedido, *args, **kwargs)
    if destino != "testnet.binance.vision":
        raise urllib.error.URLError(f"ensaio: rede fechada para {destino}")
    corpo = json.dumps({"method": pedido.get_method(), "url": pedido.full_url,
                        "headers": dict(pedido.header_items())}).encode()
    return _abrir(urllib.request.Request("http://corretora:9000/binance", data=corpo, method="POST"), *args, **kwargs)


urllib.request.urlopen = _urlopen

if os.environ.get("PALACIO_ENSAIO_TRAVAR"):
    _inicio, _vez = os.environ["PALACIO_ENSAIO_TRAVAR"].rsplit("|", 1)
    _visto = [0]

    class _Conexao(sqlite3.Connection):
        def execute(self, sql, *args):
            if sql.startswith(_inicio):
                _visto[0] += 1
                if _visto[0] == int(_vez):
                    print("ENSAIO_TRAVADO", flush=True)
                    time.sleep(600)
            return super().execute(sql, *args)

    _conectar = sqlite3.connect
    sqlite3.connect = lambda *a, **k: _conectar(*a, **{"factory": _Conexao, **k})
