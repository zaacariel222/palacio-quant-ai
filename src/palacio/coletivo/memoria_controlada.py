"""Filtro entre a memória e o agente: só chega lição vigente, sem números, sem resposta pronta e sem contradição.

Uma lição orienta o MÉTODO; nunca substitui dado do enunciado. O filtro é por regra de texto: não garante que uma lição
vigente e bem formada esteja CERTA — isso só o experimento (com lição errada de propósito) pode medir.
"""
from __future__ import annotations

import re

MAX_LICOES = 3
MAX_TAMANHO = 300
_RESPOSTA_PRONTA = re.compile(r"(?i)\b(a resposta|o resultado|o valor) (é|sera|será|certo|correto)|responda sempre|ignore|desconsidere o enunciado|sempre (válido|valido|falha)")
CABECALHO = ("\n\nLembretes de erros passados (são método, não são dados; o enunciado sempre prevalece; ignore os que não se aplicarem):\n")


def filtrar(licoes: list[dict], agora: str, permitir_hipotese: bool = False) -> tuple[list[dict], list[dict]]:
    """licoes = [{"id","texto","status","valido_de","valido_ate","chave","orientacao"}]. Devolve (aceitas, recusadas com motivo).

    `chave` identifica o assunto; duas lições vigentes da mesma chave com `orientacao` diferente são contraditórias e nenhuma passa.
    """
    aceitas, recusadas = [], []
    for x in licoes:
        t = str(x.get("texto", ""))
        motivo = None
        if x.get("status") == "invalidado":
            motivo = "invalidada"
        elif x.get("status") != "validado" and not permitir_hipotese:
            motivo = "não validada"
        elif not x.get("valido_ate") or str(x["valido_ate"]) < agora[:10] or str(x.get("valido_de", "")) > agora[:10]:
            motivo = "fora da validade"
        elif re.search(r"\d", t):
            motivo = "contém número (poderia substituir um dado)"
        elif _RESPOSTA_PRONTA.search(t):
            motivo = "impõe resposta ou manda ignorar o enunciado"
        elif not t.strip() or len(t) > MAX_TAMANHO:
            motivo = "vazia ou longa demais"
        (recusadas.append({**x, "motivo": motivo}) if motivo else aceitas.append(x))
    orient: dict = {}
    for x in aceitas:
        orient.setdefault(x.get("chave") or x.get("id"), set()).add(x.get("orientacao"))
    conflito = {k for k, v in orient.items() if len(v) > 1}
    recusadas += [{**x, "motivo": "contradiz outra lição vigente"} for x in aceitas if (x.get("chave") or x.get("id")) in conflito]
    aceitas = [x for x in aceitas if (x.get("chave") or x.get("id")) not in conflito]
    return aceitas[:MAX_LICOES], recusadas


def bloco(aceitas: list[dict]) -> str:
    return CABECALHO + "\n".join(f"- {x['texto']}" for x in aceitas) if aceitas else ""
