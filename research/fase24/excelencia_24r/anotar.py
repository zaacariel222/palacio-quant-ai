"""Emite anotações do GitHub Actions (::notice/::error) para que o resultado possa ser lido pela API pública sem credenciais."""
import sys


def codificar(t: str) -> str:
    return t.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def notice(titulo: str, msg: str, erro: bool = False) -> None:
    print(f"::{'error' if erro else 'notice'} title={codificar(titulo)}::{codificar(msg[:60000])}", flush=True)
