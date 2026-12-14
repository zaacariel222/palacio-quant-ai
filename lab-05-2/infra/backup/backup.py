#!/usr/bin/env python3
"""
backup.py — EXEMPLO de backup diário criptografado, Fase 05.2 (P09).

AVISO EXPLÍCITO: a "criptografia" aqui é uma cifra XOR simples com
chave derivada por SHA-256, implementada apenas com stdlib para
demonstrar o fluxo (dump -> cifrar -> guardar -> restaurar -> verificar)
sobre dados sintéticos LOCAIS. NÃO É CRIPTOGRAFIA DE PRODUÇÃO.
Não use isto para dados reais: use, em produção, uma ferramenta
estabelecida (ex.: age, GPG, ou backup cifrado do provedor de
armazenamento), com gestão de chaves fora do servidor e rotação.
Este script nunca foi executado contra nenhuma VPS, nenhuma base real
e nenhum armazenamento externo. O "armazenamento externo" aqui é um
diretório local de exemplo, configurável por --dest.

Fluxo:
  backup  --src <dir dados sintéticos> --dest <dir destino> --key <chave de exemplo>
          --retention N
      1. Empacota o conteúdo de --src (ficheiros sintéticos) num
         arquivo JSON com hashes SHA-256 por ficheiro.
      2. Cifra (XOR de exemplo) e grava <dest>/backup-YYYYMMDD-HHMMSS.bak
         com cabeçalho e hash do conteúdo em claro (para verificação).
      3. Aplica retenção: mantém os N backups mais recentes, apaga os
         mais antigos do diretório de destino.
  restore --file <backup .bak> --out <dir> --key <chave>
      1. Decifra, verifica o hash do conteúdo em claro.
      2. Repõe os ficheiros em --out e verifica o SHA-256 de cada um.

Uso (exemplo local, dados sintéticos):
    python3 backup.py backup --src ./data-exemplo --dest ./backups --key chave-de-exemplo --retention 7
    python3 backup.py restore --file ./backups/backup-....bak --out ./restored --key chave-de-exemplo
    python3 backup.py test   # teste local completo com dados sintéticos temporários
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

MAGIC = b"PALACIO-BACKUP-EXEMPLO-v1\n"  # cabeçalho; cifra de EXEMPLO, não produção


def _keystream(key: bytes, length: int) -> bytes:
    """Gera bytes pseudoaleatórios determinísticos a partir da chave (EXEMPLO)."""
    out = bytearray()
    counter = 0
    while len(out) < length:
        out.extend(hashlib.sha256(key + counter.to_bytes(8, "big")).digest())
        counter += 1
    return bytes(out[:length])


def xor_crypt(data: bytes, key: str) -> bytes:
    """Cifra/decifra XOR com chave derivada por SHA-256. EXEMPLO — não produção."""
    key_bytes = hashlib.sha256(key.encode("utf-8")).digest()
    stream = _keystream(key_bytes, len(data))
    return bytes(b ^ s for b, s in zip(data, stream))


def dump_directory(src: Path) -> bytes:
    """Empacota ficheiros de src num JSON com SHA-256 por ficheiro."""
    if not src.is_dir():
        raise FileNotFoundError(f"diretório de origem inexistente: {src}")
    files = {}
    for path in sorted(src.rglob("*")):
        if path.is_file():
            data = path.read_bytes()
            files[str(path.relative_to(src))] = {
                "sha256": hashlib.sha256(data).hexdigest(),
                "content_hex": data.hex(),
            }
    payload = {"files": files, "file_count": len(files)}
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def backup(src: Path, dest: Path, key: str, retention: int = 7) -> Path:
    plain = dump_directory(src)
    digest = hashlib.sha256(plain).hexdigest()
    header = {"sha256_plain": digest, "created_utc": datetime.now(timezone.utc).isoformat()}
    header_bytes = json.dumps(header).encode("utf-8")
    blob = MAGIC + len(header_bytes).to_bytes(4, "big") + header_bytes + xor_crypt(plain, key)
    dest.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    out = dest / f"backup-{stamp}.bak"
    # Evita colisão de nome no mesmo segundo.
    n = 1
    while out.exists():
        out = dest / f"backup-{stamp}-{n}.bak"
        n += 1
    out.write_bytes(blob)
    apply_retention(dest, retention)
    return out


def apply_retention(dest: Path, retention: int) -> list[Path]:
    """Mantém os `retention` backups mais recentes; apaga os mais antigos.

    Ordena por data de modificação (e nome como desempate), NÃO por
    ordem lexicográfica do nome: backups criados no mesmo segundo
    ganham sufixo "-1", "-2", e a ordem lexicográfica colocá-los-ia
    antes do primeiro, apagando o backup errado.
    """
    backups = sorted(dest.glob("backup-*.bak"),
                     key=lambda p: (p.stat().st_mtime_ns, p.name))
    removed: list[Path] = []
    if retention < 0:
        raise ValueError("retention não pode ser negativa")
    while len(backups) > retention:
        oldest = backups.pop(0)
        oldest.unlink()
        removed.append(oldest)
    return removed


def restore(backup_file: Path, out: Path, key: str) -> dict:
    blob = backup_file.read_bytes()
    if not blob.startswith(MAGIC):
        raise ValueError("ficheiro de backup inválido (cabeçalho não reconhecido)")
    rest = blob[len(MAGIC):]
    header_len = int.from_bytes(rest[:4], "big")
    header = json.loads(rest[4:4 + header_len].decode("utf-8"))
    plain = xor_crypt(rest[4 + header_len:], key)
    if hashlib.sha256(plain).hexdigest() != header["sha256_plain"]:
        raise ValueError("verificação falhou: hash do conteúdo não confere "
                         "(chave errada ou backup corrompido)")
    payload = json.loads(plain.decode("utf-8"))
    out.mkdir(parents=True, exist_ok=True)
    for name, info in payload["files"].items():
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        data = bytes.fromhex(info["content_hex"])
        if hashlib.sha256(data).hexdigest() != info["sha256"]:
            raise ValueError(f"verificação falhou no ficheiro restaurado: {name}")
        target.write_bytes(data)
    return {"file_count": payload["file_count"], "created_utc": header["created_utc"]}


def self_test() -> int:
    """Teste local completo com dados sintéticos temporários. Devolve 0 se OK."""
    with tempfile.TemporaryDirectory(prefix="backup-test-") as td:
        tmp = Path(td)
        src = tmp / "data-exemplo"
        src.mkdir()
        (src / "carteira-sintetica.txt").write_text("saldo virtual sintético: 10000 USDT (teste)\n", encoding="utf-8")
        (src / "sub" / "eventos-sinteticos.json").parent.mkdir(parents=True, exist_ok=True)
        (src / "sub" / "eventos-sinteticos.json").write_text('{"eventos": ["teste"]}\n', encoding="utf-8")
        dest = tmp / "backups"
        key = "chave-de-exemplo-apenas-para-teste-local"
        b1 = backup(src, dest, key, retention=2)
        b2 = backup(src, dest, key, retention=2)
        b3 = backup(src, dest, key, retention=2)
        remaining = sorted(dest.glob("backup-*.bak"))
        assert len(remaining) == 2, f"retenção falhou: {len(remaining)} backups restantes, esperados 2"
        assert b1 not in remaining, "retenção falhou: backup mais antigo devia ter sido apagado"
        out = tmp / "restored"
        result = restore(b3, out, key)
        assert result["file_count"] == 2, result
        assert (out / "carteira-sintetica.txt").read_text(encoding="utf-8") == \
            (src / "carteira-sintetica.txt").read_text(encoding="utf-8")
        assert (out / "sub" / "eventos-sinteticos.json").read_text(encoding="utf-8") == \
            (src / "sub" / "eventos-sinteticos.json").read_text(encoding="utf-8")
        # Chave errada tem de falhar a verificação.
        try:
            restore(b3, tmp / "restored-wrong", "chave-errada", )
            raise AssertionError("restauro com chave errada devia falhar")
        except ValueError:
            pass
        print(f"TESTE DE BACKUP/RESTAURO OK: 3 backups criados, retenção=2 "
              f"manteve {len(remaining)}, restauro verificou {result['file_count']} ficheiros, "
              f"chave errada rejeitada. Último backup: {b3.name}")
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Backup de exemplo (P09) — cifra de EXEMPLO, não produção")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_b = sub.add_parser("backup")
    p_b.add_argument("--src", required=True)
    p_b.add_argument("--dest", required=True)
    p_b.add_argument("--key", required=True)
    p_b.add_argument("--retention", type=int, default=7)
    p_r = sub.add_parser("restore")
    p_r.add_argument("--file", required=True)
    p_r.add_argument("--out", required=True)
    p_r.add_argument("--key", required=True)
    sub.add_parser("test")
    args = parser.parse_args(argv)
    if args.cmd == "backup":
        out = backup(Path(args.src), Path(args.dest), args.key, retention=args.retention)
        print(f"backup criado: {out}")
        return 0
    if args.cmd == "restore":
        result = restore(Path(args.file), Path(args.out), args.key)
        print(f"restauro OK: {result['file_count']} ficheiros verificados "
              f"(backup de {result['created_utc']})")
        return 0
    return self_test()


if __name__ == "__main__":
    raise SystemExit(main())
