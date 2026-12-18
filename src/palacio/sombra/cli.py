"""Laboratório: reproduz o modo sombra sobre candles históricos REAIS anteriores à reserva (nunca lê 16/12/2026 em diante).
Uso: python -m palacio.sombra.cli replay --dados PASTA --pasta SAIDA --ciclos N [--inicio-idx I]"""
import argparse
import csv
import sys
from pathlib import Path

from palacio.data.binance import Candle
from palacio.sombra.motor import RESERVA_MS, MotorSombra, ParadaAutomatica
from palacio.sombra.relatorio import escrever


def ler(pasta: Path, simbolo: str) -> list[Candle]:
    with (pasta / f"{simbolo}_1h.csv").open(newline="") as f:
        return [Candle(open_time=int(r["t"]), open=float(r["o"]), high=float(r["h"]), low=float(r["l"]), close=float(r["c"]), volume=float(r["v"]))
                for r in csv.DictReader(f) if int(r["t"]) < RESERVA_MS]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("replay")
    ap.add_argument("--dados", required=True)
    ap.add_argument("--pasta", required=True)
    ap.add_argument("--ciclos", type=int, default=48)
    ap.add_argument("--inicio-idx", type=int, default=-500, help="índice (negativo = a partir do fim) do primeiro candle a processar")
    a = ap.parse_args(argv)
    simbolos = ("BTCUSDT", "ETHUSDT")
    series = {s: ler(Path(a.dados), s) for s in simbolos}
    m = MotorSombra(a.pasta, simbolos)
    try:
        for k in range(a.ciclos):
            for s in simbolos:
                v = series[s]
                i = (len(v) + a.inicio_idx if a.inicio_idx < 0 else a.inicio_idx) + k + 1
                m.ciclo(s, v[max(0, i - 150):i])
    except ParadaAutomatica as e:
        print("PARADA AUTOMÁTICA:", e)
    finally:
        m.fechar()
    print(escrever(Path(a.pasta)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
