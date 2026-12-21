"""Leitura dos dados LOCAIS (fora do git). Corte duro: nenhuma vela com data >= 2026-12-16 é lida.
Pasta: variável PALACIO_DADOS_REAIS (com BTCUSDT_1h.csv e ETHUSDT_1h.csv). Nunca imprime nem grava velas."""
import csv
import os
from datetime import datetime, timezone
from pathlib import Path

CORTE_MS = int(datetime(2026, 12, 16, tzinfo=timezone.utc).timestamp() * 1000)
H = 3_600_000
RAIZ = Path(__file__).resolve().parents[2]
OPERACOES = RAIZ / "research/fase24/auditoria_24k/OPERACOES_24K.json"


def ms(texto: str) -> int:
    """'2025-03-02T09:00' (UTC) -> ms."""
    return int(datetime.fromisoformat(texto).replace(tzinfo=timezone.utc).timestamp() * 1000)


def pasta() -> Path:
    p = os.environ.get("PALACIO_DADOS_REAIS")
    if not p or not Path(p).is_dir():
        raise SystemExit("defina PALACIO_DADOS_REAIS com a pasta dos CSV de 1 h (dados locais, fora do git)")
    return Path(p)


def ler(ativo: str, base: Path | None = None) -> list[tuple]:
    base = base or pasta()
    with (base / f"{ativo}_1h.csv").open() as f:
        rows = [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])) for r in list(csv.reader(f))[1:]]
    rows = [r for r in rows if r[0] < CORTE_MS]
    assert rows and rows[-1][0] < CORTE_MS
    assert all(b[0] - a[0] == H for a, b in zip(rows, rows[1:])), "lacuna nas velas"
    return rows
