#!/usr/bin/env python3
"""Cálculo de MAE e MFE a partir de candles 1h reconstruídos.
Convenção: inclui vela de entrada, exclui vela de saída (fechamento anterior).
Recusa resultados incompletos. NÃO EXECUTADO.
"""
import csv
import json
from pathlib import Path
from datetime import datetime, timezone

def load_candles(path: Path) -> dict:
    if not path.exists() or path.stat().st_size == 0:
        raise ValueError("Arquivo de candles ausente ou vazio")
    with path.open() as f:
        r = csv.DictReader(f)
        candles = {}
        for row in r:
            ts = int(row["open_time_ms"])
            if ts in candles:
                raise ValueError("Duplicidade de timestamp")
            o, h, l, c = float(row["open"]), float(row["high"]), float(row["low"]), float(row["close"])
            if not (h >= max(o, c) >= min(o, c) >= l > 0):
                raise ValueError(f"OHLCV inválido em {ts}")
            candles[ts] = {"open": o, "high": h, "low": l, "close": c}
        if not candles:
            raise ValueError("Nenhum candle carregado")
        return candles

def calcular_mae_mfe(op: dict, candles: dict, ativo: str) -> dict:
    # Requer timestamps de entrada e saída alinhados ao motor
    # Janela: vela iniciada na entrada até a vela anterior à saída
    ts_ent = int(op.get("ts_entrada_ms", 0))
    ts_sai = int(op.get("ts_saida_ms", 0))
    if ts_ent >= ts_sai or ts_ent not in candles:
        return {"mae": None, "mfe": None, "status": "janela_invalida"}
    # Coletar highs/lows na janela
    highs, lows = [], []
    for ts in sorted(candles):
        if ts_ent <= ts < ts_sai:
            highs.append(candles[ts]["high"])
            lows.append(candles[ts]["low"])
    if not highs:
        return {"mae": None, "mfe": None, "status": "sem_candles_na_janela"}
    entry = op.get("preco_ref_entrada")
    if not entry or entry <= 0:
        return {"mae": None, "mfe": None, "status": "preco_entrada_invalido"}
    mfe = (max(highs) / entry - 1) * 100
    mae = (min(lows) / entry - 1) * 100
    return {"mae": round(mae, 4), "mfe": round(mfe, 4), "status": "ok"}

if __name__ == "__main__":
    print("Script corrigido. Requer candles reconstruídos e timestamps alinhados.")
    print("Recusa resultados incompletos. Não executado.")
