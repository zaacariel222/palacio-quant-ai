"""Fase 06.3 — vigia de indisponibilidade: lê o batimento e alerta quando o trabalhador para.

Um alerta por mudança de estado (não repete a cada verificação). Nada sai da máquina sem PALACIO_ALERTA_WEBHOOK.
Uso: python research/fase063/operacao/vigia.py [--a-cada-minutos 10]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import supervisao as sv  # noqa: E402


def verificar(pasta: Path, agora=time.time, enviar=None) -> dict:
    estado_path = pasta / "vigia.json"
    try:
        anterior = json.loads(estado_path.read_text("utf-8")).get("saudavel")
    except (OSError, ValueError):
        anterior = None
    ok, info = sv.saude(pasta, agora=agora)
    alertou = False
    if ok != anterior and not (anterior is None and ok):
        alertou = sv.alertar(pasta, "trabalhador voltou ao normal" if ok else f"trabalhador indisponível: {info.get('motivo')}",
                             enviar=enviar) or True
    tmp = estado_path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"saudavel": ok, "em": agora(), **info}, ensure_ascii=False), "utf-8")
    os.replace(tmp, estado_path)
    return {"saudavel": ok, "alertou": alertou, **info}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a-cada-minutos", type=float, default=0)
    a = ap.parse_args()
    pasta = Path(os.environ.get("PALACIO_PESQUISA_DIR", "/var/lib/palacio-pesquisa"))
    while True:
        print(json.dumps(verificar(pasta), ensure_ascii=False), flush=True)
        if not a.a_cada_minutos:
            break
        time.sleep(a.a_cada_minutos * 60)


if __name__ == "__main__":
    main()
