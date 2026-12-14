from __future__ import annotations

import sqlite3
import sys
import tarfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preservacao as P  # noqa: E402


def make_state(d: Path) -> Path:
    d.mkdir()
    con = sqlite3.connect(d / "previsoes.sqlite")
    con.execute("CREATE TABLE previsoes(id INTEGER PRIMARY KEY, alvo INTEGER)")
    con.executemany("INSERT INTO previsoes(alvo) VALUES (?)", [(1,), (2,)])
    con.commit()
    con.close()
    (d / "checkpoint.json").write_text('{"hora": 1}', "utf-8")
    return d


def test_exporta_e_restaura_em_diretorio_independente(tmp_path):
    src = make_state(tmp_path / "rt")
    pac = P.exportar({"worker": src}, tmp_path / "bk")
    man = P.verificar(pac)
    assert man["arquivos"]["worker/previsoes.sqlite"]["sqlite"]["tabelas"] == {"previsoes": 2}
    dst = tmp_path / "restaurado"
    P.restaurar(pac, dst)
    con = sqlite3.connect(dst / "worker" / "previsoes.sqlite")
    assert con.execute("SELECT COUNT(*) FROM previsoes").fetchone()[0] == 2
    con.close()
    assert (dst / "worker" / "checkpoint.json").read_text("utf-8") == '{"hora": 1}'


def test_nao_sobrescreve_destino(tmp_path):
    pac = P.exportar({"w": make_state(tmp_path / "rt")}, tmp_path / "bk")
    dst = tmp_path / "ocupado"
    dst.mkdir()
    (dst / "x").write_text("1")
    with pytest.raises(P.PreservacaoErro, match="não está vazio"):
        P.restaurar(pac, dst)


def test_detecta_adulteracao(tmp_path):
    pac = P.exportar({"w": make_state(tmp_path / "rt")}, tmp_path / "bk")
    ex = tmp_path / "ex"
    with tarfile.open(pac) as t:
        t.extractall(ex, filter="data")
    root = next(ex.iterdir())
    (root / "w" / "checkpoint.json").write_text('{"hora": 999}', "utf-8")
    bad = tmp_path / "adulterado.tar.gz"
    with tarfile.open(bad, "w:gz") as t:
        t.add(root, arcname=root.name)
    with pytest.raises(P.PreservacaoErro, match="hash divergente"):
        P.verificar(bad)


@pytest.mark.parametrize("nome,conteudo", [
    (".env", "X=1"),
    ("config.json", '{"service_role": "abcdefghijklmnopqrstuvwxyz"}'),
    ("log.txt", "token eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abc"),
])
def test_recusa_credenciais(tmp_path, nome, conteudo):
    d = tmp_path / "rt"
    d.mkdir()
    (d / nome).write_text(conteudo, "utf-8")
    with pytest.raises(P.PreservacaoErro):
        P.exportar({"w": d}, tmp_path / "bk")


def test_sqlite_em_modo_wal_vira_arquivo_unico(tmp_path):
    d = tmp_path / "rt"
    d.mkdir()
    con = sqlite3.connect(d / "m.sqlite")
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("CREATE TABLE t(x)")
    con.execute("INSERT INTO t VALUES (1)")
    con.commit()                      # conexão aberta: -wal e -shm existem na origem
    pac = P.exportar({"w": d}, tmp_path / "bk")
    con.close()
    man = P.verificar(pac)
    assert set(man["arquivos"]) == {"w/m.sqlite"}
    assert man["arquivos"]["w/m.sqlite"]["sqlite"]["tabelas"] == {"t": 1}


def test_copia_externa_so_confirma_com_hash_completo_e_integra(tmp_path):
    origem = tmp_path / "o"
    origem.mkdir()
    (origem / "a.json").write_text('{"x": 1}', "utf-8")
    pacote = P.exportar({"dados": origem}, tmp_path / "pk")
    sha = P.sha256(pacote)
    reg = tmp_path / "registro.jsonl"
    assert P.conferir_copia(tmp_path / "nao-existe.tar.gz", sha, reg)["estado"] == "nao_confirmada"
    assert P.conferir_copia(pacote, sha[:16], reg)["motivo"].startswith("SHA-256 esperado inválido")
    copia = tmp_path / "externo" / pacote.name
    copia.parent.mkdir()
    copia.write_bytes(pacote.read_bytes())
    ok = P.conferir_copia(copia, sha.upper(), reg)
    assert ok["estado"] == "confirmada" and ok["hash_confere"] and ok["integro"]
    copia.write_bytes(pacote.read_bytes()[:-10])  # cópia truncada
    assert P.conferir_copia(copia, sha, reg)["motivo"] == "hash diferente do registrado"
    linhas = reg.read_text("utf-8").splitlines()
    assert len(linhas) == 4 and [__import__("json").loads(l)["estado"] for l in linhas].count("confirmada") == 1
