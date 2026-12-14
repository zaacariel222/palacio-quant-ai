"""Cofre das credenciais da Testnet: AES-256-GCM com chave mestra fora do banco e fora do git.

- Chave mestra: variável PALACIO_CREDENCIAIS_CHAVE (32 bytes em base64). Sem ela o recurso fica indisponível
  (falha fechada); nada é gravado em texto puro.
- Dado associado = chave da conta: um ciphertext copiado para outra conta não decifra (isolamento entre usuários).
- O texto puro só existe em memória, no instante da assinatura. A API devolve apenas o final mascarado.
"""
from __future__ import annotations

import base64
import json
import os
import secrets

AAD = b"palacio-testnet-v1:"


class CofreIndisponivel(RuntimeError):
    pass


def nova_chave() -> str:
    """Gera uma chave mestra (para o proprietário guardar fora do repositório)."""
    return base64.b64encode(secrets.token_bytes(32)).decode()


def mascarar(valor: str) -> str:
    return "…" + valor[-4:] if len(valor) >= 8 else "…"


class Cofre:
    def __init__(self, chave_b64: str | None):
        if not chave_b64:
            raise CofreIndisponivel("PALACIO_CREDENCIAIS_CHAVE ausente: conexão com a Testnet indisponível")
        try:
            chave = base64.b64decode(chave_b64, validate=True)
        except ValueError:
            raise CofreIndisponivel("PALACIO_CREDENCIAIS_CHAVE inválida (base64 de 32 bytes)") from None
        if len(chave) != 32:
            raise CofreIndisponivel("PALACIO_CREDENCIAIS_CHAVE precisa ter 32 bytes")
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        self._aes = AESGCM(chave)

    @classmethod
    def do_ambiente(cls, env=os.environ) -> "Cofre":
        return cls(env.get("PALACIO_CREDENCIAIS_CHAVE", ""))

    def cifrar(self, conta: str, dados: dict) -> str:
        nonce = secrets.token_bytes(12)
        blob = self._aes.encrypt(nonce, json.dumps(dados).encode(), AAD + conta.encode())
        return base64.b64encode(nonce + blob).decode()

    def decifrar(self, conta: str, texto: str) -> dict:
        from cryptography.exceptions import InvalidTag
        raw = base64.b64decode(texto)
        try:
            return json.loads(self._aes.decrypt(raw[:12], raw[12:], AAD + conta.encode()))
        except InvalidTag:
            raise CofreIndisponivel("credencial não pertence a esta conta ou chave mestra trocada") from None
