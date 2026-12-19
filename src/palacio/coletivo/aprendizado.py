"""Aprendizado com erros: classificação, ciclo de 10 passos e rotinas de revisão (funções; NADA é agendado)."""
from __future__ import annotations

from collections import Counter

from palacio.coletivo.memoria import Memoria
from palacio.verificacao import coerencia, matematica, validador


def classificar(resposta: str, stop: str | None = None) -> list[str]:
    """Só categorias detectáveis por código, a partir da resposta. Interpretação, lógica e alucinação exigem revisão."""
    cats = []
    v = validador.validar(resposta, stop)
    if "truncada" in v["problemas"]:
        cats.append("falha_ferramenta")
    elif not v["valida"]:
        cats.append("comunicacao")
    if any(d["status"] == "erro" for d in matematica.verificar_texto(resposta)["divergencias"]):
        cats.append("matematico")
    sus = {s["metodo"] for s in coerencia.verificar(resposta)}
    if sus:
        cats.append("contradicao")
    conf = (v["objeto"] or {}).get("confianca")
    if cats and isinstance(conf, (int, float)) and conf >= 0.9:
        cats.append("excesso_confianca")
    return cats


def resultado_financeiro(pnl: float, falhas_de_processo: list[str]) -> str:
    """Perda não é, por si, erro de raciocínio; ganho não é, por si, decisão correta: julga-se o processo."""
    if falhas_de_processo:
        return "erro_de_processo"
    return "processo_sem_falha_detectada_perda" if pnl < 0 else "processo_sem_falha_detectada_ganho"


def ciclo(mem: Memoria, erro_id: str, em: str, revisor: str, regressao: list, ineditos: list, antes, depois) -> dict:
    """Passos 6-10: roda versão anterior e corrigida (funções caso -> bool "acertou") isoladas e registra o veredito."""
    casos = [*regressao, *ineditos]
    a, d = [bool(antes(c)) for c in casos], [bool(depois(c)) for c in casos]
    r = {"casos": len(casos), "acertos_antes": sum(a), "acertos_depois": sum(d), "regressoes": sum(x and not y for x, y in zip(a, d))}
    r["veredito"] = mem.registrar_validacao(erro_id, em, revisor, evidencia=f"regressao={len(regressao)} ineditos={len(ineditos)}", **r)
    return r


def revisao_pos_tarefa(resposta: str, stop: str | None = None) -> dict:
    cats = classificar(resposta, stop)
    return {"precisa_revisao": bool(cats), "categorias": cats}


def revisao_periodica(mem: Memoria, desde: str, ate: str, minimo_recorrente: int = 2) -> dict:
    """Serve para as revisões diária, semanal e mensal: muda apenas a janela."""
    erros = [e for e in mem.erros(ate) if e["criada_em"] >= desde]
    rec = Counter((e["agente"], e["categoria"]) for e in erros)
    recorrentes = [{"agente": a, "categoria": c, "ocorrencias": n} for (a, c), n in rec.most_common() if n >= minimo_recorrente]
    return {"janela": [desde, ate], "erros": len(erros), "por_categoria": dict(Counter(e["categoria"] for e in erros)), "recorrentes": recorrentes,
            "recomendacoes": [f"criar teste de regressão e hipótese para {r['agente']}/{r['categoria']}" for r in recorrentes],
            "hipoteses_pendentes": len(mem.conhecimento(ate, "hipotese"))}
