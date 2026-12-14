"""Fase 11 — dados históricos reais, CONGELADOS.

Baixa candles diários públicos (data-api.binance.vision, sem chave) desde o início de cada par, só candles
fechados, e grava um retrato imutável: um CSV por ativo + manifesto com sha256. Todo experimento lê só o
retrato; nada é baixado durante um experimento. Um retrato existente nunca é sobrescrito.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

URL = "https://data-api.binance.vision/api/v3/klines?symbol={s}&interval=1d&limit=1000&startTime={t}"
INICIO_MS = 1_483_228_800_000          # 2017-01-01: cada par começa quando passou a ser negociado
SIMBOLOS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT")
CAMPOS = ("open_time", "open", "high", "low", "close", "volume", "close_time")


def baixar(simbolo: str, agora_ms: int | None = None, abrir=urllib.request.urlopen) -> list[list]:
    agora_ms = agora_ms or int(time.time() * 1000)
    linhas, t = [], INICIO_MS
    while True:
        with abrir(URL.format(s=simbolo, t=t), timeout=30) as r:
            lote = json.loads(r.read())
        lote = [k for k in lote if int(k[6]) < agora_ms]          # só candles fechados
        if not lote:
            break
        linhas += [[int(k[0]), k[1], k[2], k[3], k[4], k[5], int(k[6])] for k in lote]
        t = int(lote[-1][0]) + 1
        if len(lote) < 999:
            break
    abertos = [l[0] for l in linhas]
    assert abertos == sorted(set(abertos)), "candles repetidos ou fora de ordem"
    return linhas


def _csv(linhas) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(CAMPOS)
    w.writerows(linhas)
    return buf.getvalue().encode()


def congelar(destino: Path, simbolos=SIMBOLOS, baixador=baixar) -> dict:
    destino = Path(destino)
    if (destino / "manifesto.json").exists():
        raise FileExistsError(f"retrato {destino} já existe; retratos são imutáveis")
    destino.mkdir(parents=True, exist_ok=True)
    manifesto = {"criado_em": datetime.now(timezone.utc).isoformat(), "fonte": "data-api.binance.vision 1d",
                 "ativos": {}}
    for s in simbolos:
        dados = _csv(baixador(s))
        (destino / f"{s}_1d.csv").write_bytes(dados)
        linhas = dados.decode().splitlines()[1:]
        manifesto["ativos"][s] = {"sha256": hashlib.sha256(dados).hexdigest(), "candles": len(linhas),
                                  "primeiro": _dia(linhas[0]), "ultimo": _dia(linhas[-1])}
    corpo = json.dumps(manifesto["ativos"], sort_keys=True).encode()
    manifesto["sha256_retrato"] = hashlib.sha256(corpo).hexdigest()
    (destino / "manifesto.json").write_text(json.dumps(manifesto, indent=2))
    return manifesto


def _dia(linha: str) -> str:
    return datetime.fromtimestamp(int(linha.split(",")[0]) / 1000, timezone.utc).date().isoformat()


def carregar(retrato: Path, simbolo: str) -> tuple[np.ndarray, list[str], str]:
    """Fechamentos, datas e sha256; recusa arquivo que não confere com o manifesto."""
    retrato = Path(retrato)
    man = json.loads((retrato / "manifesto.json").read_text())
    dados = (retrato / f"{simbolo}_1d.csv").read_bytes()
    sha = hashlib.sha256(dados).hexdigest()
    if sha != man["ativos"][simbolo]["sha256"]:
        raise ValueError(f"{simbolo}: arquivo alterado depois de congelado")
    linhas = dados.decode().splitlines()[1:]
    fech = np.array([float(l.split(",")[4]) for l in linhas])
    datas = [_dia(l) for l in linhas]
    return fech, datas, sha
