"""Backup consistente das carteiras virtuais por conta (Fase 06.4). SOMENTE SIMULAÇÃO.

Cada carteira é um SQLite em uso pela API e pelo trabalhador. Copiar o arquivo direto pode pegar uma escrita pela metade;
aqui a cópia usa a API de backup do SQLite (instantâneo consistente), confere `PRAGMA integrity_check` em cada cópia e
grava um manifesto com sha256 e contagem de linhas. O pacote só recebe o nome final depois de reaberto e conferido.

    python -m palacio.backup_contas uma-vez            # um backup e sai
    python -m palacio.backup_contas laco               # a cada PALACIO_BACKUP_HORAS (padrão 24)
    python -m palacio.backup_contas verificar PACOTE
    python -m palacio.backup_contas restaurar PACOTE DESTINO   # DESTINO precisa estar vazio
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
import tarfile
import tempfile
import uuid
import time
from datetime import datetime, timezone
from pathlib import Path


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _info(db: Path) -> dict:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        tabelas = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY 1")]
        return {"integridade": con.execute("PRAGMA integrity_check").fetchone()[0],
                "linhas": {t: con.execute(f'SELECT count(*) FROM "{t}"').fetchone()[0] for t in tabelas}}
    finally:
        con.close()


def _bancos(raiz: Path) -> list[str]:
    """Carteiras por conta e, desde a Fase 10, as carteiras da Testnet (subpasta testnet/), em caminho relativo."""
    if not raiz.is_dir():
        return []
    return sorted(p.relative_to(raiz).as_posix() for p in [*raiz.glob("*.db"), *raiz.glob("testnet/**/*.db")])


def uma_vez(origem: Path, destino: Path, manter: int = 14, agora: datetime | None = None) -> Path | None:
    bancos = _bancos(origem)
    if not bancos:
        return None
    destino.mkdir(parents=True, exist_ok=True)
    marca = (agora or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    final = destino / f"contas-{marca}.tar.gz"
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "contas"
        stage.mkdir()
        manifesto = {"criado_em": marca, "carteiras": {}}
        for nome in bancos:
            db = origem / nome
            (stage / nome).parent.mkdir(parents=True, exist_ok=True)
            src = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            dst = sqlite3.connect(stage / nome)
            try:
                src.backup(dst)
            finally:
                dst.close()
                src.close()
            info = _info(stage / nome)
            if info["integridade"] != "ok":
                raise RuntimeError(f"cópia íntegra falhou: {nome}: {info['integridade']}")
            manifesto["carteiras"][nome] = {**info, "sha256": _sha(stage / nome)}
        (stage / "manifesto.json").write_text(json.dumps(manifesto, indent=2, sort_keys=True), "utf-8")
        parcial = final.with_name(final.name + ".parcial")
        with tarfile.open(parcial, "w:gz") as tar:
            tar.add(stage, arcname="contas")
        verificar(parcial)
        parcial.replace(final)
    for velho in sorted(destino.glob("contas-*.tar.gz"))[:-manter]:
        velho.unlink()
    return final


def _abrir(pacote: Path, tmp: Path) -> tuple[Path, dict]:
    with tarfile.open(pacote, "r:gz") as tar:
        for m in tar.getmembers():
            if not (m.isfile() or m.isdir()) or m.name.startswith(("/", "..")) or ".." in Path(m.name).parts:
                raise ValueError(f"entrada inválida no pacote: {m.name}")
        tar.extractall(tmp, filter="data")
    raiz = tmp / "contas"
    return raiz, json.loads((raiz / "manifesto.json").read_text("utf-8"))


def verificar(pacote: Path) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        raiz, man = _abrir(pacote, Path(tmp))
        presentes = set(_bancos(raiz))
        if presentes != set(man["carteiras"]):
            raise RuntimeError("carteiras do pacote não batem com o manifesto")
        for nome, esperado in man["carteiras"].items():
            if _sha(raiz / nome) != esperado["sha256"] or _info(raiz / nome) != {k: esperado[k] for k in ("integridade", "linhas")}:
                raise RuntimeError(f"carteira divergente do manifesto: {nome}")
        return man


def restaurar(pacote: Path, destino: Path) -> dict:
    if destino.exists() and any(destino.iterdir()):
        raise RuntimeError("destino não está vazio: nada foi sobrescrito")
    man = verificar(pacote)
    destino.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        raiz, _ = _abrir(pacote, Path(tmp))
        for nome in man["carteiras"]:
            (destino / nome).parent.mkdir(parents=True, exist_ok=True)
            (destino / nome).write_bytes((raiz / nome).read_bytes())
    # contas da Testnet restauradas só negociam depois de conferidas por uma pessoa
    (destino / "testnet").mkdir(exist_ok=True)
    (destino / "testnet" / "RESTAURADO").write_text(f"{datetime.now(timezone.utc).isoformat()} {uuid.uuid4().hex}",
                                                    "utf-8")
    return man


def main(argv: list[str]) -> int:
    origem = Path(os.environ.get("PALACIO_CONTAS_DIR", "data/contas"))
    destino = Path(os.environ.get("PALACIO_BACKUP_DIR", "/backups"))
    manter = int(os.environ.get("PALACIO_BACKUP_MANTER", "14"))
    cmd = argv[0] if argv else "uma-vez"
    if cmd == "verificar":
        print(json.dumps(verificar(Path(argv[1])), ensure_ascii=False))
    elif cmd == "restaurar":
        print(json.dumps(restaurar(Path(argv[1]), Path(argv[2])), ensure_ascii=False))
    elif cmd == "uma-vez":
        print(f"backup das carteiras: {uma_vez(origem, destino, manter) or 'nenhuma carteira ainda'}", flush=True)
    elif cmd == "laco":
        horas = float(os.environ.get("PALACIO_BACKUP_HORAS", "24"))
        while True:
            try:
                print(f"backup das carteiras: {uma_vez(origem, destino, manter) or 'nenhuma carteira ainda'}", flush=True)
                time.sleep(horas * 3600)
            except Exception as exc:  # noqa: BLE001 — registra e tenta de novo; nunca apaga o que existe
                print(f"backup das carteiras falhou: {exc!r}; nova tentativa em 5 min", file=sys.stderr, flush=True)
                time.sleep(300)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
