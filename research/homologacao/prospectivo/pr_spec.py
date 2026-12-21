"""Carrega o protocolo prospectivo CONGELADO e recusa qualquer alteração (hash SHA-256 em arquivo separado)."""
import hashlib
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ARQ_JSON = AQUI / "protocolo_prospectivo.json"
ARQ_HASH = AQUI / "protocolo_prospectivo.sha256"


class ErroProtocoloAlterado(RuntimeError):
    pass


def hash_canonico(b: bytes) -> str:
    """SHA-256 dos bytes com fim de linha normalizado para LF (estável entre checkouts Windows/Linux)."""
    return hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def carregar_protocolo(caminho_json=ARQ_JSON, caminho_hash=ARQ_HASH) -> dict:
    b = Path(caminho_json).read_bytes()
    esperado = Path(caminho_hash).read_text(encoding="utf-8").split()[0]
    if hash_canonico(b) != esperado:
        raise ErroProtocoloAlterado("o protocolo prospectivo foi alterado depois do congelamento (hash diverge)")
    return json.loads(b.decode("utf-8"))
