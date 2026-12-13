"""Fase 06.2 — coleta das fontes públicas gratuitas avaliadas em F62-D (sem chave, sem custo).

- klines diários com volume comprador agressor (data-api.binance.vision, spot)
- taxa de financiamento do perpétuo (fapi.binance.com, pública, desde 2019-09)
- juros de 10 anos dos EUA (FRED DGS10, CSV público)
- transações on-chain por dia (api.blockchain.info charts)

Cada arquivo é gravado com SHA-256 em data/MANIFEST.json. Uso: python research/fase062/fontes.py
Os termos de uso de cada fonte devem ser revisados pelo proprietário antes de uso fora da pesquisa.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
UA = {"User-Agent": "pesquisa-quant/1.0"}


def get(url: str):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if attempt == 4:
                raise
            print("nova tentativa", url[:80], e)
            time.sleep(5 * (attempt + 1))


def klines(sym: str) -> list:
    out, start = [], 1_500_000_000_000
    while True:
        rows = json.loads(get(f"https://data-api.binance.vision/api/v3/klines?symbol={sym}&interval=1d&startTime={start}&limit=1000"))
        out += [[r[0], r[5], r[7], r[9], r[10], r[8]] for r in rows]   # t, volume, volume em USDT, compra agressora base, compra agressora USDT, nº negócios
        if len(rows) < 1000:
            break
        start = rows[-1][0] + 1
        time.sleep(0.5)
    now = int(time.time() * 1000)
    return [r for r in out if r[0] + 86_400_000 <= now]     # só dias fechados


def funding(sym: str) -> list:
    out, start = [], 1_560_000_000_000
    while True:
        rows = json.loads(get(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={sym}&startTime={start}&limit=1000"))
        out += [[r["fundingTime"], float(r["fundingRate"])] for r in rows]
        if len(rows) < 1000:
            break
        start = rows[-1]["fundingTime"] + 1
        time.sleep(0.5)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    DATA.mkdir(exist_ok=True)
    files = {}
    for sym in ("BTCUSDT", "ETHUSDT"):
        files[f"klines_1d_{sym}.json"] = json.dumps(klines(sym)).encode()
        files[f"funding_{sym}.json"] = json.dumps(funding(sym)).encode()
    files["fred_DGS10.csv"] = get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10")
    files["onchain_n_transactions.json"] = get("https://api.blockchain.info/charts/n-transactions?timespan=all&format=json&sampled=false")
    man = {"gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "arquivos": {}}
    for name, raw in files.items():
        (DATA / name).write_bytes(raw)
        man["arquivos"][name] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        print(name, len(raw), man["arquivos"][name]["sha256"][:16])
    (DATA / "MANIFEST.json").write_text(json.dumps(man, indent=1) + "\n", "utf-8")


if __name__ == "__main__":
    main()
