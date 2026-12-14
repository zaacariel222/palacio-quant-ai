"""Worker experimental de operacao continua — Quant Research Lab, Fase 05.2 (W5).

AVISO: codigo novo, autoral, do laboratorio. Python puro (stdlib),
sem rede, sem credenciais, sem dinheiro real, sem tocar no backend
oficial do Palacio Quant AI. Nao executa codigo do repositorio, nao
le o banco oficial, nao opera. Trabalha apenas sobre ficheiros
experimentais locais (fila, estado e ledger) dentro de ``lab/continuous/``.

Desenho (ver ``CONTINUOUS_OPS.md``):
- Fila persistente em ficheiro: ``queue.jsonl`` (um objeto JSON por linha).
- Trava de integridade: cada item tem ``id`` unico; ids ja processados
  ficam registados em ``state.json`` e nunca sao processados duas vezes,
  mesmo que reaparecam na fila ou que o worker seja reiniciado.
- Ciclo de trabalho: ``run_cycle`` le a fila, processa os itens
  pendentes por ordem, regista cada resultado no ``ledger.jsonl`` e
  atualiza o estado de forma atomica (ficheiro temporario + ``os.replace``).
- Parada/retomada segura: um ficheiro ``stop.flag`` pede a parada; o
  worker termina o item em curso, grava o estado e para. ``resume()``
  remove o pedido e o proximo ciclo continua de onde parou.
- Avaliacao 1h/24h/7d/30d: ``evaluate`` e apenas um RELATORIO lido a
  partir do ledger experimental — nao mede o sistema oficial.

O processamento em si e injetado (``handler``): por defeito, um
processador experimental que apenas regista o item, sem efeitos
externos. Testes usam um handler falso.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, Optional

# Janelas de avaliacao do relatorio (segundos). Os nomes seguem
# ``evaluation.py::window_report`` do backend (1h/24h/7d/30d) apenas
# como referencia de janela — os numeros aqui sao do ledger experimental.
WINDOWS = {
    "1h": 3600,
    "24h": 86400,
    "7d": 7 * 86400,
    "30d": 30 * 86400,
}

STOP_FLAG = "stop.flag"


def utcnow_iso() -> str:
    """Instante atual em ISO 8601 (UTC)."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _atomic_write_json(path: Path, payload: dict) -> None:
    """Escreve JSON de forma atomica (temporario + rename)."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _append_jsonl(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")


# ---------------------------------------------------------------- fila
def enqueue(queue_path: str | Path, payload: dict,
            item_id: Optional[str] = None,
            created_at: Optional[str] = None) -> dict:
    """Acrescenta um item a fila persistente e devolve o item registado.

    O ``id`` e gerado (UUID) quando nao e dado. Itens com o mesmo ``id``
    podem ser enfileirados, mas a trava de integridade impede que o
    segundo seja processado (ver ``run_cycle``).
    """
    item = {
        "id": item_id or str(uuid.uuid4()),
        "created_at": created_at or utcnow_iso(),
        "payload": payload,
    }
    _append_jsonl(Path(queue_path), item)
    return item


def default_handler(item: dict) -> dict:
    """Processador experimental por defeito: so regista o item.

    Nao tem efeitos externos: nao chama rede, nao le o backend, nao
    opera. Devolve um resumo do que foi "processado".
    """
    payload = item.get("payload", {})
    return {
        "kind": payload.get("kind", "experimental"),
        "summary": "item experimental registado; sem efeitos externos",
        "payload_keys": sorted(payload.keys()),
    }


# ------------------------------------------------------------- estado
def load_state(state_path: str | Path) -> dict:
    """Le o estado persistente; estado vazio quando o ficheiro nao existe."""
    path = Path(state_path)
    if not path.exists():
        return {
            "processed_ids": [],
            "processed_count": 0,
            "duplicate_skips": 0,
            "errors": 0,
            "cycles_run": 0,
            "last_cycle_at": None,
            "last_item_id": None,
            "stopped": False,
        }
    state = json.loads(path.read_text(encoding="utf-8"))
    state.setdefault("processed_ids", [])
    return state


def save_state(state_path: str | Path, state: dict) -> None:
    path = Path(state_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write_json(path, state)


def request_stop(workdir: str | Path) -> Path:
    """Pede parada segura: cria ``stop.flag``. O worker para no fim do
    item em curso (nunca a meio de um item) e grava o estado."""
    flag = Path(workdir) / STOP_FLAG
    flag.write_text("stop requested at " + utcnow_iso() + "\n",
                    encoding="utf-8")
    return flag


def resume(workdir: str | Path) -> bool:
    """Remove o pedido de parada. Devolve True se havia pedido pendente."""
    flag = Path(workdir) / STOP_FLAG
    if flag.exists():
        flag.unlink()
        return True
    return False


def stop_requested(workdir: str | Path) -> bool:
    return (Path(workdir) / STOP_FLAG).exists()


# -------------------------------------------------------------- ciclo
def run_cycle(queue_path: str | Path, state_path: str | Path,
              ledger_path: str | Path,
              handler: Callable[[dict], dict] = default_handler,
              workdir: Optional[str | Path] = None,
              now: Optional[float] = None) -> dict:
    """Executa um ciclo de trabalho sobre a fila persistente.

    - Itens cujo ``id`` ja esta em ``processed_ids`` sao ignorados
      (``duplicate-skip``) e contados, nunca reprocessados.
    - Cada item processado gera uma linha no ledger experimental com
      ``item_id``, ``started_at``/``finished_at`` (epoch), ``status``
      (``ok``/``error``) e o resultado do handler.
    - Se ``stop.flag`` existir, o ciclo para antes do proximo item e
      marca ``stopped: True`` no resultado (a parada segura).
    - O estado e gravado de forma atomica no fim do ciclo.

    ``now`` (epoch) existe so para testes deterministas; por defeito
    usa ``time.time()``.
    """
    queue_path, state_path, ledger_path = (Path(queue_path),
                                           Path(state_path),
                                           Path(ledger_path))
    workdir = Path(workdir) if workdir is not None else queue_path.parent
    state = load_state(state_path)
    processed = set(state.get("processed_ids", []))

    result = {"processed": 0, "skipped_duplicates": 0, "errors": 0,
              "stopped": False}
    for item in _read_jsonl(queue_path):
        if stop_requested(workdir):
            result["stopped"] = True
            state["stopped"] = True
            break
        item_id = item.get("id")
        if item_id in processed:
            result["skipped_duplicates"] += 1
            state["duplicate_skips"] = state.get("duplicate_skips", 0) + 1
            continue
        started = now if now is not None else time.time()
        try:
            outcome = handler(item)
            status = "ok"
        except Exception as exc:  # o erro de um item nao derruba o ciclo
            outcome = {"error": type(exc).__name__ + ": " + str(exc)}
            status = "error"
        finished = now if now is not None else time.time()
        _append_jsonl(ledger_path, {
            "item_id": item_id,
            "started_at": started,
            "finished_at": finished,
            "duration_s": round(finished - started, 6),
            "status": status,
            "result": outcome,
        })
        processed.add(item_id)
        state["processed_ids"] = sorted(processed)
        state["processed_count"] = len(processed)
        state["last_item_id"] = item_id
        if status == "ok":
            result["processed"] += 1
        else:
            result["errors"] += 1
            state["errors"] = state.get("errors", 0) + 1
    state["cycles_run"] = state.get("cycles_run", 0) + 1
    state["last_cycle_at"] = utcnow_iso()
    if not result["stopped"]:
        state["stopped"] = False
    save_state(state_path, state)
    return result


# ---------------------------------------------------------- avaliacao
def evaluate(ledger_path: str | Path, now: Optional[float] = None,
             windows: Optional[dict[str, int]] = None) -> dict:
    """Relatorio de avaliacao por janela (1h/24h/7d/30d) a partir do ledger.

    Isto e um RELATORIO sobre o ledger experimental — nao e uma medicao
    do sistema oficial, nem do mercado. Cada janela conta apenas as
    entradas do ledger cujo ``finished_at`` esta dentro da janela.
    Devolve, por janela: nº de itens, nº de ok, nº de erros, taxa de
    sucesso (None quando nao ha itens — "sem amostra", nunca 0% inventado)
    e duracao media em segundos (None sem amostra).
    """
    now = time.time() if now is None else now
    windows = dict(WINDOWS) if windows is None else windows
    entries = _read_jsonl(Path(ledger_path))
    report: dict[str, dict] = {}
    for name, seconds in windows.items():
        window_entries = [e for e in entries
                          if now - float(e.get("finished_at", 0)) <= seconds]
        n = len(window_entries)
        ok = sum(1 for e in window_entries if e.get("status") == "ok")
        errors = sum(1 for e in window_entries if e.get("status") == "error")
        durations = [float(e.get("duration_s", 0)) for e in window_entries]
        report[name] = {
            "window_seconds": seconds,
            "entries": n,
            "ok": ok,
            "errors": errors,
            "success_rate": (ok / n) if n else None,
            "mean_duration_s": (sum(durations) / n) if n else None,
        }
    report["_meta"] = {
        "source": "ledger experimental (lab/continuous), nao e o sistema oficial",
        "ledger_entries_total": len(entries),
        "generated_at": utcnow_iso(),
    }
    return report


def main(argv: Optional[Iterable[str]] = None) -> int:
    """CLI minima: enfileirar, correr um ciclo, avaliar, parar, retomar."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Worker experimental de operacao continua (Fase 05.2, W5).")
    parser.add_argument("--dir", default=".",
                        help="diretorio de trabalho (fila, estado, ledger)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_enq = sub.add_parser("enqueue", help="enfileirar um item experimental")
    p_enq.add_argument("--kind", default="experimental")
    p_enq.add_argument("--note", default="")
    sub.add_parser("cycle", help="correr um ciclo de trabalho")
    sub.add_parser("evaluate", help="relatorio 1h/24h/7d/30d do ledger")
    sub.add_parser("stop", help="pedir parada segura")
    sub.add_parser("resume", help="remover o pedido de parada")
    args = parser.parse_args(argv)

    workdir = Path(args.dir)
    queue, state, ledger = (workdir / "queue.jsonl",
                            workdir / "state.json",
                            workdir / "ledger.jsonl")
    if args.cmd == "enqueue":
        item = enqueue(queue, {"kind": args.kind, "note": args.note})
        print("enfileirado:", item["id"])
    elif args.cmd == "cycle":
        print(json.dumps(run_cycle(queue, state, ledger, workdir=workdir),
                         indent=2))
    elif args.cmd == "evaluate":
        print(json.dumps(evaluate(ledger), indent=2))
    elif args.cmd == "stop":
        request_stop(workdir)
        print("parada pedida (stop.flag criado). O worker para no fim do "
              "item em curso.")
    elif args.cmd == "resume":
        print("pedido de parada removido." if resume(workdir)
              else "nao havia pedido de parada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
