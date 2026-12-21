"""Memória de erros e acertos por agente, ligada ao caso ANONIMIZADO e (opcional) ao hash da decisão. Append-only."""
import hashlib
import json
from pathlib import Path

SAL = "palacio-universidade-v1"
NOME_ARQUIVO = "memoria_erros_acertos.jsonl"


def anonimizar(caso_id: str) -> str:
    return "c_" + hashlib.sha256(f"{SAL}|{caso_id}".encode()).hexdigest()[:16]


class MemoriaErrosAcertos:
    def __init__(self, pasta):
        self.pasta = Path(pasta)
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.arquivo = self.pasta / NOME_ARQUIVO

    def _ler(self) -> list:
        if not self.arquivo.exists():
            return []
        return [json.loads(l) for l in self.arquivo.read_text("utf-8").splitlines() if l.strip()]

    def registrar(self, agente: str, caso_id: str, resultado: str, tipo_erro: str | None = None, decisao_hash: str | None = None, nota: str = "") -> dict:
        if resultado not in ("acerto", "erro"):
            raise ValueError("resultado deve ser 'acerto' ou 'erro'")
        reg = {"agente": agente, "caso": anonimizar(caso_id), "resultado": resultado, "tipo_erro": tipo_erro, "decisao_hash": decisao_hash, "nota": nota}
        with self.arquivo.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(reg, sort_keys=True, ensure_ascii=False) + "\n")
        return reg

    def resumo(self, agente: str) -> dict:
        rs = [r for r in self._ler() if r["agente"] == agente]
        return {"acertos": sum(r["resultado"] == "acerto" for r in rs), "erros": sum(r["resultado"] == "erro" for r in rs)}

    def casos(self, agente: str, resultado: str) -> list:
        return [r["caso"] for r in self._ler() if r["agente"] == agente and r["resultado"] == resultado]
