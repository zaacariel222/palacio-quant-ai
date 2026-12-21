"""Leitor dos candles DIÁRIOS locais (fora do git). Corte duro: open_time <= 2026-12-14 00:00 UTC.
Pasta: variável de ambiente PALACIO_DADOS_1D (BTCUSDT_1d.csv, ETHUSDT_1d.csv; sem cabeçalho:
open_time_ms,open,high,low,close,volume). Nunca imprime nem grava candles; só hash e cobertura."""
import csv
import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

DIA = 86_400_000
CORTE_MS = 1_797_206_400_000                      # 2026-12-14 00:00 UTC (último candle diário aceito)
PROIBIDO_MS = 1_797_292_800_000 + DIA             # >= 2026-12-16: nunca lido (assert de segurança)
ATIVOS = ("BTCUSDT", "ETHUSDT")


def pasta() -> Path:
    p = os.environ.get("PALACIO_DADOS_1D")
    if not p or not Path(p).is_dir():
        raise SystemExit("defina PALACIO_DADOS_1D com a pasta dos CSV diários (dados locais, fora do git)")
    return Path(p)


def ler_ativo(caminho) -> dict:
    caminho = Path(caminho)
    linhas = []
    with caminho.open(newline="") as f:
        for r in csv.reader(f):
            if not r or not r[0].strip().lstrip("-").isdigit():
                continue                                    # ignora cabeçalho, se houver
            t = int(r[0])
            if t > CORTE_MS:                                # dado após o corte: descartado SEM ser convertido/guardado
                linhas.append(None)
                continue
            linhas.append((t, float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])))
    descartadas = sum(1 for x in linhas if x is None)
    linhas = [x for x in linhas if x is not None]
    assert linhas, "arquivo vazio após o corte"
    a = np.array(linhas, dtype=float)
    t = a[:, 0].astype(np.int64)
    assert t.max() <= CORTE_MS and t.max() < PROIBIDO_MS, "dado após o corte duro"
    assert np.all(np.diff(t) == DIA), "lacuna ou desordem nos candles diários"
    return {"t": t, "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": a[:, 5], "descartadas_pos_corte": descartadas}


def carregar(base: Path | None = None) -> dict:
    base = Path(base) if base else pasta()
    d = {a: ler_ativo(base / f"{a}_1d.csv") for a in ATIVOS}
    assert np.array_equal(d["BTCUSDT"]["t"], d["ETHUSDT"]["t"]), "BTC e ETH não alinhados"
    return d


def _data(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d")


def meta(dados: dict, base: Path | None = None) -> dict:
    """Hash SHA-256 do arquivo (bytes) e cobertura; sem preços."""
    base = Path(base) if base else pasta()
    out = {"corte_open_time_ms": CORTE_MS, "corte_data": _data(CORTE_MS)}
    for a, d in dados.items():
        arq = base / f"{a}_1d.csv"
        h = hashlib.sha256(arq.read_bytes()).hexdigest()
        corte = hashlib.sha256()                              # hash só das linhas <= corte (o que de fato foi usado)
        for linha in arq.read_bytes().splitlines(keepends=True):
            ini = linha.split(b",", 1)[0].strip()
            if ini.isdigit() and int(ini) <= CORTE_MS:
                corte.update(linha)
        t = d["t"]
        out[a] = {"sha256": h, "sha256_linhas_ate_o_corte": corte.hexdigest(), "n_candles": int(len(t)), "primeira_data": _data(int(t[0])), "ultima_data": _data(int(t[-1])),
                  "lacunas": int((np.diff(t) != DIA).sum()), "descartadas_pos_corte": int(d["descartadas_pos_corte"])}
    return out
