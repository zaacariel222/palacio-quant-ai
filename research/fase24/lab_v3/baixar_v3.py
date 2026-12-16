"""Fase 24-H: baixa o universo PONTUAL do Lab V3 — todos os 713 pares USDT elegíveis da Fase 22 (incluídos E excluídos
por histórico curto), inclusive deslistados que a exchangeInfo ainda lista. Endpoint público, sem chave. Retomável.

    python baixar_v3.py MANIFESTO_fase22.json PASTA INTERVALO(1d|4h)

Viés residual declarado: pares removidos por completo da exchangeInfo antes de 15/12/2026 não aparecem.
"""
import csv, hashlib, json, os, sys, time, urllib.parse, urllib.request

INI, FIM = 1514764800000, 1797379200000          # 2018-01-01 → 2026-12-16 00:00 UTC (exclusivo)
man, saida, iv = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
PASSO = {"1d": 86_400_000, "4h": 14_400_000}[iv]
os.makedirs(saida, exist_ok=True)
pares = sorted(set(man["incluidos"]) | set(man["excluidos"]))
status = {**{s: v["status"] for s, v in man["incluidos"].items()}, **{s: v["status"] for s, v in man["excluidos"].items()}}
for n, s in enumerate(pares):
    arq = os.path.join(saida, f"{s}_{iv}.csv"); t = INI
    if os.path.exists(arq):
        linhas = open(arq).read().strip().splitlines()
        if linhas: t = int(linhas[-1].split(",")[0]) + PASSO
    with open(arq, "a", newline="") as f:
        w = csv.writer(f)
        while t < FIM:
            q = urllib.parse.urlencode({"symbol": s, "interval": iv, "startTime": t, "endTime": FIM - 1, "limit": 1000})
            for tent in range(6):
                try:
                    d = json.load(urllib.request.urlopen("https://data-api.binance.vision/api/v3/klines?" + q, timeout=30)); break
                except Exception:
                    time.sleep(3 * (tent + 1))
            else:
                raise SystemExit(f"falha em {s} {t}")
            if not d: break
            for k in d:
                if k[0] < FIM: w.writerow([k[0], k[1], k[2], k[3], k[4], k[5], k[7]])   # k[7] = volume em USDT
            t = d[-1][0] + PASSO; f.flush(); time.sleep(0.12)
    print(n + 1, s, flush=True)
m = {"fonte": "https://data-api.binance.vision/api/v3", "intervalo": iv, "inicio_ms": INI, "fim_ms_exclusivo": FIM,
     "colunas": ["open_time", "open", "high", "low", "close", "volume_base", "volume_usdt"], "status_exchangeinfo": status,
     "arquivos": {x: hashlib.sha256(open(os.path.join(saida, x), "rb").read()).hexdigest() for x in sorted(os.listdir(saida)) if x.endswith(".csv")}}
json.dump(m, open(os.path.join(saida, f"MANIFESTO_{iv}.json"), "w"), indent=1)
print("FIM_DOWNLOAD", len(m["arquivos"]))
