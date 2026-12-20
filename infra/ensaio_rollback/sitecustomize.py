"""SÓ NO ENSAIO (entra por PYTHONPATH; o código das versões não muda). Desvia a Testnet para a corretora FALSA,
recusa qualquer outro destino e, se pedido, congela o processo num comando SQL para ele ser morto ali."""
import json
import os
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request

# `OpenerDirector.open` cobre o `urlopen` (versão antiga) e o `build_opener().open` (versão nova)
_abrir = urllib.request.OpenerDirector.open


def _open(self, pedido, *args, **kwargs):
    if isinstance(pedido, str):
        pedido = urllib.request.Request(pedido)
    destino = urllib.parse.urlsplit(pedido.full_url).hostname
    if destino in ("127.0.0.1", "localhost", "corretora"):
        return _abrir(self, pedido, *args, **kwargs)
    if destino != "testnet.binance.vision":
        raise urllib.error.URLError(f"ensaio: rede fechada para {destino}")
    corpo = json.dumps({"method": pedido.get_method(), "url": pedido.full_url,
                        "headers": dict(pedido.header_items())}).encode()
    desvio = urllib.request.Request("http://corretora:9000/binance", data=corpo, method="POST")
    return _abrir(self, desvio, *args, **kwargs)


urllib.request.OpenerDirector.open = _open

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
