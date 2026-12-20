"""Roda DENTRO dos contêineres. `conectar`, `comprar`, `conferir` e `arquivo` usam o código da versão que está na
imagem; `estado` e `controle` não (lêem o SQLite direto / falam com a corretora falsa)."""
import glob
import json
import os
import sqlite3
import sys
import urllib.request
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

PASTA = "/app/data/contas/testnet"


def controle(corpo: str) -> dict:
    pedido = urllib.request.Request("http://corretora:9000/controle", data=corpo.encode(), method="POST")
    with urllib.request.urlopen(pedido, timeout=10) as r:
        return json.load(r)


def estado() -> dict:
    saida = {}
    pasta = PASTA if os.path.isdir(PASTA) else PASTA + ".em-reversao"
    for f in sorted(glob.glob(f"{pasta}/*.db")):
        db = sqlite3.connect(f)
        try:
            linhas = lambda sql: [list(r) for r in db.execute(sql)]
            carteira = db.execute("SELECT value FROM state WHERE key='carteira'").fetchone()
            saida[Path(f).name] = {
                "chave": [r[1] for r in db.execute("PRAGMA table_info(tn_execucoes)") if r[5]],
                "integridade": db.execute("PRAGMA integrity_check").fetchone()[0],
                "ordens": linhas("SELECT client_id,symbol,side,status,order_id,quantity,executed_qty FROM tn_ordens "
                                 "ORDER BY client_id"),
                "execucoes": linhas("SELECT trade_id,client_id,symbol,side,price,qty FROM tn_execucoes "
                                    "ORDER BY client_id,trade_id"),
                "carteira": json.loads(carteira[0]) if carteira else None,
                "auditoria": linhas("SELECT hash FROM audit ORDER BY id")}
        except sqlite3.Error as exc:
            saida[Path(f).name] = {"erro": str(exc)}
        finally:
            db.close()
    return saida


def da_aplicacao(comando: str, args: list[str]):
    from palacio.contas import chave
    if comando == "arquivo":
        return f"{chave(args[0])}.db"
    from palacio.exchange.cli import contas_do_ambiente
    from palacio.schemas import Action, Decision, Evidence, Kind, utcnow
    contas = contas_do_ambiente()
    conta = contas.de(args[0])
    if comando == "conectar":
        letra = args[0][-1]
        conta.conectar(letra.upper() * 64, letra * 64, "ensaio")
        return {"conectada": True}
    if comando == "comprar":
        symbol, now = args[1], utcnow()
        quote = contas.cotacao(symbol, Decimal(2))
        d = Decision(action=Action.BUY, symbol=symbol, quantity=Decimal(1), price=quote.price, rationale="ensaio",
                     evidence=(Evidence(statement="cotação", source="ensaio", observed_at=now, kind=Kind.FACT),),
                     created_at=now, valid_until=now + timedelta(seconds=60))
        try:
            return conta.executar(d, quote, now)
        except Exception as exc:  # noqa: BLE001 - é o que o ensaio quer mostrar na versão incompatível
            return {"excecao": f"{type(exc).__name__}: {exc}"}
    if comando == "conferir":
        r = conta.reconciliar()
        return {"ok": r["ok"], "problemas": r["problemas"], "parada": conta.parada,
                "auditoria_integra": conta.store.verify_audit()}
    raise SystemExit(f"comando desconhecido: {comando}")


if __name__ == "__main__":
    comando, args = sys.argv[1], sys.argv[2:]
    if comando == "controle":
        saida = controle(args[0])
    elif comando == "estado":
        saida = estado()
    else:
        saida = da_aplicacao(comando, args)
    print("RESULTADO " + json.dumps(saida, default=str))
