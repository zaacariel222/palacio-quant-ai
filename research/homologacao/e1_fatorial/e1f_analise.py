"""E1 fatorial: analise pre-especificada (sem API). Testes pareados por item com agrupamento, Holm, interacao e descritivos.

Teste primario = permutacao por sinal dos itens (exata): a diferenca (novo - base) de cada item e somada nos agentes (valor em -k..k); sob H0 (sem efeito) o sinal
de cada item e simetrico; o p bilateral exato vem da convolucao (inteiros grandes, sem aproximacao). Com 1 agente os valores sao -1/0/+1 e o teste coincide
EXATAMENTE com o McNemar exato (a suite testa isso). Com 3 agentes por item ele respeita o agrupamento que o McNemar por par ignora (anti-conservador).
"""
from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[0] / "inteligencia_coletiva"))
import ic_estat as E  # noqa: E402

PRIMARIOS = ("P1", "P2", "P3", "P4")


def p_permutacao_sinal(d: list[int]) -> float:
    """p bilateral exato de H0: cada d_i tem sinal simetrico. d_i inteiros (soma dos agentes do item). Itens com d_i = 0 nao informam."""
    a = [abs(int(x)) for x in d if int(x) != 0]
    obs = abs(sum(int(x) for x in d))
    if not a:
        return 1.0
    T = sum(a)
    formas = [0] * (T + 1)
    formas[0] = 1
    for v in a:                                   # P = soma dos |d_i| dos itens com sinal +; S = 2P - T
        novo = formas[:]
        for k in range(T - v + 1):
            if formas[k]:
                novo[k + v] += formas[k]
        formas = novo
    favor = sum(f for k, f in enumerate(formas) if abs(2 * k - T) >= obs)
    return float(Fraction(favor, 2 ** len(a)))


def contraste(dados: dict, novo: str, base: str) -> dict:
    """dados[braco][(item, agente)] = 0/1. Usa so os pares presentes nos dois bracos."""
    chaves = sorted(set(dados[novo]) & set(dados[base]))
    if not chaves:
        raise ValueError("sem pares comuns")
    n11 = n10 = n01 = n00 = 0
    por_item: dict = {}
    for it, ag in chaves:
        x, y = dados[novo][(it, ag)], dados[base][(it, ag)]            # x = novo, y = base
        n11 += x and y
        n01 += x and not y
        n10 += (not x) and y
        n00 += (not x) and (not y)
        por_item[it] = por_item.get(it, 0) + int(x) - int(y)
    n = len(chaves)
    mc = E.mcnemar(int(n01), int(n10))
    dif, lo, hi = E.diferenca_pareada_newcombe(int(n11), int(n10), int(n01), int(n00))
    return {"novo": novo, "base": base, "pares": n, "itens": len(por_item), "acerto_novo": (n11 + n01) / n, "acerto_base": (n11 + n10) / n, "diferenca": dif,
            "ic95_newcombe_por_par": [lo, hi], "melhorou_so_novo": int(n01), "piorou_so_novo": int(n10), "discordancia_D": (n01 + n10) / n,
            "p_primario_permutacao_por_item": p_permutacao_sinal(list(por_item.values())), "p_mcnemar_exato_por_par_referencia": mc["p_exato"]}


def analisar(dados: dict, contrastes: list[tuple]) -> dict:
    """contrastes: lista de (id, novo, base, papel, hipotese). Holm so nos primarios; Holm em todos como referencia."""
    linhas = {}
    for cid, novo, base, papel, _ in contrastes:
        if novo in dados and base in dados:
            linhas[cid] = {**contraste(dados, novo, base), "papel": papel}
    prim = [c for c in linhas if linhas[c]["papel"] == "primario"]
    aj = E.holm([linhas[c]["p_primario_permutacao_por_item"] for c in prim]) if prim else []
    for c, p in zip(prim, aj):
        linhas[c]["p_holm_primarios"] = p
    todos = list(linhas)
    for c, p in zip(todos, E.holm([linhas[c]["p_primario_permutacao_por_item"] for c in todos])):
        linhas[c]["p_holm_todos_referencia"] = p
    return linhas


def interacao(dados: dict, n_boot: int = 10000, semente: int = 1) -> dict:
    """(BC - C) - (B - A) por item (soma nos agentes, dividido pelos pares); IC percentil por bootstrap de itens. Exploratorio: nao ha p confirmatorio."""
    if not all(b in dados for b in ("A", "B", "C", "BC")):
        return {"disponivel": False}
    chaves = sorted(set.intersection(*[set(dados[b]) for b in ("A", "B", "C", "BC")]))
    itens = sorted({i for i, _ in chaves})
    por = {i: [a for j, a in chaves if j == i] for i in itens}
    v = np.array([sum((dados["BC"][(i, a)] - dados["C"][(i, a)]) - (dados["B"][(i, a)] - dados["A"][(i, a)]) for a in por[i]) / len(por[i]) for i in itens], float)
    rng = np.random.default_rng(semente)
    m = v[rng.integers(0, len(v), size=(n_boot, len(v)))].mean(axis=1)
    return {"disponivel": True, "estimativa": float(v.mean()), "ic95_bootstrap_itens": [float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))], "itens": len(itens)}


def de_registros(regs: list[dict]) -> dict:
    """regs: [{'braco','item','agente','correta'}] -> dados[braco][(item, agente)] = 0/1."""
    out: dict = {}
    for r in regs:
        out.setdefault(r["braco"], {})[(r["item"], r["agente"])] = int(bool(r["correta"]))
    return out
