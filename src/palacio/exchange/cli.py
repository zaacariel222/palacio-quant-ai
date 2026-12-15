"""Comandos de servidor da Testnet (Fase 10). Executados pelo proprietário na VPS; nunca recebem chaves por argumento.

  python -m palacio testnet-chave --arquivo /root/palacio-credenciais.chave   # gera a chave mestra (fora do git)
  python -m palacio testnet-conectar --conta <id>     # pede chave e segredo pelo teclado, sem eco
  python -m palacio testnet-status --conta <id>
  python -m palacio testnet-automatico --conta <id> --ativar | --desativar
  python -m palacio testnet-ordem-teste --conta <id> --symbol BTCUSDT --usdt 20 --lado BUY|CLOSE
  python -m palacio testnet-reconciliar --conta <id>
  python -m palacio testnet-parar --conta <id> [--liquidar]
  python -m palacio testnet-retomar --conta <id>
A ordem de teste é CONTROLADA e rotulada como tal: não é decisão dos agentes; passa pelo mesmo caminho
(motor de risco → executor → Testnet → reconciliação) para comprovar a integração.
"""
from __future__ import annotations

import getpass
import json
import os
import sys
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

COMANDOS = ("chave", "conectar", "status", "automatico", "ordem-teste", "reconciliar", "parar", "retomar")


def adicionar_comandos(commands) -> None:
    for nome in COMANDOS:
        p = commands.add_parser(f"testnet-{nome}")
        if nome == "chave":
            p.add_argument("--arquivo", required=True)
            continue
        p.add_argument("--conta", required=True, help="id da conta (o arquivo usa só o hash)")
        if nome == "automatico":
            g = p.add_mutually_exclusive_group(required=True)
            g.add_argument("--ativar", action="store_true")
            g.add_argument("--desativar", action="store_true")
        if nome == "parar":
            p.add_argument("--liquidar", action="store_true")
        if nome == "ordem-teste":
            p.add_argument("--symbol", default="BTCUSDT")
            p.add_argument("--usdt", type=Decimal, default=Decimal("20"))
            p.add_argument("--lado", choices=("BUY", "CLOSE"), default="BUY")


def contas_do_ambiente(env=os.environ):
    from palacio.exchange.contas_testnet import ContasTestnet
    from palacio.risk.limits import load_limits
    base = Path(env["PALACIO_CONTAS_DIR"]) if env.get("PALACIO_CONTAS_DIR") else Path(env.get("PALACIO_DATA", "data")) / "contas"
    limits = load_limits(Path(env.get("PALACIO_CONFIG", "config")) / "risk_limits.yaml")
    return ContasTestnet.do_ambiente(base / "testnet", limits, env)


def _volatilidade(symbol: str) -> Decimal | None:
    """ATR/preço (1h) dos dados públicos, como no ciclo dos agentes."""
    import time
    from palacio.data.binance import BinanceClient
    from palacio.quant.indicators import atr
    now = int(time.time() * 1000)
    rows = BinanceClient().klines(symbol, "1h", now - 60 * 3_600_000, now)
    highs, lows, closes = ([float(r[i]) for r in rows] for i in (2, 3, 4))
    v = atr(highs, lows, closes)
    return None if v is None else Decimal(str(round(v / closes[-1] * 100, 4)))


def ordem_teste(contas, user: str, symbol: str, usdt: Decimal, lado: str) -> dict:
    from palacio.schemas import Action, Decision, Evidence, Kind, utcnow
    conta = contas.de(user)
    antes = conta.cliente().conta()
    quote = contas.cotacao(symbol, _volatilidade(symbol) if lado == "BUY" else None)
    now = utcnow()
    held = conta.carteira().positions.get(symbol)
    qty = (usdt / quote.price) if lado == "BUY" else held
    if not qty:
        return {"erro": "a conta não tem posição gerida neste ativo"}
    d = Decision(action=Action.BUY if lado == "BUY" else Action.CLOSE, symbol=symbol, quantity=qty, price=quote.price,
                 rationale="ORDEM DE TESTE CONTROLADA (Fase 10) — não é decisão dos agentes; comprova o caminho "
                           "motor de risco → executor → Binance Spot Testnet → reconciliação",
                 evidence=(Evidence(statement=f"cotação da Testnet {symbol}: {quote.price}", source=quote.source,
                                    observed_at=quote.observed_at, kind=Kind.FACT),),
                 dedupe_key=f"teste_controlado:{uuid4().hex}", created_at=now, valid_until=now + timedelta(seconds=60))
    resultado = conta.executar(d, quote, now, origem="teste_controlado")
    reconciliacao = conta.reconciliar(idade_min=0)
    depois = conta.cliente().conta()
    base, cot = symbol.removesuffix("USDT"), "USDT"
    saldo = lambda info: {b["asset"]: b["free"] for b in info["balances"] if b["asset"] in (base, cot)}
    return {"rotulo": "ORDEM DE TESTE CONTROLADA (não é decisão dos agentes)", "ambiente": "binance spot testnet",
            "cotacao_testnet": str(quote.price), "volatilidade_pct": None if quote.volatility_pct is None
            else str(quote.volatility_pct), "resultado": resultado,
            "ordem": next((o for o in conta.ordens(5) if o["client_id"] == resultado.get("client_id")), None),
            "execucoes": [e for e in conta.execucoes(20) if e["client_id"] == resultado.get("client_id")],
            "reconciliacao": reconciliacao, "saldo_antes": saldo(antes), "saldo_depois": saldo(depois),
            "carteira_gerida": conta.resumo() | {"posicoes": {s: str(q) for s, q in conta.carteira().positions.items()}}}


def executar(args) -> int:
    nome = args.command.removeprefix("testnet-")
    if nome == "chave":
        from palacio.exchange.cofre import nova_chave
        alvo = Path(args.arquivo)
        if alvo.exists():
            print("arquivo já existe; não sobrescrevo uma chave mestra", file=sys.stderr)
            return 1
        fd = os.open(alvo, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(nova_chave() + "\n")
        print(json.dumps({"chave_mestra_gravada_em": str(alvo), "permissao": "600"}, ensure_ascii=False))
        return 0
    contas = contas_do_ambiente()
    if not contas.disponivel:
        print(json.dumps({"erro": f"Testnet indisponível: {contas.motivo}"}, ensure_ascii=False))
        return 1
    conta, por = contas.de(args.conta), "cli-servidor"
    if nome == "conectar":
        key = getpass.getpass("API Key da Binance Spot Testnet (não aparece na tela): ")
        secret = getpass.getpass("Secret Key da Binance Spot Testnet (não aparece na tela): ")
        out = conta.conectar(key, secret, por)
        del key, secret
    elif nome == "status":
        out = conta.resumo()
    elif nome == "automatico":
        conta.definir_automatico(bool(args.ativar), por)
        out = conta.resumo()
    elif nome == "ordem-teste":
        out = ordem_teste(contas, args.conta, args.symbol, args.usdt, args.lado)
    elif nome == "reconciliar":
        out = conta.reconciliar(idade_min=0)
    elif nome == "parar":
        out = conta.parada_emergencia(por, args.liquidar)
    else:
        out = conta.retomar(por)
    print(json.dumps(out, indent=2, ensure_ascii=False, default=str))
    return 0
