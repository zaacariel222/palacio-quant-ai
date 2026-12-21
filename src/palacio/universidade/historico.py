"""Histórico de decisões APPEND-ONLY (JSONL, encadeado por hash). Não há operação de apagar, reescrever ou truncar.
Só o caso ANONIMIZADO é gravado. Sem relógio: `quando` é informado por quem chama (determinismo)."""
import hashlib
import json
from pathlib import Path

from .memoria import anonimizar

NOME_ARQUIVO = "historico_decisoes.jsonl"


def _hash(reg: dict) -> str:
    return hashlib.sha256(json.dumps({k: v for k, v in reg.items() if k != "hash"}, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


class HistoricoDecisoes:
    def __init__(self, pasta):
        self.pasta = Path(pasta)
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.arquivo = self.pasta / NOME_ARQUIVO

    def ler(self) -> list:
        if not self.arquivo.exists():
            return []
        return [json.loads(l) for l in self.arquivo.read_text("utf-8").splitlines() if l.strip()]

    def registrar(self, agente: str, caso_id: str, voto: int, fundamento: str = "", quando=None, **meta) -> dict:
        regs = self.ler()
        reg = {"seq": len(regs) + 1, "agente": agente, "caso": anonimizar(caso_id), "voto": voto, "fundamento": fundamento,
               "quando": quando, "meta": meta, "anterior": regs[-1]["hash"] if regs else "0" * 64}
        reg["hash"] = _hash(reg)
        with self.arquivo.open("a", encoding="utf-8", newline="\n") as f:      # só acrescenta
            f.write(json.dumps(reg, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n")
        return reg

    def verificar(self) -> bool:
        ant = "0" * 64
        for i, r in enumerate(self.ler(), 1):
            if r.get("seq") != i or r.get("anterior") != ant or r.get("hash") != _hash(r):
                return False
            ant = r["hash"]
        return True
