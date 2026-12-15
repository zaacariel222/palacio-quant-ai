"""Fase 22 — universo inédito e dados congelados (só biblioteca padrão; regras do PRE_REGISTRO.md, Seção 4).

    python universo.py congelar DESTINO      # baixa uma única vez; recusa se DESTINO já existir
    python universo.py verificar DESTINO     # confere sha256 de cada CSV contra o manifesto

API pública sem chave (data-api.binance.vision). Só candles diários FECHADOS antes de FIM_MS.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://data-api.binance.vision/api/v3"
FIM_MS = 1_797_292_800_000            # 2026-12-15T00:00:00Z
INICIO_MS = 1_483_228_800_000         # 2017-01-01
DIA_MS = 86_400_000
JA_EXAMINADOS = {"BTC", "ETH", "SOL", "BNB", "XRP", "ADA"}
ESTAVEIS_FIAT = {
    "USDC", "BUSD", "TUSD", "USDP", "PAX", "DAI", "FDUSD", "UST", "USTC", "USDS", "USDSB", "SUSD", "AEUR", "EUR",
    "EURI", "GBP", "AUD", "TRY", "BRL", "RUB", "UAH", "NGN", "ZAR", "PLN", "RON", "ARS", "JPY", "MXN", "COP", "CZK",
    "IDRT", "BIDR", "BKRW", "XUSD", "USD1", "BFUSD", "RLUSD", "PYUSD", "PAXG", "WBTC", "WBETH", "BETH"}
MIN_CANDLES = 1095
MAX_FALTAS = 0.01


def base_elegivel(base: str, cotacao: str) -> bool:
    """Regras 1–4 da Seção 4 (sem olhar preço)."""
    return (cotacao == "USDT" and base not in JA_EXAMINADOS and base not in ESTAVEIS_FIAT
            and not base.endswith(("UP", "DOWN", "BULL", "BEAR")))


def serie_elegivel(linhas: list[list]) -> tuple[bool, str]:
    """Regras 5–6: tamanho mínimo, faltas ≤ 1% e fechamentos positivos."""
    if len(linhas) < MIN_CANDLES:
        return False, f"só {len(linhas)} candles"
    abertos = [int(l[0]) for l in linhas]
    esperados = (abertos[-1] - abertos[0]) // DIA_MS + 1
    faltas = 1 - len(abertos) / esperados
    if faltas > MAX_FALTAS:
        return False, f"faltam {faltas:.2%} dos dias"
    if any(float(l[4]) <= 0 for l in linhas):
        return False, "fechamento não positivo"
    return True, "ok"


def _get(caminho: str, abrir=urllib.request.urlopen):
    for tentativa in range(4):
        try:
            with abrir(f"{BASE}/{caminho}", timeout=30) as r:
                return json.loads(r.read())
        except Exception:
            if tentativa == 3:
                raise
            time.sleep(2 * (tentativa + 1))


def klines(simbolo: str, abrir=urllib.request.urlopen) -> list[list]:
    linhas, t = [], INICIO_MS
    while True:
        lote = _get(f"klines?symbol={urllib.parse.quote(simbolo)}&interval=1d&limit=1000&startTime={t}&endTime={FIM_MS - 1}", abrir)
        lote = [k for k in lote if int(k[6]) < FIM_MS]
        if not lote:
            break
        linhas += [[int(k[0]), k[1], k[2], k[3], k[4], k[5]] for k in lote]
        t = int(lote[-1][0]) + 1
        if len(lote) < 1000:
            break
        time.sleep(0.15)
    abertos = [l[0] for l in linhas]
    assert abertos == sorted(set(abertos)), f"{simbolo}: candles repetidos ou fora de ordem"
    return linhas


def _csv(linhas) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["open_time", "open", "high", "low", "close", "volume"])
    w.writerows(linhas)
    return buf.getvalue().encode()


def congelar(destino: Path, abrir=urllib.request.urlopen) -> dict:
    if (destino / "MANIFESTO.json").exists():
        raise SystemExit(f"{destino} já está congelado: um retrato congelado nunca é sobrescrito")
    info = _get("exchangeInfo", abrir)
    pares = sorted((s["symbol"], s["baseAsset"], s["status"]) for s in info["symbols"]
                   if base_elegivel(s["baseAsset"], s["quoteAsset"]))
    destino.mkdir(parents=True, exist_ok=True)       # download interrompido: retoma com os CSV já gravados
    manifesto = {"criado_em": datetime.now(timezone.utc).isoformat(), "fim_ms": FIM_MS, "fonte": BASE,
                 "pares_listados_exchangeinfo": len(info["symbols"]), "pares_pre_filtro": len(pares),
                 "incluidos": {}, "excluidos": {}}
    for simbolo, base, status in pares:
        parcial = destino / f"{simbolo}.csv"
        if parcial.exists():                              # candle fechado não muda: reaproveita o já baixado
            with parcial.open() as fh:
                linhas = [[int(r[0]), *r[1:]] for r in list(csv.reader(fh))[1:]]
        else:
            linhas = klines(simbolo, abrir)
        ok, motivo = serie_elegivel(linhas) if linhas else (False, "sem candles")
        if not ok:
            manifesto["excluidos"][simbolo] = {"status": status, "motivo": motivo, "candles": len(linhas)}
            continue
        dados = _csv(linhas)
        (destino / f"{simbolo}.csv").write_bytes(dados)
        manifesto["incluidos"][simbolo] = {
            "status": status, "candles": len(linhas), "sha256": hashlib.sha256(dados).hexdigest(),
            "primeiro": datetime.fromtimestamp(linhas[0][0] / 1000, timezone.utc).date().isoformat(),
            "ultimo": datetime.fromtimestamp(linhas[-1][0] / 1000, timezone.utc).date().isoformat()}
    (destino / "MANIFESTO.json").write_text(json.dumps(manifesto, indent=1, sort_keys=True), "utf-8")
    return manifesto


def verificar(destino: Path) -> int:
    m = json.loads((destino / "MANIFESTO.json").read_text("utf-8"))
    ruins = [s for s, d in m["incluidos"].items()
             if hashlib.sha256((destino / f"{s}.csv").read_bytes()).hexdigest() != d["sha256"]]
    print(f"{len(m['incluidos'])} ativos, {len(ruins)} com sha256 divergente", ruins)
    return len(ruins)


if __name__ == "__main__":
    acao, destino = sys.argv[1], Path(sys.argv[2])
    if acao == "congelar":
        m = congelar(destino)
        print(f"incluídos {len(m['incluidos'])}, excluídos {len(m['excluidos'])}")
    else:
        sys.exit(verificar(destino))
