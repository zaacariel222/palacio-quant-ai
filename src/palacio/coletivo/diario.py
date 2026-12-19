"""24-V: diário de cada agente, como VISÃO sobre `memoria.py` (não é um novo armazenamento).

Uma lição é de UM agente, nasce hipótese e só chega às decisões dele depois de validação independente aprovada.
"""
from __future__ import annotations

from collections import Counter

from palacio.coletivo.memoria import Memoria

REINCIDENCIA = 2                                                    # mesma categoria de erro 2 vezes ou mais


def propor_licao(mem: Memoria, agente: str, categoria: str, texto: str, em: str, valido_ate: str, erro: str | None = None) -> str:
    """Só se o agente já errou nessa categoria; fica ligada ao erro indicado ou ao primeiro ainda sem validação aprovada (24-W, achado G2 da auditoria)."""
    erros = [e for e in mem.erros(em, agente) if e["categoria"] == categoria]
    if not erros:
        raise ValueError(f"{agente} não tem erro registrado em '{categoria}': não há o que aprender")
    if erro is not None and erro not in {e["id"] for e in erros}:
        raise ValueError(f"erro {erro} não é deste agente nesta categoria")
    ident = f"licao-{agente}-{categoria}"
    n = len({r["id"] for r in mem._linhas("SELECT id FROM conhecimento WHERE id LIKE ?", ident + "%")})
    ident = f"{ident}-{n + 1}" if n else ident
    mem.publicar(ident, em, "licao", texto, f"erros do próprio agente ({agente}/{categoria})", em[:10], valido_ate, erro=erro or next((e["id"] for e in erros if not _aprovadas(mem, e["id"])), erros[-1]["id"]))
    return ident


def _aprovadas(mem: Memoria, erro: str) -> list[str]:
    return [v["criada_em"] for v in mem._linhas("SELECT criada_em FROM validacoes WHERE erro=? AND veredito='aprovada'", erro)]


def _licoes(mem: Memoria, agente: str, ate: str) -> list[dict]:
    meus = {e["id"] for e in mem.erros("9999", agente)}
    ultima = {r["id"]: r for r in mem._linhas("SELECT * FROM conhecimento WHERE criada_em<=? ORDER BY seq", ate)}
    return [r for r in ultima.values() if r["erro"] in meus]


def licoes_para_decisao(mem: Memoria, agente: str, ate: str) -> list[dict]:
    """O ÚNICO caminho da lição até a decisão: validada DEPOIS de escrita, vigente na data e do próprio agente."""
    nasceu = {r["id"]: r["criada_em"] for r in mem._linhas("SELECT id, criada_em FROM conhecimento WHERE versao=1")}
    return [r for r in _licoes(mem, agente, ate) if r["status"] == "validado" and r["valido_de"] <= ate[:10] <= r["valido_ate"]
            and any(nasceu[r["id"]] <= v <= ate for v in _aprovadas(mem, r["erro"]))]


def historico(mem: Memoria, agente: str, ate: str) -> dict:
    erros = mem.erros(ate, agente)
    cont = Counter(e["categoria"] for e in erros)
    validacoes = mem._linhas("SELECT v.* FROM validacoes v JOIN erros e ON e.id=v.erro JOIN experiencias x ON x.id=e.experiencia WHERE x.agente=? AND v.criada_em<=?", agente, ate)
    licoes = _licoes(mem, agente, ate)
    return {
        "decisoes": mem.experiencias(agente, ate),
        "erros": erros,
        "causas": sorted({e["causa_provavel"] for e in erros}),            # hipótese de causa, não causa demonstrada
        "correcoes_propostas": sorted({e["correcao_proposta"] for e in erros}),
        "reincidentes": {k: n for k, n in sorted(cont.items()) if n >= REINCIDENCIA},
        "licoes": [r for r in licoes if r["status"] != "invalidado"],
        "evidencias_de_melhoria": [v for v in validacoes if v["veredito"] == "aprovada"],
        "licoes_invalidadas": [r for r in licoes if r["status"] == "invalidado"],
    }
