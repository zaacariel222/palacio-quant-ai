"""Baixa candles de 1 h (BTC e ETH) do endpoint público data-api.binance.vision, de 2019-01-01 até o início
da janela prospectiva (2026-12-16 00:00 UTC, exclusivo). Retomável; sem chave; nada após o início do teste."""
import csv, json, os, sys, time, urllib.request
FIM = 1797379200000            # 2026-12-16T00:00Z: dados do teste oficial NÃO entram
INI = 1546300800000            # 2019-01-01
saida = sys.argv[1]
for s in ("BTCUSDT", "ETHUSDT"):
    arq = os.path.join(saida, f"{s}_1h.csv")
    t = INI
    if os.path.exists(arq):
        with open(arq) as f:
            linhas = f.read().strip().splitlines()
        if linhas: t = int(linhas[-1].split(",")[0]) + 3600000
    with open(arq, "a", newline="") as f:
        w = csv.writer(f)
        while t < FIM:
            url = f"https://data-api.binance.vision/api/v3/klines?symbol={s}&interval=1h&startTime={t}&endTime={FIM-1}&limit=1000"
            for tent in range(5):
                try:
                    dados = json.load(urllib.request.urlopen(url, timeout=30)); break
                except Exception as e:
                    time.sleep(3 * (tent + 1))
            else:
                raise SystemExit(f"falha em {s} {t}")
            if not dados: break
            for k in dados:
                if k[0] < FIM: w.writerow([k[0], k[1], k[2], k[3], k[4], k[5]])
            t = dados[-1][0] + 3600000
            f.flush(); time.sleep(0.2)
    print(s, "ok")
