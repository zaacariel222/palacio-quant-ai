"""Fase 06.3 — exportação e restauração do estado da pesquisa (previsões, carteiras, checkpoints, memórias, resultados).

Pacote = <nome>.tar.gz + <nome>.manifest.json. O manifesto traz versão do código, SHA-256 e tamanho de cada arquivo,
contagem de linhas de cada tabela SQLite e um hash do próprio manifesto. SQLite é copiado pela API de backup
(cópia consistente mesmo com o worker rodando).

Segurança:
- recusa exportar arquivos com nome de segredo (.env, chaves, credenciais) ou conteúdo com cara de token;
- a restauração verifica todos os hashes e o integrity_check do SQLite ANTES de gravar no destino;
- nunca sobrescreve: o destino precisa estar vazio ou não existir.

Uso:
  python preservacao.py exportar --destino PASTA --origem nome=CAMINHO [--origem nome=CAMINHO ...]
  python preservacao.py verificar PACOTE.tar.gz
  python preservacao.py restaurar PACOTE.tar.gz --destino PASTA_VAZIA
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path

FORMATO = "palacio-preservacao/1"
NOMES_PROIBIDOS = re.compile(r"(^\.env|\.pem$|\.key$|id_rsa|credential|secret|token|\.p12$|\.pfx$)", re.I)
CONTEUDO_PROIBIDO = [
    re.compile(rb"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}"),            # JWT
    re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(rb"(?i)(service_role|api[_-]?key|secret[_-]?key|password)['\"]?\s*[=:]\s*['\"]?[A-Za-z0-9/+_\-]{12,}"),
    re.compile(rb"\b(sk|pk|rk)_(live|test)_[A-Za-z0-9]{10,}"),
    re.compile(rb"\bghp_[A-Za-z0-9]{20,}"),
]


class PreservacaoErro(RuntimeError):
    pass


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_version() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True, cwd=Path(__file__).parent).stdout.strip()
    except Exception:  # noqa: BLE001
        return "desconhecida"


def scan(p: Path) -> None:
    if NOMES_PROIBIDOS.search(p.name):
        raise PreservacaoErro(f"arquivo com nome de segredo recusado: {p}")
    data = p.read_bytes()
    for rx in CONTEUDO_PROIBIDO:
        if rx.search(data):
            raise PreservacaoErro(f"conteúdo com aparência de credencial recusado: {p} ({rx.pattern[:30]!r})")


def sqlite_info(p: Path) -> dict:
    con = sqlite3.connect(f"file:{p}?mode=ro&immutable=1", uri=True)
    try:
        ok = con.execute("PRAGMA integrity_check").fetchone()[0]
        tabs = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        return {"integridade": ok, "tabelas": {t: con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tabs}}
    finally:
        con.close()


def _copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix == ".sqlite":
        s = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
        d = sqlite3.connect(dst)
        with d:
            s.backup(d)
        d.execute("PRAGMA journal_mode=DELETE")   # arquivo único, sem -wal/-shm
        s.close()
        d.close()
    else:
        shutil.copy2(src, dst)


def exportar(origens: dict[str, Path], destino: Path, agora: datetime | None = None) -> Path:
    agora = agora or datetime.now(timezone.utc)
    nome = f"palacio-preservacao-{agora.strftime('%Y%m%dT%H%M%SZ')}"
    destino.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / nome
        arquivos = {}
        for rotulo, origem in origens.items():
            origem = Path(origem)
            if not origem.exists():
                raise PreservacaoErro(f"origem inexistente: {rotulo}={origem}")
            itens = [origem] if origem.is_file() else sorted(x for x in origem.rglob("*") if x.is_file())
            for f in itens:
                if f.name.endswith(("-wal", "-shm", "-journal", ".lock", ".tmp")):
                    continue                       # incorporados pela API de backup
                scan(f)
                rel = Path(rotulo) / (f.name if origem.is_file() else f.relative_to(origem))
                _copy(f, stage / rel)
                info = {"bytes": (stage / rel).stat().st_size, "sha256": sha256(stage / rel), "origem": str(f)}
                if f.suffix == ".sqlite":
                    info["sqlite"] = sqlite_info(stage / rel)
                    if info["sqlite"]["integridade"] != "ok":
                        raise PreservacaoErro(f"SQLite corrompido na origem: {f}")
                arquivos[rel.as_posix()] = info
        man = {"formato": FORMATO, "nome": nome, "criado_em": agora.isoformat(timespec="seconds"), "versao_codigo": git_version(),
               "python": platform.python_version(), "arquivos": arquivos}
        man["hash_manifesto"] = hashlib.sha256(json.dumps(man, sort_keys=True).encode()).hexdigest()
        (stage / "MANIFEST.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), "utf-8")
        pacote = destino / f"{nome}.tar.gz"
        with tarfile.open(pacote, "w:gz") as tar:
            tar.add(stage, arcname=nome)
    (destino / f"{nome}.manifest.json").write_text(json.dumps({**man, "sha256_pacote": sha256(pacote)}, ensure_ascii=False, indent=1), "utf-8")
    return pacote


def _extract(pacote: Path, tmp: Path) -> tuple[Path, dict]:
    with tarfile.open(pacote, "r:gz") as tar:
        for m in tar.getmembers():
            if m.issym() or m.islnk() or m.name.startswith(("/", "\\")) or ".." in Path(m.name).parts:
                raise PreservacaoErro(f"entrada insegura no pacote: {m.name}")
        tar.extractall(tmp, filter="data")
    roots = [p for p in tmp.iterdir() if p.is_dir()]
    if len(roots) != 1:
        raise PreservacaoErro("pacote com estrutura inesperada")
    root = roots[0]
    man = json.loads((root / "MANIFEST.json").read_text("utf-8"))
    if man.get("formato") != FORMATO:
        raise PreservacaoErro("formato desconhecido")
    body = {k: v for k, v in man.items() if k != "hash_manifesto"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != man["hash_manifesto"]:
        raise PreservacaoErro("manifesto adulterado")
    return root, man


def verificar(pacote: Path) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        root, man = _extract(Path(pacote), Path(tmp))
        presentes = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} - {"MANIFEST.json"}
        if presentes != set(man["arquivos"]):
            raise PreservacaoErro(f"arquivos divergentes do manifesto: {sorted(presentes ^ set(man['arquivos']))}")
        for rel, info in man["arquivos"].items():
            if sha256(root / rel) != info["sha256"]:
                raise PreservacaoErro(f"hash divergente: {rel}")
            if "sqlite" in info:
                si = sqlite_info(root / rel)
                if si != info["sqlite"]:
                    raise PreservacaoErro(f"SQLite divergente: {rel}")
        return man


def restaurar(pacote: Path, destino: Path) -> dict:
    destino = Path(destino)
    if destino.exists() and any(destino.iterdir()):
        raise PreservacaoErro(f"destino não está vazio (não sobrescrevo): {destino}")
    man = verificar(pacote)
    with tempfile.TemporaryDirectory() as tmp:
        root, _ = _extract(Path(pacote), Path(tmp))
        destino.mkdir(parents=True, exist_ok=True)
        for rel in man["arquivos"]:
            (destino / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / rel, destino / rel)
        shutil.copy2(root / "MANIFEST.json", destino / "MANIFEST.json")
    for rel, info in man["arquivos"].items():
        if sha256(destino / rel) != info["sha256"]:
            raise PreservacaoErro(f"hash divergente após restaurar: {rel}")
    return man


def conferir_copia(copia: Path, sha_esperado: str, registro: Path | None = None) -> dict:
    """Confirma uma cópia externa: existe, SHA-256 igual ao registrado e pacote íntegro por dentro.
    Só devolve estado "confirmada" quando as três condições valem; o resultado é acrescentado ao registro."""
    copia = Path(copia)
    sha_esperado = sha_esperado.strip().lower()
    out = {"em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "copia": str(copia), "sha256_esperado": sha_esperado,
           "existe": copia.is_file(), "sha256_encontrado": None, "hash_confere": False, "integro": False, "estado": "nao_confirmada"}
    if len(sha_esperado) != 64 or any(c not in "0123456789abcdef" for c in sha_esperado):
        out["motivo"] = "SHA-256 esperado inválido (precisa dos 64 caracteres completos)"
    elif not out["existe"]:
        out["motivo"] = "cópia não encontrada"
    else:
        out["sha256_encontrado"] = sha256(copia)
        out["hash_confere"] = out["sha256_encontrado"] == sha_esperado
        if not out["hash_confere"]:
            out["motivo"] = "hash diferente do registrado"
        else:
            try:
                man = verificar(copia)
                out["integro"], out["arquivos"] = True, len(man["arquivos"])
                out["estado"] = "confirmada"
            except PreservacaoErro as exc:
                out["motivo"] = f"pacote não íntegro: {exc}"
    if registro is not None:
        Path(registro).parent.mkdir(parents=True, exist_ok=True)
        with Path(registro).open("a", encoding="utf-8") as f:
            f.write(json.dumps(out, ensure_ascii=False) + "\n")
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("exportar")
    e.add_argument("--destino", required=True)
    e.add_argument("--origem", action="append", required=True, help="rótulo=caminho")
    vv = sub.add_parser("verificar")
    vv.add_argument("pacote")
    r = sub.add_parser("restaurar")
    r.add_argument("pacote")
    r.add_argument("--destino", required=True)
    c = sub.add_parser("conferir-copia", help="confirma cópia externa: existe + hash confere + íntegra")
    c.add_argument("copia")
    c.add_argument("--sha256", required=True, help="hash completo registrado no momento da exportação")
    c.add_argument("--registro", help="arquivo .jsonl onde a conferência é acrescentada")
    a = ap.parse_args()
    if a.cmd == "conferir-copia":
        res = conferir_copia(Path(a.copia), a.sha256, Path(a.registro) if a.registro else None)
        print(json.dumps(res, ensure_ascii=False, indent=1))
        sys.exit(0 if res["estado"] == "confirmada" else 1)
    try:
        if a.cmd == "exportar":
            p = exportar({k: Path(v) for k, v in (x.split("=", 1) for x in a.origem)}, Path(a.destino))
            print("exportado", p)
        elif a.cmd == "verificar":
            m = verificar(Path(a.pacote))
            print("íntegro", m["nome"], len(m["arquivos"]), "arquivos")
        else:
            m = restaurar(Path(a.pacote), Path(a.destino))
            print("restaurado", m["nome"], "em", a.destino)
    except PreservacaoErro as ex:
        print("ERRO:", ex, file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
