"""Instruções experimentais v2 dos seis agentes. As originais (`prompt_do_papel`) NÃO mudam; a v2 é o original + este acréscimo.

A resposta põe evidências, dados faltantes e a especificação do cálculo ANTES do veredito (achado da auditoria: responder antes de calcular
acompanhou o erro). Não se pede raciocínio interno: só itens verificáveis.
"""
from __future__ import annotations

import json
from decimal import Decimal

from palacio.cognicao.condicoes import prompt_do_papel
from palacio.cognicao.pago_t import AGENTES_IA
from palacio.verificacao import calculo_v2 as C2
from palacio.verificacao.validador import validar

VERSAO = "v2-2026-12-19"
BLOCO = (
    "\n\n[INSTRUÇÕES EXPERIMENTAIS v2] Estas substituem o formato pedido no enunciado. Responda com UM único objeto JSON, sem texto fora dele, "
    "com as chaves NESTA ORDEM:\n"
    '"evidencias": trechos curtos copiados do enunciado que sustentam a resposta;\n'
    '"dados_insuficientes": lista do que falta ([] se nada);\n'
    '"calculo": null se não há conta; se há, {"dados":[{"nome","valor","unidade"}],"passos":[{"nome","op","args":[nomes]}],"resultado":nome,"casas":2}. '
    "Unidades: BRL, un, adim, %, bps. Operações: soma, subtracao, multiplicacao, divisao, percentual_de(p,x), acrescer(x,p), descontar(x,p), "
    "variacao_percentual(inicial,final), minimo, maximo, rotulo_menor, rotulo_maior, exigir_decrescente. Use só números escritos no enunciado, "
    "sem separador de milhar; não faça a conta de cabeça: o sistema calcula;\n"
    '"conferencias": quando houver passos a julgar, [{"id","confere": true|false}] para CADA passo ([] caso contrário);\n'
    '"incertezas": lista curta ([] se nenhuma);\n'
    '"pede_revisao": true se os dados se contradizem, se há ambiguidade ou se você não tem segurança; senão false;\n'
    '"resposta", "abstencao", "lista", "ids": o veredito final, no mesmo significado pedido no enunciado (se "calculo" foi preenchido, '
    "preencha \"resposta\" mesmo que exista \"calculo\": o sistema recalcula);\n"
    '"confianca": de 0 a 1 — abaixo de 0.7 se houve conta que você não verificou;\n'
    '"justificativa": até 30 palavras, coerente com "resposta".'
)
ESPECIFICO = {
    "ORACLE": "Preencha 'conferencias' antes do veredito; percentuais sempre em 'calculo'.",
    "MAGNUS": "Toda conta vai em 'calculo', passo a passo; o número de 'resposta' é conferido e substituído pelo calculado.",
    "STRATEGIST": "Somas e produtos grandes vão em 'calculo', mesmo quando parecerem simples.",
    "CHALLENGER": "Seja curto: um único JSON. Julgue cada passo em 'conferencias'; 'resposta' só é VALIDO se todos conferirem.",
    "SUPERVISOR": "Antes de enviar, confira que 'resposta' diz o mesmo que 'justificativa' e que as restrições do pedido foram cumpridas.",
    "PULSE": "'resposta' só é VALIDO se nenhum item de 'conferencias' for false; o primeiro false define 'ids'.",
}


def prompt_v2(agente: str) -> str:
    if agente not in AGENTES_IA:
        raise ValueError(f"agente desconhecido: {agente}")
    return prompt_do_papel(agente) + BLOCO + "\n" + ESPECIFICO[agente]


def _como_json(v):
    return (int(v) if v == v.to_integral_value() else float(v)) if isinstance(v, Decimal) else v


def adaptar(texto: str, enunciado: str, usar_ferramenta: bool) -> tuple[str, dict]:
    """Converte a resposta v2 para o formato que o corretor entende. Com ferramenta, o número vem SEMPRE do Python.

    Cálculo com problema (leitura, unidade, inconsistência) BLOQUEIA a conclusão: não se usa o número que a IA escreveu no lugar.
    """
    obj = validar(texto)["objeto"]
    rel = {"ferramenta": "nao_usada", "problemas": [], "declarado": None}
    if obj is None:
        return texto, rel
    saida = {k: obj.get(k, padrao) for k, padrao in (("resposta", None), ("abstencao", False), ("lista", []), ("ids", []), ("confianca", None), ("justificativa", ""))}
    spec = obj.get("calculo")
    conf = obj.get("conferencias")
    if isinstance(conf, list) and str(saida["resposta"]).upper() == "VALIDO" and any(isinstance(x, dict) and x.get("confere") is False for x in conf):
        rel["problemas"].append("veredito VALIDO com passo reprovado")
    veredito = isinstance(saida["resposta"], str) and not saida["resposta"].strip().lstrip("-").replace(",", "").replace(".", "").isdigit()
    if usar_ferramenta and isinstance(spec, dict) and (spec.get("passos") or spec.get("faltam")):
        rel["declarado"] = saida["resposta"]
        leitura = C2.conferir_fonte(spec, enunciado)
        r = C2.calcular(spec)
        rel["ferramenta"] = r["status"]
        if veredito and r["unidade" if r["status"] == "ok" else "status"] != "rotulo":
            rel["ferramenta"] = "apoio"                # conta usada para julgar (VALIDO/FALHA): não substitui nem bloqueia o veredito
            rel["problemas"] += leitura
        elif r["status"] == "ok" and not leitura:
            saida.update(resposta=_como_json(r["valor"]), abstencao=False)
        else:
            rel["problemas"] += leitura or [r.get("motivo", r["status"])]
            saida.update(resposta=None, abstencao=True, justificativa="cálculo bloqueado" if r["status"] != "dados_insuficientes" else "dados insuficientes")
    return json.dumps(saida, ensure_ascii=False), rel
