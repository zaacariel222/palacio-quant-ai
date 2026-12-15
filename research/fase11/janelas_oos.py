"""Avaliação temporal contínua. O módulo estatistica original permanece byte a byte
intacto para preservar os identificadores das simulações históricas."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

import estatistica as est
from motor import CUSTO_OFICIAL, metricas, retornos_liquidos

VERSAO = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def walk_forward(fech, candidatas: dict, treino_min: int = 730, teste: int = 90, custo=CUSTO_OFICIAL):
    fech = np.asarray(fech, float)
    sinais = {n: f(fech) for n, f in candidatas.items()}          # causais: pos[t] usa só fech[..t]
    liquidos = {n: retornos_liquidos(fech, p, custo) for n, p in sinais.items()}
    if treino_min < 2 or teste < 1:
        raise ValueError("Janelas inválidas")
    dobras, posicoes = [], []
    for inicio in range(treino_min, len(fech) - teste, teste):
        escolhida = max(candidatas, key=lambda n: (est._sharpe(liquidos[n][:inicio]), n == "caixa"))
        posicoes.append(sinais[escolhida][inicio:inicio + teste])
        dobras.append({"inicio": inicio, "escolhida": escolhida})
    if not dobras:
        return {"dobras": [], "oos": None}

    # Uma única carteira começa em caixa. A troca de modelo só tem custo
    # quando muda a exposição. Marcação a mercado no último fechamento.
    p = np.concatenate(posicoes)
    precos = fech[treino_min:treino_min + len(p) + 1]
    pos = np.r_[p, p[-1]]
    manter = np.ones_like(precos)
    g = retornos_liquidos(precos, pos, custo)
    ref = retornos_liquidos(precos, manter, custo)
    for i, dobra in enumerate(dobras):
        janela = slice(i * teste, (i + 1) * teste)
        dobra["retorno"] = float(np.prod(1 + g[janela]) - 1)
        dobra["comprar_manter"] = float(np.prod(1 + ref[janela]) - 1)
    return {"dobras": dobras, "oos": metricas(g, pos).dict(),
            "comprar_manter_oos": metricas(ref, manter).dict(), "treino_min": treino_min, "teste": teste}
