"""Barreira do reversor de bancos (rollback): a versão antiga só sobe quando TUDO foi revertido."""
import importlib.util
import sqlite3

from conftest import ROOT

spec = importlib.util.spec_from_file_location("reverter", ROOT / "infra" / "reverter_execucoes.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

NOVA = ("CREATE TABLE tn_execucoes(trade_id BIGINT, client_id TEXT, symbol TEXT, side TEXT, price TEXT, qty TEXT, "
        "quote_qty TEXT, commission TEXT, commission_asset TEXT, at TEXT, PRIMARY KEY(symbol, trade_id, client_id))")


def banco(pasta, nome, negocios=(1,), status="executada", ajuste=None):
    pasta.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(pasta / f"{nome}.db", isolation_level=None)
    db.execute(NOVA)
    db.execute("CREATE TABLE tn_ordens(client_id TEXT, status TEXT)")
    db.execute("CREATE TABLE state(key TEXT PRIMARY KEY, value TEXT)")
    db.execute("INSERT INTO tn_ordens VALUES ('c', ?)", (status,))
    for i, numero in enumerate(negocios):
        db.execute("INSERT INTO tn_execucoes(trade_id,client_id,symbol) VALUES (?,?,'BTCUSDT')", (numero, f"c{i}"))
    if ajuste:
        db.execute("INSERT INTO state VALUES ('ajuste_caixa', ?)", (f'"{ajuste}"',))
    db.close()


def barrada(pasta):
    return pasta.is_file() and pasta.with_name("testnet.em-reversao").is_dir() and mod.verificar(pasta) == 1


def linhas(arquivo):
    db = sqlite3.connect(arquivo)
    try:
        return db.execute("SELECT COUNT(*) FROM tn_execucoes").fetchone()[0]
    finally:
        db.close()


def test_sucesso_libera_e_passa_na_verificacao(tmp_path):
    pasta = tmp_path / "testnet"
    banco(pasta, "a")
    assert mod.verificar(pasta) == 1  # ainda no formato novo
    assert mod.proteger(pasta) == 0 and pasta.is_dir() and mod.verificar(pasta) == 0
    assert (pasta / "a.db.antes-reverter").is_file() and mod.proteger(pasta) == 0


def test_colisao_deixa_a_barreira_e_liberar_devolve_sem_perder(tmp_path):
    pasta = tmp_path / "testnet"
    banco(pasta, "a", negocios=(7, 7))
    banco(pasta, "b")
    assert mod.proteger(pasta) == 1 and barrada(pasta)
    assert mod.proteger(pasta) == 1 and barrada(pasta)  # repetir não solta
    assert mod.liberar(pasta) == 0 and pasta.is_dir() and mod.liberar(pasta) == 0
    assert linhas(pasta / "a.db") == 2


def test_banco_com_defeito_e_ordem_desconhecida_bloqueiam(tmp_path):
    pasta = tmp_path / "testnet"
    banco(pasta, "a")
    (pasta / "b.db").write_bytes(b"isto nao e um banco" * 100)
    assert mod.proteger(pasta) == 1 and barrada(pasta)
    mod.liberar(pasta)
    (pasta / "b.db").unlink()
    banco(pasta, "c", status="nao_enviada")
    assert mod.proteger(pasta) == 1 and barrada(pasta)


def test_conciliacao_de_caixa_so_passa_com_aceite(tmp_path):
    pasta = tmp_path / "testnet"
    banco(pasta, "a", ajuste="-12.5")
    assert mod.proteger(pasta) == 2 and barrada(pasta)
    assert mod.proteger(pasta, aceitar_conta_parada=True) == 0 and pasta.is_dir()


def test_interrompido_no_meio_fica_barrado(tmp_path, monkeypatch):
    pasta = tmp_path / "testnet"
    banco(pasta, "a")
    banco(pasta, "b")
    original = mod.reverter

    def morre_no_segundo(arquivo):
        if arquivo.name == "b.db":
            raise KeyboardInterrupt
        return original(arquivo)

    monkeypatch.setattr(mod, "reverter", morre_no_segundo)
    try:
        mod.proteger(pasta)
    except KeyboardInterrupt:
        pass
    assert barrada(pasta)
    monkeypatch.setattr(mod, "reverter", original)
    assert mod.proteger(pasta) == 0 and mod.verificar(pasta) == 0


def test_pasta_errada_nao_instala_barreira(tmp_path):
    assert mod.proteger(tmp_path / "nao-existe") == 1
    (tmp_path / "contas").mkdir()
    db = sqlite3.connect(tmp_path / "contas" / "x.db")
    db.execute("CREATE TABLE outra(a)")
    db.close()
    assert mod.proteger(tmp_path / "contas") == 1 and (tmp_path / "contas").is_dir()
    (tmp_path / "testnet").mkdir()
    assert mod.proteger(tmp_path / "testnet") == 0  # nenhuma conta Testnet: nada impede


def test_ordem_em_andamento_e_recuperacao_pendente_bloqueiam(tmp_path):
    for i, status in enumerate(("enviando", "incerta", "aberta")):
        pasta = tmp_path / str(i) / "testnet"
        banco(pasta, "a", status=status)
        assert mod.proteger(pasta) == 1 and barrada(pasta)
    pasta = tmp_path / "r" / "testnet"
    banco(pasta, "a")
    (pasta / "RESTAURADO").write_text("marca-1", encoding="utf-8")
    assert mod.proteger(pasta) == 1 and barrada(pasta)
    mod.liberar(pasta)
    db = sqlite3.connect(pasta / "a.db", isolation_level=None)
    db.execute("INSERT INTO state VALUES ('recuperado', '\"marca-1\"')")  # concluída por uma pessoa
    db.close()
    assert mod.proteger(pasta) == 0
