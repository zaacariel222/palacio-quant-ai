#!/usr/bin/env python3
"""Reconstrução de candles 1h BTCUSDT/ETHUSDT a partir de Binance Vision.
Rejeita séries vazias, lacunas, duplicidades e OHLCV inválido.
Normaliza microsegundos (pós-2025-01-01). Preserva corte < 2026-12-16.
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
START = datetime(2025, 2, 1, tzinfo=timezone.utc)
END = datetime(2026, 12, 15, tzinfo=timezone.utc)

def norm_ts(t: int) -> int:
    return t // 1000 if t > 10**13 else t

def validar_ohlcv(rows: list) -> None:
    if not rows:
        raise ValueError("Série vazia")
    for ts, o, h, l, c, v in rows:
        if not (h >= max(o, c) >= min(o, c) >= l > 0 and v >= 0):
            raise ValueError(f"OHLCV inválido em {ts}")
    ts_list = [r[0] for r in rows]
    if len(ts_list) != len(set(ts_list)):
        raise ValueError("Duplicidades detectadas")
    gaps = [i for i in range(1, len(ts_list)) if ts_list[i] - ts_list[i-1] != 3600000]
    if gaps:
        raise ValueError(f"Lacunas detectadas: {len(gaps)}")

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
        raise RuntimeError(f"Falha no download {url}: {e}") from e

def reconstruir(symbol: str, out: Path):
    all_rows = []
    d = START
    while d <= END:
        day_rows = baixar_dia(symbol, d)
        all_rows.extend(day_rows)
        d += timedelta(days=1)
    all_rows.sort(key=lambda x: x[0])
    validar_ohlcv(all_rows)
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["open_time_ms", "open", "high", "low", "close", "volume"])
        w.writerows(all_rows)
    print(f"{symbol}: {len(all_rows)} candles válidos")

if __name__ == "__main__":
    outdir = Path("/tmp/candles_palacio")
    outdir.mkdir(exist_ok=True)
    for s in ["BTCUSDT", "ETHUSDT"]:
        reconstruir(s, outdir / f"{s}_1h.csv")
    print("Concluído. Candles em /tmp (não publicados).")
