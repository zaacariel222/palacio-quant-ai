"""Fase 06 — baixa candles públicos de 1 h da Binance e audita a integridade.

Somente biblioteca padrão; sem chave; API pública data-api.binance.vision.
Saída: research/fase06/data/<ATIVO>_1h.csv (t,o,h,l,c,v,qv) e MANIFEST.json com
SHA-256, primeiro/último candle, lacunas, duplicidades, timestamps no futuro,
candles não fechados, OHLC incoerente e saltos extremos.

Uso: python research/fase06/fetch_data.py [--ate 2026-12-12]
Reprodução independente: rode o mesmo comando e compare os hashes do manifesto.
"""
import hashlib
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://data-api.binance.vision/api/v3/klines"
SYMBOLS = ("BTCUSDT", "ETHUSDT", "BNBUSDT", "XRPUSDT", "ADAUSDT", "SOLUSDT")
HOUR = 3_600_000
OUT = Path(__file__).resolve().parent / "data"


def fetch(symbol: str, end_ms: int) -> list[list]:
    rows, start = [], 0
    while True:
        url = f"{BASE}?symbol={symbol}&interval=1h&startTime={start}&limit=1000"
        for attempt in range(5):
            try:
                with urllib.request.urlopen(url, timeout=30) as r:
                    page = json.loads(r.read())
                break
            except Exception:  # rede instável: tenta de novo com espera crescente
                if attempt == 4:
                    raise
                time.sleep(2 ** attempt)
        page = [k for k in page if k[0] < end_ms]
        if not page:
            return rows
        rows.extend(page)
        start = page[-1][0] + HOUR
        time.sleep(0.15)  # bem abaixo do limite de peso da API pública


def audit(symbol: str, rows: list[list], end_ms: int, now_ms: int) -> dict:
    times = [k[0] for k in rows]
    dup = len(times) - len(set(times))
    disorder = sum(1 for a, b in zip(times, times[1:]) if b <= a)
    gaps = [{"depois_de": iso(a), "faltam": (b - a) // HOUR - 1} for a, b in zip(times, times[1:]) if b - a > HOUR]
    incoherent = future = not_closed = zero_vol = 0
    jumps = []
    prev = None
    for k in rows:
        o, h, l, c, v = (float(x) for x in k[1:6])
        if min(o, h, l, c) <= 0 or h < max(o, c, l) or l > min(o, c, h):
            incoherent += 1
        if k[0] > now_ms:
            future += 1
        if k[6] >= end_ms or k[6] >= now_ms:  # close_time além do corte ou ainda aberto
            not_closed += 1
        if v == 0:
            zero_vol += 1
        if prev and abs(c / prev - 1) > 0.25:
            jumps.append({"em": iso(k[0]), "variacao_pct": round((c / prev - 1) * 100, 2)})
        prev = c
    return {"duplicados": dup, "fora_de_ordem": disorder, "lacunas": gaps,
            "candles_faltantes": sum(g["faltam"] for g in gaps), "timestamps_no_futuro": future,
            "nao_fechados": not_closed, "ohlc_incoerente": incoherent, "volume_zero": zero_vol,
            "saltos_acima_de_25pct_em_1h": jumps}


def iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def main():
    end = sys.argv[sys.argv.index("--ate") + 1] if "--ate" in sys.argv else "2026-12-12"
    end_ms = int(datetime.fromisoformat(end).replace(tzinfo=timezone.utc).timestamp() * 1000)
    now_ms = int(time.time() * 1000)
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {"fonte": BASE, "intervalo": "1h", "corte_exclusivo": iso(end_ms), "baixado_em": iso(now_ms), "arquivos": {}}
    for symbol in SYMBOLS:
        rows = fetch(symbol, end_ms)
        text = "t,o,h,l,c,v,qv\n" + "".join(f"{k[0]},{k[1]},{k[2]},{k[3]},{k[4]},{k[5]},{k[7]}\n" for k in rows)
        data = text.encode()
        name = f"{symbol}_1h.csv"
        (OUT / name).write_bytes(data)
        manifest["arquivos"][name] = {"sha256": hashlib.sha256(data).hexdigest(), "candles": len(rows),
                                      "primeiro": iso(rows[0][0]), "ultimo": iso(rows[-1][0]),
                                      "integridade": audit(symbol, rows, end_ms, now_ms)}
        print(symbol, len(rows), manifest["arquivos"][name]["primeiro"], "→", manifest["arquivos"][name]["ultimo"], flush=True)
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", "utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
