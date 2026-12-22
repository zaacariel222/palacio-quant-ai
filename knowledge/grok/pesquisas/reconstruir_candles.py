#!/usr/bin/env python3
"""Reconstrução de candles 1h BTCUSDT/ETHUSDT a partir de Binance Vision.
Não publica dados brutos. Normaliza microsegundos (pós-2025-01-01). Preserva corte < 2026-12-16.
NÃO EXECUTADO nesta sessão.
"""
import csv
import io
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import urlopen

BASE = "https://data.binance.vision/data/spot/daily/klines"
CORTE = datetime(2026, 12, 16, tzinfo=timezone.utc)
START = datetime(2025, 2, 1, tzinfo=timezone.utc)  # aquecimento
END = datetime(2026, 12, 15, tzinfo=timezone.utc)

def norm_ts(t: int) -> int:
    return t // 1000 if t > 10**13 else t  # μs → ms

def baixar_dia(symbol: str, dia: datetime) -> list:
    url = f"{BASE}/{symbol}/1h/{symbol}-1h-{dia.strftime('%Y-%m-%d')}.zip"
    try:
        with urlopen(url, timeout=30) as r:
            z = zipfile.ZipFile(io.BytesIO(r.read()))
            with z.open(z.namelist()[0]) as f:
                reader = csv.reader(io.TextIOWrapper(f))
                rows = []
                for row in reader:
                    if not row or not row[0].isdigit():
                        continue
                    ts = norm_ts(int(row[0]))
                    if datetime.fromtimestamp(ts/1000, tz=timezone.utc) >= CORTE:
                        continue
                    rows.append((ts, float(row[1]), float(row[2]), float(row[3]), float(row[4]), float(row[5])))
                return rows
    except Exception as e:
        print(f"Falha {url}: {e}")
        return []

def reconstruir(symbol: str, out: Path):
    all_rows = []
    d = START
    while d <= END:
        all_rows.extend(baixar_dia(symbol, d))
        d += timedelta(days=1)
    all_rows.sort(key=lambda x: x[0])
    # validações básicas
    ts = [r[0] for r in all_rows]
    gaps = [i for i in range(1, len(ts)) if ts[i] - ts[i-1] != 3600000]
    dups = len(ts) - len(set(ts))
    print(f"{symbol}: {len(all_rows)} candles, gaps={len(gaps)}, dups={dups}")
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["open_time_ms", "open", "high", "low", "close", "volume"])
        w.writerows(all_rows)

if __name__ == "__main__":
    outdir = Path("/tmp/candles_palacio")
    outdir.mkdir(exist_ok=True)
    for s in ["BTCUSDT", "ETHUSDT"]:
        reconstruir(s, outdir / f"{s}_1h.csv")
    print("Concluído. Candles em /tmp/candles_palacio (não publicados).")
