"""Leitor de candles históricos REAIS (Binance, 1 h) com GUARDA DOS DADOS RESERVADOS: nada a partir de 16/12/2026 00:00 UTC é lido.
Os CSVs ficam FORA do repositório (pasta local passada por variável/argumento); não são versionados."""
import csv
import os
from datetime import datetime, timezone
from pathlib import Path

from palacio.data.binance import Candle

RESERVA_MS = int(datetime(2026, 12, 16, tzinfo=timezone.utc).timestamp() * 1000)
H = 3_600_000


class ReservaViolada(Exception):
    pass


def pasta_padrao() -> Path:
    p = os.environ.get("PALACIO_DADOS_REAIS")
    if not p:
        raise SystemExit("defina PALACIO_DADOS_REAIS com a pasta que contém <ATIVO>_1h.csv (fora do repositório)")
    return Path(p)


def ler(simbolo: str, pasta: Path | None = None) -> list[Candle]:
    pasta = pasta or pasta_padrao()
    out = []
    with (pasta / f"{simbolo}_1h.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            t = int(r["t"])
            if t >= RESERVA_MS:                      # nunca entra na memória
                continue
            out.append(Candle(open_time=t, open=float(r["o"]), high=float(r["h"]), low=float(r["l"]), close=float(r["c"]), volume=float(r["v"])))
    if out and out[-1].open_time + H > RESERVA_MS:
        raise ReservaViolada(simbolo)
    return out
