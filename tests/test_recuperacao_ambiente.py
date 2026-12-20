"""Recuperação em ambiente descartável: processo morto de verdade, banco e Redis que somem e voltam.

Processos filhos e bancos temporários; a queda de rede é um repassador TCP local que corta as conexões. Nada de VPS.
"""
import os
import socket
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from decimal import Decimal as D
from urllib.parse import urlsplit, urlunsplit

import pytest

from conftest import ROOT, order, quote
from palacio import service as servico
from palacio.db import Lease
from palacio.events import RedisBus
from palacio.schemas import Decision, utcnow
from palacio.store import Store
from test_service_api import make

PREPARO = """
import sys, time
from pathlib import Path
from palacio.db import Lease
from test_service_api import make
Lease.TTL = 3.0
pasta, alvo, marca = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
def parar_aqui(texto=""):
    tmp = marca.with_suffix(".tmp"); tmp.write_text(texto, encoding="utf-8"); tmp.replace(marca)
    time.sleep(120)
"""


@contextmanager
def filho(codigo, tmp_path, alvo):
    """Roda `codigo` em outro processo, espera ele avisar onde parou e o mata sem chance de limpar nada."""
    marca, erros = tmp_path / "marca", tmp_path / "filho.err"
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(str(ROOT / p) for p in ("src", "tests", "."))}
    with erros.open("wb") as saida:
        p = subprocess.Popen([sys.executable, "-c", PREPARO + codigo, str(tmp_path), alvo, str(marca)],
                             cwd=ROOT, env=env, stdout=saida, stderr=saida)
    try:
        limite = time.monotonic() + 60
        while not marca.exists():
            assert p.poll() is None and time.monotonic() < limite, erros.read_text(errors="replace")[-3000:]
            time.sleep(0.1)
        yield marca.read_text(encoding="utf-8")
    finally:
        p.kill()
        p.wait(timeout=30)


@contextmanager
def assumir(service, prazo_s=15.0):
    limite = time.monotonic() + prazo_s
    while True:
        with service.writer() as meu:
            if meu:
                yield
                return
        assert time.monotonic() < limite, "a concessão do processo morto não expirou"
        time.sleep(0.2)


def test_trabalhador_morto_no_meio_do_ciclo_e_recriado(tmp_path, target, monkeypatch):
    monkeypatch.setattr(Lease, "TTL", 3.0)
    codigo = """
service = make(pasta, url=alvo)
def travar(contexto):
    service.office.meeting_started("c1", contexto.symbol, "test")
    service.office.agent_started("ATLAS", "c1", "analisando", "test")
    parar_aqui()
service._orchestrate = travar
service.run_forever()
"""
    hora = int(time.time()) // 3600
    with filho(codigo, tmp_path, target):
        novo = make(tmp_path, url=target)
        assert novo.store.agent_states()["ATLAS"]["status"] == "working"
        with novo.writer() as meu:
            assert not meu                           # enquanto o outro vive, ninguém mais escreve
        sinal = novo.services().get("worker")        # ciclo travado: o batimento do trabalhador não aparece
        assert sinal is None or sinal["status"] == "down"
    with assumir(novo):
        assert novo.store.agent_states()["ATLAS"]["status"] != "working"
    reunioes = novo.run_once()
    if int(time.time()) // 3600 == hora:
        assert reunioes == []                        # o candle interrompido não é analisado de novo
    assert not novo.broker.fills and novo.broker.reconcile() is None and novo.store.verify_audit()


def test_morto_logo_apos_executar_nao_duplica_a_ordem(tmp_path, target, monkeypatch):
    monkeypatch.setattr(Lease, "TTL", 3.0)
    codigo = """
from conftest import order, quote
from palacio.schemas import utcnow
service = make(pasta, url=alvo)
with service.writer() as meu:
    assert meu
    agora = utcnow()
    decisao = order(qty="1", now=agora)
    _, fill = service.broker.execute(decisao, quote(at=agora), agora)
    assert fill
    parar_aqui(decisao.model_dump_json())
"""
    with filho(codigo, tmp_path, target) as texto:
        pass
    decisao = Decision.model_validate_json(texto)
    novo = make(tmp_path, url=target)
    with assumir(novo):
        caixa = novo.broker.portfolio.cash
        assert len(novo.broker.fills) == 1 and novo.broker.portfolio.positions == {"BTCUSDT": D("1")}
        resultado, fill = novo.broker.execute(decisao, quote(at=utcnow()), utcnow())
        assert fill is None and "ordem duplicada" in resultado.reasons
        assert novo.broker.portfolio.cash == caixa and novo.broker.reconcile() is None
    assert novo.store.verify_audit()


def test_morto_dentro_de_uma_transacao_nao_deixa_metade(tmp_path, target):
    codigo = """
from palacio.store import Store
store = Store(alvo)
with store.db.transaction():
    store.put("meia_gravacao", 1)
    store.log("meia_gravacao", {})
    parar_aqui()
"""
    Store(target).close()
    with filho(codigo, tmp_path, target):
        pass
    store = Store(target)
    assert store.get("meia_gravacao") is None and not store.events("meia_gravacao")
    store.put("depois", 2)                           # a trava do processo morto foi liberada
    assert store.get("depois") == 2 and store.verify_audit()
    store.close()


class Repassador:
    """TCP local entre o Palácio e o servidor; `cortar` derruba tudo e recusa novas conexões."""

    def __init__(self, destino: tuple[str, int]):
        self.destino, self.no_ar, self.pares = destino, True, []
        self.escuta = socket.create_server(("127.0.0.1", 0))
        self.porta = self.escuta.getsockname()[1]
        threading.Thread(target=self._aceitar, daemon=True).start()

    def url(self, original: str) -> str:
        p = urlsplit(original)
        usuario = p.netloc.rpartition("@")[0]
        netloc = (usuario + "@" if usuario else "") + f"127.0.0.1:{self.porta}"
        return urlunsplit(p._replace(netloc=netloc))

    def _aceitar(self):
        while True:
            try:
                cliente, _ = self.escuta.accept()
            except OSError:
                return
            if not self.no_ar:
                cliente.close()
                continue
            servidor = socket.create_connection(self.destino, timeout=10)
            servidor.settimeout(None)
            self.pares += [cliente, servidor]
            for a, b in ((cliente, servidor), (servidor, cliente)):
                threading.Thread(target=self._copiar, args=(a, b), daemon=True).start()

    @staticmethod
    def _copiar(a, b):
        try:
            while dados := a.recv(65536):
                b.sendall(dados)
        except OSError:
            pass
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def cortar(self):
        self.no_ar = False
        for s in self.pares:
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            s.close()
        self.pares = []

    def voltar(self):
        self.no_ar = True

    def fechar(self):
        self.cortar()
        self.escuta.close()


def test_banco_indisponivel_e_de_volta(tmp_path):
    url = os.environ.get("PALACIO_TEST_DATABASE_URL")
    if not url:
        pytest.skip("PALACIO_TEST_DATABASE_URL ausente")         # o CI define
    import psycopg
    from uuid import uuid4
    esquema = f"r_{uuid4().hex}"
    partes = urlsplit(url)
    repasse = Repassador((partes.hostname, partes.port or 5432))
    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute(f"CREATE SCHEMA {esquema}")
        try:
            alvo = repasse.url(url) + f"?options=-csearch_path%3D{esquema}"
            service = make(tmp_path, url=alvo)
            assert len(service.run_once()) == 1
            repasse.cortar()
            for operacao in (lambda: service.store.get("last_cycle"), lambda: service.store.put("na_queda", 1),
                             service.run_once, service.run_forever):   # run_forever: o processo sai e o Docker recria
                with pytest.raises(psycopg.OperationalError):
                    operacao()
            repasse.voltar()
            assert service.store.get("na_queda") is None             # escrita recusada não reaparece
            assert service.run_once() == [] or len(service.broker.fills) <= 2
            assert not service.errors and service.store.verify_audit()
            service.store.close()
        finally:
            repasse.fechar()
            admin.execute(f"DROP SCHEMA {esquema} CASCADE")


def test_redis_indisponivel_e_de_volta(redis_url):
    partes = urlsplit(redis_url)
    repasse = Repassador((partes.hostname, partes.port or 6379))
    ouvinte = RedisBus(repasse.url(redis_url))
    emissor = RedisBus(redis_url)

    def chegou(prazo_s=20.0) -> bool:
        antes, limite = ouvinte.version, time.monotonic() + prazo_s
        while time.monotonic() < limite:
            emissor.notify(1)
            time.sleep(0.3)
            if ouvinte.version > antes:
                return True
        return False

    try:
        ouvinte.start()
        assert chegou()
        repasse.cortar()
        assert ouvinte.ping() is False
        ouvinte.notify(2)                            # publicar sem Redis só registra o aviso
        repasse.voltar()
        assert chegou() and ouvinte.ping() is True   # reassina sozinho
    finally:
        ouvinte.stop()
        repasse.fechar()


def test_batimento_parado_marca_o_trabalhador_como_fora(tmp_path, monkeypatch):
    service = make(tmp_path)
    service.store.beat("worker")
    assert service.worker_alive() and service.services()["worker"]["status"] == "ok"
    monkeypatch.setattr(servico, "BEAT_LIMIT", 0)
    assert not service.worker_alive() and service.services()["worker"]["status"] == "down"
