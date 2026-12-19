"""Conselho hierárquico experimental sobre respostas JÁ dadas independentemente (nenhum agente vê a resposta de outro).

Passos: 1 análises independentes; 2 cálculo determinístico; 3 contestação (revisor); 4 contradições; 5 evidências;
6 incerteza (divergência); 7 supervisão (veto independente); 8 conclusão simulada; 9 trilha para auditoria; 10 lições propostas.
Agentes do mesmo modelo são correlacionados: unanimidade não é prova e divergência manda o caso para cima.
"""
from __future__ import annotations

import json
import re
from collections import Counter

from palacio.coletivo.hierarquia import INDEPENDENTES, decisao_final
from palacio.verificacao import calculadora as C
from palacio.verificacao.leitor_t import especificar
from palacio.verificacao.revisor import revisar
from palacio.verificacao.validador import validar

QUORUM = 2 / 3


def chave(obj: dict | None) -> str | None:
    if obj is None:
        return None
    if obj.get("abstencao") is True:
        return "ABSTENCAO"
    r = obj.get("resposta")
    if r is None:
        if obj.get("lista"):
            return "LISTA"                                  # resposta aberta: conta a forma, não o conteúdo
        return "IDS:" + ",".join(sorted(map(str, obj.get("ids") or [])))
    try:
        r = f"{C.numero(r).normalize():f}"
    except (C.Falta, C.Invalido):
        r = str(r).strip().upper().rstrip(".")
    return r + (":" + ",".join(map(str, obj.get("ids") or [])) if r == "FALHA" else "")


def deliberar(prompt: str, respostas: dict[str, dict], usar_calculadora: bool = True, prompt_b: str | None = None,
              vetos: dict[str, str] | None = None) -> dict:
    """respostas = {agente: {"a": texto, "stop_a": ..., "b": texto (só paráfrase)}}. Devolve decisão simulada e trilha."""
    vetos = dict(vetos or {})
    if set(vetos) - set(INDEPENDENTES):
        raise ValueError("só mecanismos independentes emitem veto")
    spec = especificar(prompt) if usar_calculadora else None
    trilha = {"analises": {}, "calculo": None, "licoes": []}
    votos, contestados = {}, {}
    for ag, r in respostas.items():
        rv = revisar(prompt, r["a"], r.get("stop_a"))       # sem spec: a contestação não usa o gabarito da calculadora
        obj = validar(r["a"])["objeto"]
        k = chave(obj)
        problemas = list(rv["achados"]["generico"])
        if prompt_b and "b" in r and chave(validar(r["b"])["objeto"]) != k:
            problemas.append("paráfrase com resposta diferente")
        trilha["analises"][ag] = {"resposta": k, "problemas": problemas, "confianca": (obj or {}).get("confianca")}
        (contestados if problemas or k is None else votos)[ag] = k
    texto_final, situacao, origem = None, "escalar", None
    if spec is not None:
        c = C.calcular(spec)
        trilha["calculo"] = {"operacao": spec["operacao"], "status": c["status"], "valor": str(c.get("valor"))}
        if C.evidencias_ausentes(spec, prompt) or c["status"] != "ok":
            situacao = "bloqueado_calculo"
        else:
            v = c["valor"]
            val = v if isinstance(v, str) else float(round(v, 2))
            if spec["operacao"] == "menor_resultado" or (not isinstance(v, str) and v == int(v)):
                val = int(v)
            texto_final = json.dumps({"resposta": val, "abstencao": False, "lista": [], "ids": [], "confianca": 1.0, "justificativa": "calculado"}, ensure_ascii=False)
            situacao, origem = "calculado", "calculadora"
        for ag, a in trilha["analises"].items():
            if texto_final and a["resposta"] != chave(json.loads(texto_final)):
                trilha["licoes"].append({"agente": ag, "tipo": "divergiu_do_calculo", "resposta": a["resposta"]})
    elif votos:
        cont = Counter(votos.values()).most_common(2)
        lider, n = cont[0]
        if n / len(respostas) >= QUORUM or (len(cont) == 1 and n >= 2):
            origem = next(a for a, k in votos.items() if k == lider)
            texto_final, situacao = respostas[origem]["a"], "voto_com_quorum"
        elif n >= 2 and (len(cont) == 1 or cont[1][1] < n):
            origem = next(a for a, k in votos.items() if k == lider)
            texto_final, situacao = respostas[origem]["a"], "maioria_fraca_revisar"
    for ag, k in contestados.items():
        trilha["licoes"].append({"agente": ag, "tipo": "contestado", "motivos": trilha["analises"][ag]["problemas"]})
    supervisao = decisao_final("APOIAR" if texto_final else "ABSTER", vetos)
    if vetos:
        texto_final, situacao = None, "veto"
    return {"situacao": situacao, "texto": texto_final, "origem": origem, "divergencia": len(set(votos.values())) > 1,
            "contestados": sorted(contestados), "supervisao": supervisao, "trilha": trilha, "simulada": True,
            "independentes_efetivos": "agentes do mesmo modelo são correlacionados (24-T: ~2,75 de 6)"}


def licoes_texto(motivos: list[str]) -> str:
    return re.sub(r"-?\d[\d.,]*", "N", "; ".join(motivos))[:200]
