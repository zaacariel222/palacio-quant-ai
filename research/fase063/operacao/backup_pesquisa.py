"""Fase 06.3 — backup automático do estado da pesquisa usando o formato verificável de preservacao.py.

Exporta PALACIO_PESQUISA_DIR (e, opcionalmente, outras pastas) para PALACIO_BACKUP_DIR, verifica o pacote recém-criado,
mantém os N mais recentes (PALACIO_BACKUP_MANTER, padrão 14) e registra falha/alerta se algo der errado.
Cópia para fora da máquina: só se o proprietário configurar (ver BACKUP_AND_RECOVERY.md); nada é contratado aqui.

Uso: python research/fase063/operacao/backup_pesquisa.py [--a-cada-horas 24]
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import preservacao as pv  # noqa: E402
import supervisao as sv  # noqa: E402


def uma_vez(origem: Path, destino: Path, manter: int, extras: dict[str, Path] | None = None) -> Path:
    destino.mkdir(parents=True, exist_ok=True)
    origens = {"worker_prospectivo": origem, **(extras or {})}
    with_skip = {k: v for k, v in origens.items() if v.exists()}
    pacote = pv.exportar(with_skip, destino)
    pv.verificar(pacote)  # levanta erro se o pacote recém-criado não confere
    pacotes = sorted(destino.glob("palacio-preservacao-*.tar.gz"))
    for velho in pacotes[:-manter] if manter > 0 else []:
        velho.unlink()
        side = velho.with_name(velho.name.replace(".tar.gz", ".manifest.json"))
        if side.exists():
            side.unlink()
    return pacote


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a-cada-horas", type=float, default=0, help="0 = uma vez")
    a = ap.parse_args()
    origem = Path(os.environ.get("PALACIO_PESQUISA_DIR", "/var/lib/palacio-pesquisa"))
    destino = Path(os.environ.get("PALACIO_BACKUP_DIR", origem.parent / "backups"))
    manter = int(os.environ.get("PALACIO_BACKUP_MANTER", "14"))
    while True:
        try:
            p = uma_vez(origem, destino, manter)
            print(f"backup ok: {p.name}", flush=True)
        except Exception as exc:  # noqa: BLE001
            pasta = origem if os.access(origem, os.W_OK) else destino
            sv.registrar_falha(pasta, "backup", repr(exc))
            sv.alertar(pasta, f"backup falhou: {repr(exc)[:200]}")
            print(f"backup falhou: {exc!r}", flush=True)
            if not a.a_cada_horas:
                sys.exit(1)
        if not a.a_cada_horas:
            break
        time.sleep(a.a_cada_horas * 3600)


if __name__ == "__main__":
    main()
