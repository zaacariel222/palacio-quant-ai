"""Conselho experimental: análises independentes -> conferências por código -> vetos -> conclusão SIMULADA.

Consenso não é verdade: agentes do mesmo modelo contam como UMA voz.
"""
from __future__ import annotations

from collections import Counter

from palacio.coletivo.hierarquia import INDEPENDENTES, PAPEIS, decisao_final
from palacio.verificacao import coerencia, matematica, validador


def deliberar(analises: dict[str, dict], evidencias: set[str], objecoes: list[str] | None = None, vetos: dict[str, str] | None = None) -> dict:
    """analises = {agente: {"resposta": JSON bruto do agente, "origem": "modelo ou família de cálculo"}}; `evidencias` = ids que existem."""
    vetos = dict(vetos or {})
    if set(vetos) - set(INDEPENDENTES):
        raise ValueError("só mecanismos independentes emitem veto")
    achados, posicoes = {}, {}
    for ag, x in analises.items():
        if ag not in PAPEIS:
            raise KeyError(ag)
        v = validador.validar(x["resposta"])
        probs = []
        if not v["valida"]:
            probs.append("formato: " + ", ".join(v["problemas"]))
        probs += [f"cálculo: {d['expressao']} = {d['escrito']} (calculado {d['calculado']})"
                  for d in matematica.verificar_texto(x["resposta"])["divergencias"] if d["status"] == "erro"]
        probs += [f"contradição: {s['motivo']}" for s in coerencia.verificar(x["resposta"])]
        obj = v["objeto"] or {}
        probs += [f"fundamentação: evidência inexistente '{i}'" for i in obj.get("ids") or [] if str(i) not in evidencias]
        achados[ag] = probs
        if v["objeto"] is not None and not probs and not obj.get("abstencao"):
            posicoes[ag] = (x["origem"], str(obj.get("resposta")))
    vozes: dict[str, set] = {}
    for origem, resp in posicoes.values():
        vozes.setdefault(origem, set()).add(resp)
    votos = Counter(next(iter(r)) for r in vozes.values() if len(r) == 1)          # origem dividida não vota
    topo = votos.most_common(2)
    apoio = topo[0][0] if topo and topo[0][1] >= 2 and (len(topo) == 1 or topo[1][1] < topo[0][1]) else None
    postura = "ABSTER" if apoio is None or objecoes else f"APOIAR {apoio}"
    return {"achados": achados, "agentes_com_posicao": len(posicoes), "vozes_independentes": len(vozes), "votos_por_voz": dict(votos),
            "objecoes": list(objecoes or []), **decisao_final(postura, vetos), "aviso": "consenso não é verdade; conclusão simulada"}
