"""Fase 11 — testes estatísticos determinísticos por amostra (amostra i usa a semente [semente, i]).

Assim um experimento interrompido e retomado produz exatamente os mesmos números de um sem interrupção.

- bootstrap_pareado: bootstrap estacionário (Politis-Romano, blocos geométricos de média `bloco`, circular)
  dos retornos líquidos diários da estratégia E do comprar-e-manter com os MESMOS índices; devolve a
  diferença de retorno total e de Sharpe. Mede a incerteza do resultado observado.
- montecarlo_nulo: embaralha os retornos do mercado (destrói qualquer dependência temporal), roda a
  estratégia no caminho embaralhado e guarda o retorno total líquido. O valor-p é a fração de caminhos sem
  estrutura em que a estratégia se saiu tão bem quanto no histórico real.
- walk_forward: a cada janela de teste, escolhe entre as candidatas (inclusive caixa) a de melhor Sharpe no
  treino (só dados anteriores) e aplica no teste. Os testes não se sobrepõem e são concatenados.
"""
from __future__ import annotations

import numpy as np

from motor import CUSTO_OFICIAL, metricas, retornos_liquidos


def _sharpe(g):
    sd = g.std(ddof=1)
    return float(g.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0


def indices_estacionarios(n: int, bloco: float, rng) -> np.ndarray:
    idx = np.empty(n, dtype=np.int64)
    t = int(rng.integers(n))
    novos = rng.random(n) < 1.0 / bloco
    inicios = rng.integers(0, n, size=n)
    for k in range(n):
        if k and novos[k]:
            t = int(inicios[k])
        idx[k] = t
        t = (t + 1) % n
    return idx


def bootstrap_pareado(g_est, g_ref, inicio: int, quantidade: int, semente: int, bloco: float = 20.0):
    g_est, g_ref = np.asarray(g_est), np.asarray(g_ref)
    out = []
    for i in range(inicio, inicio + quantidade):
        idx = indices_estacionarios(len(g_est), bloco, np.random.default_rng([semente, i]))
        a, b = g_est[idx], g_ref[idx]
        out.append([float(np.prod(1 + a) - np.prod(1 + b)), _sharpe(a) - _sharpe(b)])
    return out


def montecarlo_nulo(fech, estrategia, inicio: int, quantidade: int, semente: int, custo=CUSTO_OFICIAL):
    fech = np.asarray(fech, float)
    r = fech[1:] / fech[:-1]
    out = []
    for i in range(inicio, inicio + quantidade):
        rng = np.random.default_rng([semente, i])
        caminho = fech[0] * np.concatenate([[1.0], np.cumprod(rng.permutation(r))])
        g = retornos_liquidos(caminho, estrategia(caminho), custo)
        out.append(float(np.prod(1 + g) - 1))
    return out


def valor_p(observado: float, nulos) -> float:
    nulos = np.asarray(nulos)
    return float((1 + np.sum(nulos >= observado)) / (len(nulos) + 1))


def holm(pvals: dict) -> dict:
    itens = sorted(pvals.items(), key=lambda kv: kv[1])
    m, ajust, maior = len(itens), {}, 0.0
    for k, (nome, p) in enumerate(itens):
        maior = max(maior, min(1.0, (m - k) * p))
        ajust[nome] = maior
    return ajust


def walk_forward(fech, candidatas: dict, treino_min: int = 730, teste: int = 90, custo=CUSTO_OFICIAL):
    fech = np.asarray(fech, float)
    sinais = {n: f(fech) for n, f in candidatas.items()}          # causais: pos[t] usa só fech[..t]
    liquidos = {n: retornos_liquidos(fech, p, custo) for n, p in sinais.items()}
    dobras, oos, pos_oos = [], [], []
    inicio = treino_min
    while inicio + teste <= len(fech) - 1:
        treino = slice(0, inicio)                                  # g[k] = retorno do dia k+1
        escolhida = max(candidatas, key=lambda n: (_sharpe(liquidos[n][treino]), n == "caixa"))
        teste_sl = slice(inicio, inicio + teste)
        g = liquidos[escolhida][teste_sl]
        oos.append(g)
        pos_oos.append(sinais[escolhida][inicio:inicio + teste])
        dobras.append({"inicio": inicio, "escolhida": escolhida, "retorno": float(np.prod(1 + g) - 1),
                       "comprar_manter": float(np.prod(1 + liquidos["comprar_manter"][teste_sl]) - 1)})
        inicio += teste
    if not oos:
        return {"dobras": [], "oos": None}
    g = np.concatenate(oos)
    ref = liquidos["comprar_manter"][treino_min:treino_min + len(g)]
    return {"dobras": dobras, "oos": metricas(g, np.concatenate(pos_oos + [[0.0]])).dict(),
            "comprar_manter_oos": metricas(ref).dict(), "treino_min": treino_min, "teste": teste}
