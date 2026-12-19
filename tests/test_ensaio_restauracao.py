"""Ensaio de restauração (infra/ensaio_restauracao.py) com dados sintéticos; a parte do Postgres é manual."""
import hashlib
import importlib.util
import io
import json
import tarfile
from pathlib import Path

import pytest

from palacio import backup_contas
from palacio.store import Store

_spec = importlib.util.spec_from_file_location(
    "ensaio_restauracao", Path(__file__).resolve().parents[1] / "infra" / "ensaio_restauracao.py")
ensaio = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ensaio)


def _copias(tmp: Path, conteudo_no_manifesto: bytes = b"registro\n") -> Path:
    contas = tmp / "origem"
    contas.mkdir()
    store = Store(contas / "usuario-secreto.db")
    store.log("teste", {"n": 1})
    store.close()
    copias = tmp / "copias"
    backup_contas.uma_vez(contas, copias / "contas")
    (copias / "pesquisa").mkdir()
    manifesto = json.dumps({"arquivos": {"a.log": {"sha256": hashlib.sha256(conteudo_no_manifesto).hexdigest()}}})
    with tarfile.open(copias / "pesquisa" / "p-1.tar.gz", "w:gz") as tar:
        for nome, dados in (("p/MANIFEST.json", manifesto.encode()), ("p/a.log", b"registro\n")):
            info = tarfile.TarInfo(nome)
            info.size = len(dados)
            tar.addfile(info, io.BytesIO(dados))
    return copias


def test_ensaio_aprova_apaga_a_pasta_e_nao_expoe_nomes(tmp_path):
    r = ensaio.ensaio(_copias(tmp_path), tmp_path / "trabalho", sem_banco=True)
    assert r["aprovado"] and r["carteiras"]["cadeias_integras"] == 1 and r["pesquisa"]["divergentes"] == 0
    assert not (tmp_path / "trabalho").exists()
    assert "usuario-secreto" not in json.dumps(r)


def test_ensaio_reprova_arquivo_divergente(tmp_path):
    r = ensaio.ensaio(_copias(tmp_path, b"outro"), tmp_path / "trabalho", sem_banco=True)
    assert not r["aprovado"] and r["pesquisa"]["divergentes"] == 1


def test_ensaio_nao_toca_pasta_que_ja_existe(tmp_path):
    (tmp_path / "trabalho").mkdir()
    (tmp_path / "trabalho" / "meu").write_text("x")
    with pytest.raises(FileExistsError):
        ensaio.ensaio(tmp_path, tmp_path / "trabalho", sem_banco=True)
    assert (tmp_path / "trabalho" / "meu").exists()


def test_filtro_remove_so_o_que_o_postgres_antigo_nao_entende(tmp_path):
    (tmp_path / "e.sql").write_bytes(
        b"\\restrict abc123\nSET transaction_timeout = 0;\nCOPY t FROM stdin;\n\\restrict x y\n\\.\n\\unrestrict abc123\n")
    ensaio.filtrar_sql(tmp_path / "e.sql", tmp_path / "s.sql")
    assert (tmp_path / "s.sql").read_bytes() == b"COPY t FROM stdin;\n\\restrict x y\n\\.\n"
