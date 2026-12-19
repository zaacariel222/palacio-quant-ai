"""Validador estrutural de respostas: JSON, campos, tipos, truncamento e inconsistências internas."""
from __future__ import annotations

import json

CAMPOS = {"resposta": None, "abstencao": bool, "lista": list, "ids": list, "confianca": (int, float), "justificativa": str}


def extrair_objetos(texto: str) -> tuple[list[tuple[dict, int, int]], bool]:
    """Objetos JSON de primeiro nível com posições; o segundo valor diz se ficou um '{' sem fechar/legível."""
    dec, out, i, quebrado = json.JSONDecoder(), [], 0, False
    while (i := texto.find("{", i)) >= 0:
        try:
            obj, fim = dec.raw_decode(texto, i)
        except json.JSONDecodeError:
            quebrado, i = True, i + 1
            continue
        if isinstance(obj, dict):
            out.append((obj, i, fim))
        i = fim
    return out, quebrado


def validar(texto: str, stop: str | None = None, campos: dict = CAMPOS) -> dict:
    problemas = []
    objetos, quebrado = extrair_objetos(texto or "")
    if stop == "max_tokens":
        problemas.append("truncada")
    if not objetos:
        problemas.append("json_invalido" if quebrado else "sem_json")
        return {"valida": False, "problemas": problemas, "objeto": None}
    if len(objetos) > 1:
        problemas.append("multiplos_json")
    obj, ini, fim = objetos[-1]
    fora = (texto[:ini] + texto[fim:]).replace("```json", "").replace("```", "").strip()
    if fora:
        problemas.append("texto_fora_do_json")
    for nome, tipo in campos.items():
        if nome not in obj:
            problemas.append(f"campo_ausente:{nome}")
        elif tipo is not None and (not isinstance(obj[nome], tipo) or (tipo != bool and isinstance(obj[nome], bool))):
            problemas.append(f"tipo_errado:{nome}")
    conf = obj.get("confianca")
    if isinstance(conf, (int, float)) and not 0 <= conf <= 1:
        problemas.append("confianca_fora_de_0_1")
    if obj.get("abstencao") is True and obj.get("resposta") is not None:
        problemas.append("abstencao_com_resposta")
    if obj.get("abstencao") is False and obj.get("resposta") is None and not obj.get("lista") and not obj.get("ids"):
        problemas.append("sem_resposta_e_sem_abstencao")
    estruturais = [p for p in problemas if p != "texto_fora_do_json"]
    return {"valida": not estruturais, "problemas": problemas, "objeto": obj}
