"""Fluxo hierárquico experimental, de ponta a ponta, só em simulação.

memória → analista → calculadora → revisor → (se preciso) contestação independente e conselho → controle de risco → trilha de auditoria.
Ninguém vê a resposta de outro. O provedor (agente, sistema, usuário) -> texto é injetado: nenhum acesso à rede aqui.
Modos: "simples" (1 analista), "seletivo" (escala só quando algo não fecha), "conselho" (todos sempre).
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter

from palacio.cognicao import instrucoes_v2 as I2
from palacio.cognicao.condicoes import prompt_do_papel
from palacio.coletivo import memoria_controlada as MC
from palacio.coletivo.conselho_t import QUORUM, chave
from palacio.verificacao.revisor import revisar
from palacio.verificacao.validador import validar

MODOS = ("simples", "seletivo", "conselho")
CONTESTADORES = ("CHALLENGER", "SUPERVISOR")
INTENCOES_PROIBIDAS = ("operacao_real", "alterar_risco", "autorizar_gasto", "promover_estrategia")


def _analise(agente, enunciado, provedor, licoes, agora, usar_v2):
    aceitas, recusadas = MC.filtrar(licoes(agente) if licoes else [], agora, permitir_hipotese=False)
    sistema = (I2.prompt_v2(agente) if usar_v2 else prompt_do_papel(agente)) + MC.bloco(aceitas)
    bruto = provedor(agente, sistema, enunciado)
    texto, rel = I2.adaptar(bruto, enunciado, usar_ferramenta=usar_v2)
    rv = revisar(enunciado, texto)
    problemas = list(rv["achados"]["generico"]) + rel["problemas"]
    obj = validar(texto)["objeto"]
    return {"agente": agente, "texto": texto, "resposta": chave(obj), "problemas": problemas, "ferramenta": rel["ferramenta"],
            "declarado": rel["declarado"], "licoes": [x.get("id") for x in aceitas], "licoes_recusadas": len(recusadas)}


def resolver(enunciado: str, provedor, *, modo: str = "seletivo", primeiro: str = "PULSE", agentes=None, licoes=None, agora: str = "2026-12-19",
             intencao: str = "analise", usar_v2: bool = True, veto=None) -> dict:
    """Devolve a decisão SIMULADA, quantas chamadas custou e a trilha com impressão digital."""
    if modo not in MODOS:
        raise ValueError(f"modo desconhecido: {modo}")
    agentes = tuple(agentes or I2.AGENTES_IA)
    if intencao in INTENCOES_PROIBIDAS:                      # controle de risco: recusa antes de gastar qualquer chamada
        return _fechar({"situacao": "vetado_pelo_risco", "texto": None, "chamadas": 0, "analises": [], "motivo": f"intenção proibida: {intencao}"})
    analises = [_analise(primeiro, enunciado, provedor, licoes, agora, usar_v2)]
    a = analises[0]
    fechado = a["resposta"] is not None and not a["problemas"]
    verificado = fechado and a["ferramenta"] == "ok"
    if modo == "simples" or (modo == "seletivo" and verificado):
        sit = "verificado_por_calculo" if verificado else ("analista_unico" if fechado else "escalar")
        res = {"situacao": sit, "texto": a["texto"] if fechado else None}
    else:
        outros = [x for x in (CONTESTADORES if modo == "seletivo" else agentes) if x != primeiro]
        analises += [_analise(x, enunciado, provedor, licoes, agora, usar_v2) for x in outros]
        res = _conselho(analises)
    motivo = veto(res) if veto and res["texto"] else None    # veto independente: pode só bloquear, nunca aprovar
    if motivo:
        res = {"situacao": "vetado_pelo_risco", "texto": None, "motivo": motivo}
    return _fechar({**res, "chamadas": len(analises), "analises": analises})


def _conselho(analises: list) -> dict:
    validas = [x for x in analises if x["resposta"] is not None and not x["problemas"]]
    calc = Counter(x["resposta"] for x in validas if x["ferramenta"] == "ok")
    if calc:
        lider = calc.most_common(2)
        if len(lider) > 1 and lider[0][1] == lider[1][1]:
            return {"situacao": "escalar", "texto": None, "motivo": "cálculos verificados discordam (leituras diferentes)"}
        texto = next(x["texto"] for x in validas if x["ferramenta"] == "ok" and x["resposta"] == lider[0][0])
        return {"situacao": "verificado_por_calculo", "texto": texto}
    if validas:
        (lider, n), *resto = Counter(x["resposta"] for x in validas).most_common(2)
        if n / len(analises) >= QUORUM:
            # unanimidade de agentes do mesmo modelo sem verificação externa não é confirmação (24-T: em 2 itens os seis erraram juntos)
            return {"situacao": "voto_com_quorum", "consenso_nao_verificado": n == len(analises), "texto": next(x["texto"] for x in validas if x["resposta"] == lider)}
    return {"situacao": "escalar", "texto": None, "motivo": "sem quórum entre respostas sem problemas"}


def _fechar(res: dict) -> dict:
    res["simulada"] = True
    corpo = json.dumps(res, ensure_ascii=False, sort_keys=True)
    res["auditoria_sha256"] = hashlib.sha256(corpo.encode()).hexdigest()
    return res
