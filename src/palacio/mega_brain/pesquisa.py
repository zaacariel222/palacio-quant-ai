"""Ferramentas de pesquisa (Fase 24-M). Só medem; nenhuma escolhe parâmetro ou período.

Todas determinísticas (semente fixa) para que o mesmo dado dê o mesmo número.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import statistics as st
from typing import Sequence


def media_ic(x: Sequence[float], reps: int = 5000, nivel: float = 0.95, seed: int = 1) -> dict:
    """Bootstrap simples da média (supõe observações independentes)."""
    if len(x) < 2:
        return {"n": len(x), "media": x[0] if x else None, "ic": None}
    r = random.Random(seed)
    m = sorted(st.mean(r.choices(x, k=len(x))) for _ in range(reps))
    a = (1 - nivel) / 2
    return {"n": len(x), "media": st.mean(x), "ic": [m[int(a * reps)], m[int((1 - a) * reps) - 1]]}


def media_ic_blocos(x: Sequence[float], bloco: int | None = None, reps: int = 5000, nivel: float = 0.95,
                    seed: int = 1) -> dict:
    """Bootstrap em blocos móveis: respeita a dependência entre observações vizinhas (bloco ≈ n^(1/3))."""
    n = len(x)
    if n < 4:
        return media_ic(x, reps, nivel, seed)
    b = bloco or max(2, round(n ** (1 / 3)))
    r = random.Random(seed)
    medias = []
    for _ in range(reps):
        amostra: list[float] = []
        while len(amostra) < n:
            i = r.randrange(0, n - b + 1)
            amostra.extend(x[i:i + b])
        medias.append(st.mean(amostra[:n]))
    medias.sort()
    a = (1 - nivel) / 2
    return {"n": n, "bloco": b, "media": st.mean(x), "ic": [medias[int(a * reps)], medias[int((1 - a) * reps) - 1]]}


def autocorrelacao(x: Sequence[float], lag: int = 1) -> float | None:
    n = len(x)
    if n <= lag + 2:
        return None
    m = st.mean(x)
    den = sum((v - m) ** 2 for v in x)
    return sum((x[i] - m) * (x[i + lag] - m) for i in range(n - lag)) / den if den else None


def n_efetivo(x: Sequence[float]) -> float | None:
    """Tamanho efetivo da amostra com autocorrelação de ordem 1: n (1 - ρ) / (1 + ρ)."""
    rho = autocorrelacao(x)
    return None if rho is None else len(x) * (1 - rho) / (1 + rho)


def teste_permutacao_pareado(a: Sequence[float], b: Sequence[float], reps: int = 10000, seed: int = 1) -> dict:
    """H0: a e b têm a mesma média (diferenças pareadas com sinal trocado ao acaso). p bilateral."""
    d = [x - y for x, y in zip(a, b)]
    obs = st.mean(d) if d else 0.0
    if not d or all(v == 0 for v in d):
        return {"diferenca_media": obs, "p": 1.0, "n": len(d)}
    r = random.Random(seed)
    extremos = sum(abs(st.mean([v if r.random() < 0.5 else -v for v in d])) >= abs(obs) - 1e-15
                   for _ in range(reps))
    return {"diferenca_media": obs, "p": (extremos + 1) / (reps + 1), "n": len(d)}


def holm(pvalores: dict[str, float]) -> dict[str, float]:
    itens = sorted(pvalores.items(), key=lambda kv: kv[1])
    m, ajust, maximo = len(itens), {}, 0.0
    for i, (k, p) in enumerate(itens):
        maximo = max(maximo, min(1.0, (m - i) * p))
        ajust[k] = maximo
    return ajust


def estabilidade(por_periodo: dict[str, float]) -> dict:
    vals = list(por_periodo.values())
    return {"periodos": len(vals), "positivos": sum(v > 0 for v in vals),
            "fracao_positiva": round(sum(v > 0 for v in vals) / len(vals), 3) if vals else None,
            "pior": min(vals) if vals else None, "melhor": max(vals) if vals else None}


def sensibilidade_custo(brutos_pct: Sequence[float], custos_pct: Sequence[float] = (0.0, 0.15, 0.30, 0.60)) -> list:
    """Expectativa por operação (em % do valor da posição) para cada custo de ida e volta."""
    return [{"custo_ida_volta_pct": c, "expectativa_pct": round(st.mean(brutos_pct) - c, 4) if brutos_pct else None}
            for c in custos_pct]


def entradas_aleatorias(fechamentos: dict[str, list[float]], duracoes: Sequence[tuple[str, int]], custo_pct: float,
                        rodadas: int = 200, seed: int = 7) -> dict:
    """Referência D: mesmas quantidades e durações das operações reais, em instantes sorteados."""
    r = random.Random(seed)
    medias = []
    for _ in range(rodadas):
        res = []
        for ativo, dur in duracoes:
            serie = fechamentos[ativo]
            i = r.randrange(0, len(serie) - dur - 1)
            res.append((serie[i + dur] / serie[i] - 1) * 100 - custo_pct)
        medias.append(st.mean(res))
    medias.sort()
    return {"rodadas": rodadas, "media": st.mean(medias), "p2_5": medias[int(0.025 * rodadas)],
            "p97_5": medias[int(0.975 * rodadas) - 1]}


def percentil_contra_referencia(valor: float, referencia: Sequence[float]) -> float:
    return sum(v <= valor for v in referencia) / len(referencia) if referencia else math.nan


def impressao_preregistro(criterios: dict) -> str:
    """Hash do pré-registro: grava-se ANTES de rodar; o relatório confere que o critério não mudou."""
    return hashlib.sha256(json.dumps(criterios, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
