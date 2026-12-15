"""Backup consistente das carteiras por conta: cópia íntegra, verificação, restauração em local separado."""
import sqlite3
import tarfile
from decimal import Decimal as D

import pytest

from palacio import backup_contas as bc
from palacio.contas import Contas
from conftest import NOW, ROOT, order, quote
from palacio.risk.limits import load_limits


def limits():
    return load_limits(ROOT / "config/risk_limits.yaml")


def _contas(tmp_path):
    c = Contas(tmp_path / "contas", limits(), D("10000"))
    for uid in ("conta-a", "conta-b"):
        c.de(uid)
    c.replicar(order(qty="1", price="100"), quote("100"), NOW, D("10000"))
    return c


def test_backup_verifica_e_restaura_em_local_separado(tmp_path):
    contas = _contas(tmp_path)
    pacote = bc.uma_vez(tmp_path / "contas", tmp_path / "bk")
    man = bc.verificar(pacote)
    assert len(man["carteiras"]) == 2 and all(v["integridade"] == "ok" for v in man["carteiras"].values())
    destino = tmp_path / "restaurado"
    bc.restaurar(pacote, destino)
    for nome, info in man["carteiras"].items():
        assert bc._info(destino / nome) == {k: info[k] for k in ("integridade", "linhas")}
    restauradas = Contas(destino, limits(), D("10000"))
    assert sorted(len(c.store.orders()) for c in restauradas.todas()) == sorted(len(c.store.orders()) for c in contas.todas()) == [1, 1]   # as duas existiam: as duas replicaram


def test_backup_com_escrita_em_andamento_continua_integro(tmp_path):
    contas = _contas(tmp_path)
    db = next((tmp_path / "contas").glob("*.db"))
    escritor = sqlite3.connect(db)
    escritor.execute("BEGIN IMMEDIATE")
    escritor.execute("CREATE TABLE IF NOT EXISTS _teste (x)")
    escritor.execute("INSERT INTO _teste VALUES (1)")      # transação aberta, não confirmada
    pacote = bc.uma_vez(tmp_path / "contas", tmp_path / "bk")
    escritor.rollback(); escritor.close()
    assert all("_teste" not in v["linhas"] for v in bc.verificar(pacote)["carteiras"].values())
    assert contas


def test_pacote_adulterado_e_recusado_e_destino_ocupado_nao_e_sobrescrito(tmp_path):
    _contas(tmp_path)
    pacote = bc.uma_vez(tmp_path / "contas", tmp_path / "bk")
    ocupado = tmp_path / "ocupado"; ocupado.mkdir(); (ocupado / "x.db").write_bytes(b"meu")
    with pytest.raises(RuntimeError, match="não está vazio"):
        bc.restaurar(pacote, ocupado)
    assert (ocupado / "x.db").read_bytes() == b"meu"
    adulterado = tmp_path / "adulterado.tar.gz"
    with tarfile.open(pacote) as src, tarfile.open(adulterado, "w:gz") as dst:
        for m in src.getmembers():
            f = src.extractfile(m) if m.isfile() else None
            if m.name.endswith(".db"):
                data = bytearray(f.read()); data[200] ^= 0xFF
                import io
                m.size = len(data); dst.addfile(m, io.BytesIO(bytes(data)))
            else:
                dst.addfile(m, f)
    with pytest.raises(Exception):
        bc.verificar(adulterado)


def test_sem_carteiras_nao_cria_pacote_e_mantem_so_os_ultimos(tmp_path):
    assert bc.uma_vez(tmp_path / "nada", tmp_path / "bk") is None
    _contas(tmp_path)
    from datetime import datetime, timezone, timedelta
    base = datetime(2026, 12, 14, tzinfo=timezone.utc)
    for i in range(4):
        bc.uma_vez(tmp_path / "contas", tmp_path / "bk", manter=2, agora=base + timedelta(hours=i))
    assert len(list((tmp_path / "bk").glob("contas-*.tar.gz"))) == 2


def test_backup_inclui_carteiras_da_testnet(tmp_path):
    """Fase 10/11: as carteiras da Testnet (subpasta testnet/) entram no pacote e voltam na restauração."""
    import sqlite3
    from palacio import backup_contas as b
    origem = tmp_path / "contas"
    (origem / "testnet").mkdir(parents=True)
    for nome in ("a.db", "testnet/a.db"):
        con = sqlite3.connect(origem / nome)
        con.execute("CREATE TABLE t(x)")
        con.execute("INSERT INTO t VALUES (1)")
        con.commit()
        con.close()
    pacote = b.uma_vez(origem, tmp_path / "bk")
    assert set(b.verificar(pacote)["carteiras"]) == {"a.db", "testnet/a.db"}
    b.restaurar(pacote, tmp_path / "volta")
    assert (tmp_path / "volta" / "testnet" / "a.db").exists()
