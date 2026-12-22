#!/usr/bin/env python3
"""Calcula MAE/MFE por operação usando candles 1h reconstruídos.
Convenção: entrada no fechamento de d, saída no fechamento de d+k (ajustar conforme motor).
Não inclui candles posteriores ao encerramento. NÃO EXECUTADO.
"""
import csv
import json
from pathlib import Path
from datetime import datetime, timezone

def load_candles(path: Path):
    with path.open() as f:
        r = csv.DictReader(f)
        return {int(row["open_time_ms"]): row for row in r}

def mae_mfe(op, candles):
    # simplificado: requer alinhamento temporal preciso com o motor
    # limites se trajetória intrabar desconhecida
    return {"mae": None, "mfe": None, "status": "requer_alinhamento_temporal"}

if __name__ == "__main__":
    print("Script pronto. Requer candles reconstruídos e alinhamento temporal com OPERACOES_24K.json.")
    print("Não executado. Resultados não inventados.")
