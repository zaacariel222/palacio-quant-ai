"""Remoção de segredos e dados pessoais de textos que saem do sistema (alertas, erros enviados ao engenheiro). Fonte única (antes havia 3 cópias)."""
import re

SEGREDO = re.compile(r"(sk-[A-Za-z0-9_-]{8,}|\b\d{8,10}:[A-Za-z0-9_-]{30,}|(?i:token|senha|password|chave|key|secret)\s*[=:]\s*\S+|"
                     r"\b\d{1,3}(?:\.\d{1,3}){3}\b|[\w.+-]+@[\w-]+\.[\w.]+|[A-Za-z]:\\Users\\[^\\\s]+|/home/[^/\s]+|/root)")


def limpar(texto: str, limite: int = 2000) -> str:
    return SEGREDO.sub("[oculto]", texto)[:limite]
