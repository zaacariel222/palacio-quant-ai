"""M9 missão 6: coleta MÍNIMA e somente leitura para validar fontes. No máximo 10 GET, <= 1 requisição por segundo, sem credenciais, sem POST.
Corte duro: nenhuma informação com data >= 2026-12-16. Os arquivos baixados ficam FORA do git (pasta passada como argumento).
Uso: python research/m9/fontes/coletar.py <pasta_de_saida_fora_do_git>"""
import json
import sys
import time
import urllib.request
from pathlib import Path

CORTE_MS = 1797379200000          # 2026-12-16T00:00:00Z
FIM_MS = CORTE_MS - 1
MAX_GET = 10
n_get = 0
log = []


def get(url, destino=None, ate=2_000_000):
    global n_get
    if n_get >= MAX_GET:
        raise SystemExit("limite de 10 GET atingido")
    time.sleep(1.1)
    n_get += 1
    req = urllib.request.Request(url, headers={"User-Agent": "pesquisa-simulacao/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            corpo = r.read(ate)
            log.append({"n": n_get, "url": url, "status": r.status, "bytes": len(corpo), "content_type": r.headers.get("Content-Type")})
    except Exception as e:                                     # registra e segue: falha também é achado de disponibilidade
        log.append({"n": n_get, "url": url, "erro": f"{type(e).__name__}: {e}"})
        return None
    if destino:
        Path(destino).write_bytes(corpo)
    return corpo


def main(pasta):
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
    get(f"{S3}?delimiter=/&prefix=data/futures/um/monthly/fundingRate/BTCUSDT/&max-keys=4", pasta / "lista_funding_mensal.xml")
    get(f"{S3}?delimiter=/&prefix=data/futures/um/daily/metrics/BTCUSDT/&max-keys=3", pasta / "lista_metrics_diario.xml")
    f1 = get(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT&startTime=1740787200000&endTime={FIM_MS}&limit=1000", pasta / "funding_1.json")
    if f1:
        d = json.loads(f1)
        ultimo = d[-1]["fundingTime"] if d else 1740787200000
        get(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT&startTime={ultimo + 1}&endTime={FIM_MS}&limit=1000", pasta / "funding_2.json")
    get(f"https://fapi.binance.com/futures/data/openInterestHist?symbol=BTCUSDT&period=1d&limit=5&endTime={FIM_MS}", pasta / "oi_hist_teste.json")
    get(f"{S3.replace('s3-ap-northeast-1.amazonaws.com/', '')}/data/futures/um/daily/metrics/BTCUSDT/BTCUSDT-metrics-2025-03-01.zip".replace("https://data.binance.vision/data.binance.vision", "https://data.binance.vision"), pasta / "metrics_2025-03-01.zip", ate=500_000)
    get("https://raw.githubusercontent.com/binance/binance-public-data/master/README.md", pasta / "binance_public_data_README.md")
    get("https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint/perpetuals", pasta / "hl_perps_docs.html")
    (pasta / "log_requisicoes.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(json.dumps(log, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
