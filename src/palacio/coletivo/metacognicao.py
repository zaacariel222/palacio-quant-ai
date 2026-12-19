"""Autoavaliação operacional (metacognição computacional por regras; não há consciência)."""
from __future__ import annotations

from palacio.coletivo.hierarquia import PAPEIS
from palacio.coletivo.memoria import Memoria

LIMITACOES_IA = ("pode errar contas simples com confiança alta", "os 6 agentes de IA usam o mesmo modelo: erros correlacionados",
                 "não verifica fontes fora do que recebe")
LIMITACOES_CODIGO = ("só trata os casos programados", "não interpreta texto livre")


def autoavaliar(agente: str, tarefa: str, disponiveis: set[str], mem: Memoria | None = None, ate: str = "9999", confianca: float | None = None) -> dict:
    """`tarefa` é a especialidade exigida; `disponiveis` são as entradas presentes."""
    p = PAPEIS[agente]
    faltam = [d for d in p.dependencias if d not in disponiveis]
    erros = mem.erros(ate, agente) if mem else []
    repetidos = [e for e in erros if e["tipo_tarefa"] == tarefa]
    competente = tarefa in p.especialidades
    outros = sorted(a for a, q in PAPEIS.items() if tarefa in q.especialidades and a != agente)
    motivos = (["erro anterior nesta especialidade"] if repetidos else []) + (["confiança abaixo de 0,6"] if confianca is not None and confianca < 0.6 else [])
    return {"agente": agente, "sabe": [d for d in p.dependencias if d in disponiveis], "especialidades": list(p.especialidades),
            "nao_sabe": [] if competente else [tarefa], "faltam": faltam, "erros_anteriores": [{"categoria": e["categoria"], "erro": e["erro"]} for e in erros],
            "limitacoes": list(LIMITACOES_IA if p.usa_ia else LIMITACOES_CODIGO),
            "pedir_revisao": bool(motivos), "motivos_revisao": motivos,
            "silenciar": not competente and p.nivel not in (5, 6, 7), "abster": bool(faltam),
            "encaminhar_para": [] if competente else outros}
