"""Dados da Operação Financeira: operações registradas e candles 1 h (zips Binance Vision), com corte duro < 2026-12-16."""
from __future__ import annotations

import csv
import io
import json
import os
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
OPS = RAIZ / "research/fase24/auditoria_24k/OPERACOES_24K.json"
CORTE_S = int(datetime(2026, 12, 16, tzinfo=timezone.utc).timestamp())
INICIO_S = int(datetime(2025, 3, 1, tzinfo=timezone.utc).timestamp())
H = 3600
ATIVOS = ("BTCUSDT", "ETHUSDT")
PASTA_ZIPS = os.environ.get("OP_ZIPS", "")


def ts(s: str) -> int:
    return int(datetime.strptime(s, "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc).timestamp())


def ler_candles(pasta) -> dict:
    """{ativo: dict com arrays t,o,h,l,c,v em grade horária regular}. Descarta (com erro) qualquer vela >= corte."""
    brutos: dict = {}
    for nome in sorted(os.listdir(pasta)):
        if not nome.endswith(".zip"):
            continue
        ativo = nome.split("-")[0]
        d = brutos.setdefault(ativo, {})
        with zipfile.ZipFile(os.path.join(pasta, nome)) as z:
            for m in z.namelist():
                if not m.endswith(".csv"):
                    continue
                for lin in csv.reader(io.TextIOWrapper(z.open(m), "utf-8")):
                    if not lin or not lin[0].isdigit():
                        continue
                    t = int(lin[0])
                    t = t // 10**6 if t > 10**14 else t // 1000
                    if t >= CORTE_S:
                        raise ValueError(f"vela reservada (>= 2026-12-16) em {nome}")
                    if t in d:
                        raise ValueError(f"duplicada {ativo} {t}")
                    d[t] = (float(lin[1]), float(lin[2]), float(lin[3]), float(lin[4]), float(lin[5]))
    return {a: _grade(d) for a, d in brutos.items() if a in ATIVOS}


def _grade(d: dict) -> dict:
    t0, t1 = min(d), max(d)
    n = (t1 - t0) // H + 1
    faltam = [t0 + i * H for i in range(n) if (t0 + i * H) not in d]
    if faltam:
        raise ValueError(f"lacunas na grade horária: {len(faltam)} (primeira {faltam[0]})")
    a = np.array([d[t0 + i * H] for i in range(n)], dtype=float)
    return {"t0": t0, "t": t0 + H * np.arange(n), "o": a[:, 0], "h": a[:, 1], "l": a[:, 2], "c": a[:, 3], "v": a[:, 4]}


def carregar_ops() -> list:
    return json.loads(OPS.read_text("utf-8"))["operacoes"]


_RE = re.compile(r"SMA10=([\d.]+) SMA30=([\d.]+) ADX=([\d.]+)")


def parse_motivo(txt: str):
    m = _RE.search(txt or "")
    if not m:
        return None
    s10, s30, adx = map(float, m.groups())
    return {"spread_sma": s10 / s30 - 1.0, "adx": adx}


def indexar(ops: list, velas: dict) -> list:
    """Anexa índices de entrada/saída (posição na grade do ativo) e verifica a convenção ref_entrada = fechamento(e-1)."""
    out = []
    for o in ops:
        v = velas[o["ativo"]]
        e = (ts(o["entrada"]) - v["t0"]) // H
        x = (ts(o["saida"]) - v["t0"]) // H
        r = dict(o)
        r["e"], r["x"] = int(e), int(x)
        r["N"] = o["quantidade"] * o["preco_ref_entrada"]
        r["r"] = o["preco_ref_saida"] / o["preco_ref_entrada"] - 1.0
        out.append(r)
    return out
