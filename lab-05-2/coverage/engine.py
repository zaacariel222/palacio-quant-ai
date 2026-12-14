#!/usr/bin/env python3
"""
FULL COVERAGE ENGINE — Quant Research Lab, Fase 05.2 (P08).

Código novo, autoral, do laboratório. Python puro stdlib, sem rede,
sem credenciais, sem dinheiro real, sem execução de código do repositório.
Opera apenas sobre documentos sintéticos inócuos em fixtures/docs/.

Contrato:
- manifest.json: lista de documentos com id, hash (SHA-256), status.
- ledger.jsonl: append-only, uma linha JSON por documento processado,
  com contador sequencial (seq) monotónico.
- Retomada após reinício: re-lê o ledger e continua do ponto parado,
  sem reprocessar o que já foi contabilizado.
- Idempotência por hash/id: um documento já presente no ledger (mesmo
  id, mesmo hash) nunca é processado nem contabilizado duas vezes.
  Se o hash do ficheiro divergir do manifesto, o documento é marcado
  como failed e NÃO é contado como validado.
- Limite por execução (--limit N): simula interrupção/queda no meio
  do processamento. Uma nova execução retoma do ponto parado.

Uso:
    python3 engine.py --build-manifest
    python3 engine.py --run [--limit N]
    python3 engine.py --report
    python3 engine.py --verify   # reconta manifesto + ledger e verifica a soma
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
FIXTURES = BASE / "fixtures" / "docs"
MANIFEST = BASE / "manifest.json"
LEDGER = BASE / "ledger.jsonl"

EXPECTED_MARKER = "conteúdo de teste inócuo"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest() -> dict:
    """(Re)constrói o manifesto a partir dos ficheiros em fixtures/docs/.

    Preserva o status já registado no ledger (retomada): documentos já
    processados mantêm o seu status; os restantes ficam "pending".
    Nunca apaga o ledger.
    """
    docs = sorted(FIXTURES.glob("*.txt"))
    processed = read_ledger()  # id -> entrada do ledger
    entries = []
    for doc in docs:
        doc_id = doc.stem  # ex.: doc-001
        digest = sha256_file(doc)
        if doc_id in processed:
            status = processed[doc_id]["status"]
        else:
            status = "pending"
        entries.append({"id": doc_id, "file": doc.name, "hash": digest, "status": status})
    manifest = {"total": len(entries), "documents": entries}
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def read_manifest() -> dict:
    if not MANIFEST.exists():
        return build_manifest()
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def read_ledger() -> dict:
    """Lê o ledger append-only. Devolve {id: última entrada válida}.

    Entradas duplicadas (mesmo id) são detectadas: a primeira vence e
    as repetições são contadas como duplicadas ignoradas, nunca como
    novo processamento.
    """
    processed: dict = {}
    duplicates = 0
    if not LEDGER.exists():
        return processed
    for line in LEDGER.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        doc_id = entry.get("id")
        if doc_id in processed:
            duplicates += 1
            continue
        processed[doc_id] = entry
    processed["_duplicates_ignored"] = duplicates  # type: ignore[assignment]
    return processed


def ledger_count() -> int:
    if not LEDGER.exists():
        return 0
    return sum(1 for line in LEDGER.read_text(encoding="utf-8").splitlines() if line.strip())


def append_ledger(entry: dict) -> dict:
    """Acrescenta uma entrada ao ledger com o próximo seq. Append-only."""
    seq = ledger_count() + 1
    entry = {"seq": seq, **entry}
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def process_one(doc: dict) -> dict:
    """Analisa e valida um documento. Devolve a entrada do ledger."""
    path = FIXTURES / doc["file"]
    if not path.exists():
        return {"id": doc["id"], "hash": doc["hash"], "status": "failed",
                "reason": "ficheiro ausente", "chars": 0, "words": 0}
    actual = sha256_file(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    if actual != doc["hash"]:
        return {"id": doc["id"], "hash": actual, "status": "failed",
                "reason": "hash divergente do manifesto",
                "chars": len(text), "words": len(text.split())}
    if EXPECTED_MARKER not in text:
        return {"id": doc["id"], "hash": actual, "status": "failed",
                "reason": "marcador sintético esperado ausente",
                "chars": len(text), "words": len(text.split())}
    # Analisado + validado: hash confere e marcador sintético presente.
    return {"id": doc["id"], "hash": actual, "status": "validated",
            "reason": "hash confere; marcador sintético presente",
            "chars": len(text), "words": len(text.split())}


def run(limit: int | None = None) -> dict:
    """Processa os documentos pendentes, respeitando o limite por execução."""
    manifest = read_manifest()
    processed = read_ledger()
    processed.pop("_duplicates_ignored", None)
    pending = [d for d in manifest["documents"] if d["id"] not in processed]
    to_process = pending if limit is None else pending[:limit]
    done = 0
    for doc in to_process:
        entry = process_one(doc)
        append_ledger(entry)
        processed[doc["id"]] = entry
        done += 1
    # Sincroniza o status no manifesto a partir do ledger (fonte da verdade).
    for d in manifest["documents"]:
        if d["id"] in processed:
            d["status"] = processed[d["id"]]["status"]
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"processed_this_run": done, "pending_remaining": len(pending) - done,
            "total": manifest["total"]}


def counts() -> dict:
    """Contagem auditável: a soma tem de fechar com o total do manifesto."""
    manifest = read_manifest()
    processed = read_ledger()
    duplicates = processed.pop("_duplicates_ignored", 0)
    statuses: dict[str, int] = {"validated": 0, "failed": 0, "analyzed": 0}
    for entry in processed.values():
        st = entry.get("status")
        if st in statuses:
            statuses[st] += 1
        elif st:
            statuses[st] = statuses.get(st, 0) + 1
    # "analyzed" = todos os processados (validados + com falha) que foram lidos.
    analyzed = statuses.get("validated", 0) + statuses.get("failed", 0)
    pending = sum(1 for d in manifest["documents"] if d["id"] not in processed)
    total = manifest["total"]
    accounted = analyzed + pending
    return {
        "total_received": total,
        "total_accounted": accounted,
        "analyzed": analyzed,
        "validated": statuses.get("validated", 0),
        "failed": statuses.get("failed", 0),
        "pending": pending,
        "ledger_entries": ledger_count(),
        "duplicates_ignored": duplicates,
        "reconciles": accounted == total and ledger_count() == analyzed,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Full Coverage Engine (P08)")
    parser.add_argument("--build-manifest", action="store_true")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    if args.build_manifest:
        m = build_manifest()
        print(f"manifesto construído: {m['total']} documentos")
    if args.run:
        r = run(limit=args.limit)
        print(f"processados nesta execução: {r['processed_this_run']}; "
              f"pendentes restantes: {r['pending_remaining']}; total: {r['total']}")
    if args.report or args.verify:
        c = counts()
        print(json.dumps(c, indent=2, ensure_ascii=False))
        if args.verify:
            print("RECONCILIAÇÃO OK" if c["reconciles"] else "RECONCILIAÇÃO FALHOU")
            return 0 if c["reconciles"] else 1
    if not any([args.build_manifest, args.run, args.report, args.verify]):
        parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
