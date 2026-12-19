"""Independência entre agentes: erros em comum e valor do consenso. Entrada: [{"agente", "item", "resposta" (normalizada, hashável), "correta"}].

Só itens respondidos por TODOS os agentes entram. Agentes do mesmo modelo tendem a errar juntos: o consenso deles vale menos do que parece.
"""
from __future__ import annotations

import itertools
import random
from collections import Counter


def _tabela(registros):
    agentes = sorted({r["agente"] for r in registros})
    por: dict = {}
    for r in registros:
        por.setdefault(r["item"], {})[r["agente"]] = r
    return agentes, {i: v for i, v in por.items() if len(v) == len(agentes)}


def _phi(a: list[int], b: list[int]) -> float | None:
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    den = (ma * (1 - ma) * mb * (1 - mb)) ** 0.5
    return None if den == 0 else (sum(x * y for x, y in zip(a, b)) / n - ma * mb) / den


def _consenso(itens, agentes):
    """(acerto da maioria, acerto médio individual). Empate conta como fração dos empatados que está certa."""
    maj = ind = 0.0
    for v in itens:
        votos = Counter(v[a]["resposta"] for a in agentes)
        topo = max(votos.values())
        lideres = [x for x, c in votos.items() if c == topo]
        certas = {v[a]["resposta"] for a in agentes if v[a]["correta"]}
        maj += sum(x in certas for x in lideres) / len(lideres)
        ind += sum(v[a]["correta"] for a in agentes) / len(agentes)
    return maj / len(itens), ind / len(itens)


def analisar(registros, repeticoes: int = 1000, semente: int = 24) -> dict:
    agentes, itens = _tabela(registros)
    if not itens or len(agentes) < 2:
        return {"itens": len(itens), "situacao": "sem dados"}
    erros = {a: [int(not v[a]["correta"]) for v in itens.values()] for a in agentes}
    pares = []
    for a, b in itertools.combinations(agentes, 2):
        ambos = [v for v in itens.values() if not v[a]["correta"] and not v[b]["correta"]]
        uniao = sum(x or y for x, y in zip(erros[a], erros[b]))
        pares.append({"par": f"{a}+{b}", "erram_juntos": len(ambos), "jaccard": len(ambos) / uniao if uniao else None,
                      "phi": _phi(erros[a], erros[b]), "mesma_resposta_errada": sum(v[a]["resposta"] == v[b]["resposta"] for v in ambos)})
    repetidos = []
    for i, v in itens.items():
        for resp, c in Counter(v[a]["resposta"] for a in agentes if not v[a]["correta"]).items():
            if c >= 2:
                repetidos.append({"item": i, "resposta": resp, "agentes": sorted(a for a in agentes if v[a]["resposta"] == resp and not v[a]["correta"])})
    phis = [p["phi"] for p in pares if p["phi"] is not None]
    rho = sum(phis) / len(phis) if phis else None
    k = len(agentes)
    lista = list(itens.values())
    maj, ind = _consenso(lista, agentes)
    rnd = random.Random(semente)
    dif = sorted((lambda m, i: m - i)(*_consenso(rnd.choices(lista, k=len(lista)), agentes)) for _ in range(repeticoes))
    unanimes = [v for v in lista if len({v[a]["resposta"] for a in agentes}) == 1]
    return {"agentes": k, "itens": len(lista), "itens_com_algum_erro": sum(any(not v[a]["correta"] for a in agentes) for v in lista),
            "pares": pares, "mesmo_erro": repetidos, "correlacao_media_de_erros": rho,
            "n_efetivo_de_agentes": None if rho is None else k / (1 + (k - 1) * max(rho, 0.0)),
            "acerto_maioria": maj, "acerto_medio_individual": ind, "melhor_individual": max(1 - sum(e) / len(e) for e in erros.values()),
            "ganho_da_maioria_ic95": (dif[int(0.025 * repeticoes)], dif[int(0.975 * repeticoes) - 1]),
            "unanimidade": {"itens": len(unanimes), "errados": sum(not v[agentes[0]]["correta"] for v in unanimes)}}
