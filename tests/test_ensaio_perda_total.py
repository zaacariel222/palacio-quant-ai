"""Leitor do dump do PostgreSQL usado no ensaio de perda total (arquivo sintético no formato custom)."""
import sys
import zlib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "infra"))
from ensaio_perda_total import dump_para_sql  # noqa: E402


def inteiro(v):
    return bytes([v < 0]) + abs(v).to_bytes(4, "little")


def texto(s):
    return inteiro(-1) if s is None else inteiro(len(s.encode())) + s.encode()


def item(menor, ident, desc, defn, copia=None):
    b = inteiro(ident) + inteiro(bool(copia)) + texto("0") + texto("0") + texto("t") + texto(desc) + inteiro(2)
    b += texto(defn) + texto(None) + texto(copia) + texto("public") + texto("") + texto("heap")
    if menor >= 16:
        b += inteiro(ord("r"))
    return b + texto("dono") + texto("false") + texto("1") + texto(None) + bytes([2]) + bytes(8)


def dump(menor, comprimir=True, com_bloco=True):
    linhas = b"1\tabc\n\\.\n\n\n"
    b = b"PGDMP" + bytes([1, menor, 0, 4, 8, 1, int(comprimir)])
    b += b"".join(inteiro(0) for _ in range(7)) + texto("banco") + texto("17") + texto("17") + inteiro(3)
    b += item(menor, 1, "TABLE", "CREATE TABLE public.t (a int, b text);\n")
    b += item(menor, 2, "TABLE DATA", "", "COPY public.t (a, b) FROM stdin;\n")
    b += item(menor, 3, "ACL", "GRANT ALL ON TABLE public.t TO alguem;\n")
    if com_bloco:
        dados = zlib.compress(linhas) if comprimir else linhas
        b += b"\x01" + inteiro(2) + inteiro(len(dados)) + dados + inteiro(0)
    return b


@pytest.mark.parametrize("menor,comprimir", [(16, True), (15, False)])
def test_converte_em_sql(tmp_path, menor, comprimir):
    (tmp_path / "a.dump").write_bytes(dump(menor, comprimir))
    info = dump_para_sql(tmp_path / "a.dump", tmp_path / "a.sql")
    sql = (tmp_path / "a.sql").read_text("utf-8")
    assert info == {"formato": f"1.{menor}", "itens": 3, "tabelas_com_dados": 1, "comprimido": comprimir}
    assert "CREATE TABLE public.t" in sql and "COPY public.t (a, b) FROM stdin;\n1\tabc\n\\.\n" in sql
    assert "GRANT" not in sql


@pytest.mark.parametrize("conteudo", [b"lixo qualquer", dump(16, com_bloco=False), dump(16)[:-7]])
def test_recusa_arquivo_invalido_ou_incompleto(tmp_path, conteudo):
    (tmp_path / "a.dump").write_bytes(conteudo)
    with pytest.raises((ValueError, zlib.error)):
        dump_para_sql(tmp_path / "a.dump", tmp_path / "a.sql")
