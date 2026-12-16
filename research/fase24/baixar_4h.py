"""Fase 24-C: baixa candles de 4 h dos 323 pares da Fase 22, de 2019-01-01 até 2026-12-16 00:00 UTC (exclusivo).
Retomável; endpoint público sem chave; grava sha256 por arquivo em MANIFESTO_4h.json."""
import csv, hashlib, json, os, sys, time, urllib.parse, urllib.request
FIM, INI, PASSO = 1797379200000, 1546300800000, 4 * 3600000
man, saida = json.load(open(sys.argv[1])), sys.argv[2]
os.makedirs(saida, exist_ok=True)
for n, s in enumerate(sorted(man["incluidos"])):
    arq = os.path.join(saida, f"{s}_4h.csv"); t = INI
    if os.path.exists(arq):
        linhas = open(arq).read().strip().splitlines()
        if linhas: t = int(linhas[-1].split(",")[0]) + PASSO
    with open(arq, "a", newline="") as f:
        w = csv.writer(f)
        while t < FIM:
            q = urllib.parse.urlencode({"symbol": s, "interval": "4h", "startTime": t, "endTime": FIM - 1, "limit": 1000})
            for tent in range(6):
                try:
                    d = json.load(urllib.request.urlopen("https://data-api.binance.vision/api/v3/klines?" + q, timeout=30)); break
                except Exception:
                    time.sleep(3 * (tent + 1))
            else:
                raise SystemExit(f"falha em {s} {t}")
            if not d: break
            for k in d:
                if k[0] < FIM: w.writerow([k[0], k[1], k[2], k[3], k[4], k[5]])
            t = d[-1][0] + PASSO; f.flush(); time.sleep(0.12)
    print(n + 1, s, flush=True)
m = {"fonte": "https://data-api.binance.vision/api/v3", "intervalo": "4h", "inicio_ms": INI, "fim_ms_exclusivo": FIM,
     "arquivos": {x: hashlib.sha256(open(os.path.join(saida, x), "rb").read()).hexdigest() for x in sorted(os.listdir(saida)) if x.endswith(".csv")}}
json.dump(m, open(os.path.join(saida, "MANIFESTO_4h.json"), "w"), indent=1)
print("FIM_DOWNLOAD", len(m["arquivos"]))
