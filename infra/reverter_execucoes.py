#!/usr/bin/env python3
"""VOLTAR para uma versão anterior: devolve `tn_execucoes` ao formato antigo (trade_id como chave única).

A versão anterior grava com `ON CONFLICT(trade_id)` e, no banco já migrado, FALHA depois de a ordem ter saído. Rodar
com API e trabalhador PARADOS, antes de subir a versão antiga:  python infra/reverter_execucoes.py PASTA_TESTNET
Copia cada banco para `<arquivo>.antes-reverter` e não altera o banco em que dois negócios tenham o mesmo número.
Sai com erro se não achar banco de conta Testnet na pasta, se não reverter algum, ou se algum tiver conciliação de
caixa (a versão antiga não a conhece e deixaria a conta parada)."""
import sqlite3
import sys
from pathlib import Path

ANTIGA = ("CREATE TABLE tn_execucoes(trade_id BIGINT PRIMARY KEY, client_id TEXT, symbol TEXT, side TEXT, "
          "price TEXT, qty TEXT, quote_qty TEXT, commission TEXT, commission_asset TEXT, at TEXT)")


def reverter(arquivo: Path) -> str:
    db = sqlite3.connect(arquivo, isolation_level=None)
    try:
        chave = [r[1] for r in db.execute("PRAGMA table_info(tn_execucoes)") if r[5]]
        if not chave and not db.execute("SELECT 1 FROM sqlite_master WHERE name='tn_execucoes'").fetchone():
            return "ignorado: não é banco de conta Testnet"
        aviso = ""
        if db.execute("SELECT 1 FROM state WHERE key='ajuste_caixa' AND value NOT IN ('\"0\"', 'null')").fetchone():
            aviso = " AVISO: há conciliação de caixa; na versão antiga esta conta ficará parada"
        if chave == ["trade_id"]:
            return "nada a fazer" + aviso
        if db.execute("SELECT 1 FROM tn_execucoes GROUP BY trade_id HAVING COUNT(*)>1").fetchone():
            return "NÃO REVERTIDO: há dois negócios com o mesmo número; a versão antiga não os representa"
        copia = sqlite3.connect(f"{arquivo}.antes-reverter")
        db.backup(copia)
        copia.close()
        db.execute("BEGIN IMMEDIATE")
        db.execute("ALTER TABLE tn_execucoes RENAME TO tn_execucoes_nova")
        db.execute(ANTIGA)
        db.execute("INSERT INTO tn_execucoes SELECT * FROM tn_execucoes_nova")
        db.execute("DROP TABLE tn_execucoes_nova")
        db.execute("COMMIT")
        return "revertido" + aviso
    finally:
        db.close()


def principal(pasta: Path) -> int:
    resultados = {f.name: reverter(f) for f in sorted(pasta.glob("*.db"))} if pasta.is_dir() else {}
    for nome, texto in resultados.items():
        print(f"{nome}: {texto}")
    if all(t.startswith("ignorado") for t in resultados.values()):
        print(f"ERRO: nenhum banco de conta Testnet em {pasta}; nada foi revertido")
        return 1
    return 1 if any("NÃO" in t or "AVISO" in t for t in resultados.values()) else 0


if __name__ == "__main__":
    sys.exit(principal(Path(sys.argv[1])))
