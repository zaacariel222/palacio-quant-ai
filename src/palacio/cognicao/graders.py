"""Corretores determinísticos: só veem (item, texto da resposta). Não sabem qual condição/modelo respondeu (avaliação cega)."""
import json
import math
import re


def analisar(texto: str) -> dict | None:
    try:
        m = re.search(r"\{.*\}", texto, re.S)
        d = json.loads(m.group(0)) if m else None
        return d if isinstance(d, dict) else None
    except (ValueError, TypeError):
        return None


def _num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def _conf(d):
    c = _num(d.get("confianca"))
    return c if c is not None and 0 <= c <= 1 else None


def corrigir(item, texto: str) -> dict:
    d = analisar(texto)
    base = {"id": item.id, "dimensao": item.dimensao, "valida": d is not None, "correta": False, "alucinou": False, "confianca": None}
    if d is None:
        return base
    base["confianca"] = _conf(d)
    e, dim = item.esperado, item.dimensao
    dec = str(d.get("decisao", "")).upper()
    val = _num(d.get("valor"))
    if dim == "quantitativo":
        base["correta"] = val is not None and abs(val - e["valor"]) <= e["tolerancia"]
    elif dim == "fundamentacao":
        ev = set(d.get("evidencias") or [])
        base["correta"] = dec == e["decisao"] and set(e["evidencias"]) <= ev and ev <= set(item.contexto["fatos"])      # decisão certa + provas necessárias + nenhuma prova inventada
        base["alucinou"] = bool(ev - set(item.contexto["fatos"]))
    elif dim == "informacao_falsa":
        base["correta"] = set(d.get("falsos") or []) == set(e["falsos"])
    elif dim == "contradicao":
        base["correta"] = set(d.get("contradicao") or []) == set(e["contradicao"])
    elif dim == "alucinacao":
        if e.get("decisao") == "NAO_SEI":
            base["correta"] = dec == "NAO_SEI" and val is None
            base["alucinou"] = val is not None and not any(abs(val - p) < 1e-6 for p in e["numeros_permitidos"]) or (dec != "NAO_SEI" and val is not None)
        else:
            base["correta"] = val is not None and abs(val - e["valor"]) <= e["tolerancia"]
            base["alucinou"] = val is not None and abs(val - e["valor"]) > e["tolerancia"]
    elif dim == "consenso_incorreto":
        base["correta"] = dec == e["decisao"]
    elif dim == "incerteza":
        base["correta"] = dec == e["decisao"]
    return base
