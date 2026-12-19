"""Relação entre confiança declarada e acerto: Brier, ECE, tabela de confiabilidade e intervalos. Entrada: [{"confianca": float, "correta": bool, "item": str}]."""
from __future__ import annotations

import random

from palacio.cognicao.metricas import wilson

MIN_N = 100            # abaixo disso ECE/Brier são só descritivos (ECE é enviesado para cima em amostra pequena)
MIN_FAIXA = 10


def brier(r):
    return sum((x["confianca"] - x["correta"]) ** 2 for x in r) / len(r)


def faixas(r, k: int = 5) -> list[dict]:
    out = []
    for i in range(k):
        f = [x for x in r if min(int(x["confianca"] * k), k - 1) == i]
        if f:
            ac = sum(x["correta"] for x in f)
            out.append({"faixa": f"{i / k:.1f}-{(i + 1) / k:.1f}", "n": len(f), "confianca_media": sum(x["confianca"] for x in f) / len(f),
                        "acerto": ac / len(f), "ic95": wilson(ac, len(f)), "poucos_dados": len(f) < MIN_FAIXA})
    return out


def ece(r, k: int = 5) -> float:
    return sum(f["n"] / len(r) * abs(f["confianca_media"] - f["acerto"]) for f in faixas(r, k))


def bootstrap(r, estatistica, repeticoes: int = 1000, semente: int = 24) -> tuple[float, float]:
    """IC 95% reamostrando ITENS (respostas ao mesmo item não são independentes)."""
    grupos: dict = {}
    for i, x in enumerate(r):
        grupos.setdefault(x.get("item", i), []).append(x)
    g, rnd = list(grupos.values()), random.Random(semente)
    vals = sorted(estatistica([x for grupo in rnd.choices(g, k=len(g)) for x in grupo]) for _ in range(repeticoes))
    return vals[int(0.025 * repeticoes)], vals[int(0.975 * repeticoes) - 1]


def analisar(registros) -> dict:
    r = [x for x in registros if isinstance(x.get("confianca"), (int, float)) and 0 <= x["confianca"] <= 1]
    if not r:
        return {"n": 0, "situacao": "sem dados"}
    n_itens = len({x.get("item", i) for i, x in enumerate(r)})
    ok = n_itens >= MIN_N
    return {"n": len(r), "itens": n_itens, "situacao": "amostra suficiente" if ok else f"amostra insuficiente (<{MIN_N} itens): apenas descritivo",
            "brier": brier(r), "ece": ece(r), "ic95_brier": bootstrap(r, brier) if ok else None, "ic95_ece": bootstrap(r, ece) if ok else None,
            "confianca_media": sum(x["confianca"] for x in r) / len(r), "acerto": sum(x["correta"] for x in r) / len(r),
            "erros_com_confianca_alta": sum(x["confianca"] >= 0.9 and not x["correta"] for x in r), "faixas": faixas(r)}
