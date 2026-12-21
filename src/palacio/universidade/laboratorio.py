"""Laboratório de comparação: funções PURAS sobre séries diárias já geradas pelo motor existente (research/homologacao/baixa_frequencia).
Bootstrap estacionário (bloco médio 20, semente fixa, pure Python) para a diferença pareada de retornos diários.
`alfa` permite correção de Bonferroni (alfa/K) sobre a família declarada. Regra de mérito: só há 'efeito' se o IC95% da diferença média diária exclui 0; caso contrário 'sem evidência estatística'."""
import math
import random

BLOCO = 20
B = 1000
SEMENTE = 20261221


def retornos_de_equity(eq) -> list:
    return [b / a - 1 for a, b in zip(eq, eq[1:])]


def queda_maxima(eq) -> float:
    pico, pior = eq[0], 0.0
    for x in eq:
        pico = max(pico, x)
        pior = min(pior, x / pico - 1)
    return pior


def _indices(n, b, bloco, semente):
    rng = random.Random(semente)
    p = 1.0 / bloco
    out = []
    for _ in range(b):
        i = rng.randrange(n)
        row = [i]
        for _ in range(n - 1):
            i = rng.randrange(n) if rng.random() < p else (i + 1) % n
            row.append(i)
        out.append(row)
    return out


def ic_diferenca(dif, b=B, bloco=BLOCO, semente=SEMENTE, alfa=0.05) -> dict:
    n = len(dif)
    obs = sum(dif) / n
    medias = sorted(sum(dif[i] for i in row) / n for row in _indices(n, b, bloco, semente))
    lo, hi = medias[int(alfa / 2 * (b - 1))], medias[int(round((1 - alfa / 2) * (b - 1)))]
    return {"alfa": alfa, "media_diaria": obs, "ic95": [lo, hi], "exclui_zero": bool(lo > 0 or hi < 0),
            "leitura": "efeito positivo com confiança" if lo > 0 else "efeito negativo com confiança" if hi < 0 else "sem evidência estatística (IC inclui 0)"}


def metricas_marginais(ret_completo, ret_sem, eq_completo, eq_sem, alvo_completo, alvo_sem, ops_completo, ops_sem, **ic_kw) -> dict:
    """Marginal de X = completo - sem_X. alvo_*: posição desejada por dia (concatenada entre ativos) -> decisões influenciadas."""
    dif = [a - b for a, b in zip(ret_completo, ret_sem)]
    evitado = sum(min(a - b, -b) for a, b in zip(ret_completo, ret_sem) if b < 0 and a > b)   # parte da perda de sem-X que X evitou (nunca conta ganho de X)
    causado = sum(min(b - a, -a) for a, b in zip(ret_completo, ret_sem) if a < 0 and b > a)   # parte da perda de com-X que sem-X não teria
    ic = ic_diferenca(dif, **ic_kw)
    return {"decisoes_influenciadas": sum(1 for a, b in zip(alvo_completo, alvo_sem) if abs(a - b) > 1e-12),
            "resultado_marginal_liquido_pp": round(100 * (eq_completo[-1] / eq_completo[0] - eq_sem[-1] / eq_sem[0]), 4),
            "perdas_evitadas_pp": round(100 * evitado, 4), "perdas_causadas_pp": round(100 * causado, 4),
            "operacoes_a_mais": ops_completo - ops_sem,
            "impacto_drawdown_pp": round(100 * (queda_maxima(eq_completo) - queda_maxima(eq_sem)), 4),   # positivo: X reduz a queda máxima
            "ic95_media_diaria_pp": [round(100 * ic["ic95"][0], 6), round(100 * ic["ic95"][1], 6)], "confianca": ic["leitura"],
            "exclui_zero": ic["exclui_zero"], "media_diaria_pp": round(100 * ic["media_diaria"], 6)}
