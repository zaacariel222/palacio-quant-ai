"""Memória de erros por agente a partir de um livro de avaliação, com barreira contra contaminação.

O que se guarda fica marcado como partição "avaliacao_24t". Antes de uma tarefa, o agente recebe SÓ lições gerais (sem números, sem respostas),
nunca enunciados guardados; partições de avaliação/holdout não recebem nada.
"""
from __future__ import annotations

import hashlib
import re

from palacio.cognicao import bateria_t as B, pago_t as P
from palacio.coletivo.memoria import Memoria
from palacio.verificacao import calculadora as C, leitor_t
from palacio.verificacao.validador import validar

PARTICOES_BLOQUEADAS = ("avaliacao", "avaliacao_24t", "validacao_final", "holdout")
NUMERICAS = ("contexto", "matematica", "calibracao", "incerteza", "premissa_falsa")
LICOES = {
    "matematico": ("Antes de responder a uma conta, não calcule de cabeça: envie a especificação à calculadora e copie o valor devolvido.",
                   "resposta numérica emitida sem cálculo conferido", "calculadora determinística"),
    "contradicao": ("Só marque o veredito depois de avaliar cada passo; confira se o campo resposta diz o mesmo que a justificativa.",
                    "veredito escrito antes da análise (hipótese)", "validar veredito x justificativa e devolver"),
    "comunicacao": ("Confira cada restrição do pedido (quantidade, limite de palavras, ordem, termos proibidos) antes de enviar.",
                    "restrição de formato não conferida", "validador de formato"),
    "interpretativo": ("Verifique a premissa e o sinal implícito dos valores antes de recusar ou aceitar o enunciado.",
                       "leitura do enunciado", "revisão por outro agente"),
    "falha_ferramenta": ("Responda com um único JSON curto; não escreva a análise longa antes dele.",
                         "resposta cortada pelo teto de tokens", "limitar texto"),
}


def classificar(item, obj: dict | None, stop: str | None) -> str:
    if stop == "max_tokens":
        return "falha_ferramenta"
    if obj is None:
        return "comunicacao"
    if item.dim == "instrucoes":
        return "comunicacao"
    if item.dim == "contestacao":
        return "contradicao"
    r = str(obj.get("resposta")).upper()
    if obj.get("abstencao") or "PREMISSA" in r or item.dim not in NUMERICAS:
        return "interpretativo"
    return "matematico"


def construir(mem: Memoria, linhas: list[dict], itens) -> dict:
    """Idempotente: o que já foi registrado não se repete (a memória é só de acréscimo)."""
    itens = {i.id: i for i in itens}
    resp = {(r["agente"], r["chamada"]): r for r in linhas if not P.falhou(r) and not P.cortada_no_teto_antigo(r)}
    ja = {x["id"] for x in mem._linhas("SELECT id FROM experiencias")}
    novos = 0
    for (ag, chamada), r in sorted(resp.items()):
        iid, suf = chamada.split(":")
        it = itens.get(iid)
        if it is None or suf != "a":
            continue
        b = resp.get((ag, f"{iid}:b")) if it.prompt_b else None
        if it.prompt_b and not b:
            continue
        xid = f"24t-{ag}-{iid}"
        if xid in ja or B.corrigir_t(it, r["texto"], b["texto"] if b else None)["correta"]:
            continue
        obj = validar(r["texto"])["objeto"]
        cat = classificar(it, obj, r["stop"])
        licao, causa, correcao = LICOES[cat]
        spec = leitor_t.especificar(it.prompt)
        calc = C.calcular(spec) if spec else None
        teste = "sem teste automático"
        if calc and calc["status"] == "ok":
            v = calc["valor"]
            ref = __import__("json").dumps({"resposta": v if isinstance(v, str) else float(round(v, 2)), "abstencao": False, "confianca": 1, "justificativa": "calc"})
            teste = "calculadora reproduz o gabarito" if B.corrigir_t(it, ref, ref if it.prompt_b else None)["correta"] else "calculadora NÃO reproduz o gabarito"
        quando = f"{r['dia']}T00:00:00"
        conf = (obj or {}).get("confianca")
        mem.registrar_experiencia(xid, quando, ag, "claude-haiku-5-5 / prompt de produção", it.dim, f"particao=avaliacao_24t item={iid}", it.prompt,
                                  r["texto"][:600], [f"hash_item={hash_texto(it.prompt)}", f"teste_de_regressao={teste}"],
                                  float(conf) if isinstance(conf, (int, float)) else None, "errada pelo corretor oficial")
        mem.registrar_erro("e-" + xid, quando, xid, cat, "resposta reprovada", causa, correcao, "auditoria-24t")
        novos += 1
    existentes = {x["id"] for x in mem._linhas("SELECT id FROM conhecimento")}
    for cat, (texto, _, _) in LICOES.items():
        if f"licao-{cat}" not in existentes and mem._linhas("SELECT 1 FROM erros WHERE categoria=?", cat):
            mem.publicar(f"licao-{cat}", "2026-12-19T00:00:00", "licao", texto, "auditoria 24-T (partição avaliacao_24t)", "2026-12-19", "2027-12-31")
    return {"erros_novos": novos, "erros_total": len(mem._linhas("SELECT 1 FROM erros")), "integra": mem.integra()}


def hash_texto(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()[:16]


def consultar_antes_da_tarefa(mem: Memoria, agente: str, enunciado: str, particao: str, ate: str) -> list[dict]:
    """Lições para os erros que ESTE agente já cometeu em tarefas parecidas. Vazio em avaliações e quando o enunciado já está na memória."""
    if particao in PARTICOES_BLOQUEADAS:
        return []
    h = f"hash_item={hash_texto(enunciado)}"
    if mem._linhas("SELECT 1 FROM experiencias WHERE instr(evidencias, ?) > 0", h):
        return []                                                          # tarefa já vista numa avaliação: nada é revelado
    spec = leitor_t.especificar(enunciado)
    cats = {}
    for e in mem.erros(ate, agente):
        anterior = leitor_t.especificar(e["entrada"])
        if (spec and anterior and spec["operacao"] == anterior["operacao"]) or (not spec and not anterior):
            cats[e["categoria"]] = cats.get(e["categoria"], 0) + 1
    base = {x["id"]: x for x in mem.conhecimento(ate) if x["status"] != "invalidado"}
    return [{"licao": re.sub(r"\d+", "N", base[f"licao-{c}"]["texto"]), "status": base[f"licao-{c}"]["status"], "erros_anteriores": n}
            for c, n in sorted(cats.items(), key=lambda x: -x[1]) if f"licao-{c}" in base]


def monitoramento(mem: Memoria, ate: str) -> dict:
    """Só contagens: nada de enunciado ou resposta."""
    out: dict = {}
    for e in mem.erros(ate):
        a = out.setdefault(e["agente"], {"erros": 0, "por_categoria": {}, "por_tarefa": {}})
        a["erros"] += 1
        for campo, k in (("por_categoria", e["categoria"]), ("por_tarefa", e["tipo_tarefa"])):
            a[campo][k] = a[campo].get(k, 0) + 1
    return out
