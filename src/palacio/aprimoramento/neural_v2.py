"""NEURAL V2 (experimental, Fase 24-W): abstém-se por padrão.

Só declara vantagem quando uma logística pequena, reajustada em walk-forward
(treino sempre anterior ao ponto previsto, normalização só com o treino), acerta
mais que o acaso com as mesmas proporções de previsões (Pesaran-Timmermann, com
variância HAC) e também mais que a classe majoritária do treino.

`ic95_diferenca` e `p` referem-se à diferença contra o acaso; `base_fora` é o
acerto da classe majoritária do treino.
Sem autoridade de decisão e sem ligação com a produção.
"""
import math
from typing import Sequence

import numpy as np

MIN_CANDLES = 150
ALFA = 0.025            # unilateral; equivale ao limite inferior do IC95 acima de zero
PASSO = 25              # previsões entre reajustes
MIN_POR_LADO = 20       # previsões de alta e de queda; abaixo disso não há evidência
MIN_FORA = 100          # previsões fora da amostra
JANELAS = (1,)          # atributos: média dos últimos k log-retornos
L2 = 1.0


def _resposta(motivo: str, **campos) -> dict:
    saida = {"vantagem": False, "abster": True, "prob_alta": None, "acerto_fora": None, "base_fora": None,
             "ic95_diferenca": None, "p": None, "sobreajuste": False, "motivo": motivo}
    saida.update(campos)
    return saida


def _atributos(retornos: np.ndarray, janelas: Sequence[int]) -> np.ndarray:
    """Linha i usa somente retornos até o índice i + max(janelas) - 1."""
    maior = max(janelas)
    soma = np.concatenate([[0.0], np.cumsum(retornos)])
    fim = np.arange(maior, len(retornos) + 1)
    return np.column_stack([(soma[fim] - soma[fim - k]) / k for k in janelas])


def _ajustar(x: np.ndarray, y: np.ndarray):
    """Logística com L2 por Newton; devolve uma função que dá P(alta)."""
    media, desvio = x.mean(axis=0), x.std(axis=0)
    desvio = np.where(desvio > 0, desvio, 1.0)

    def desenho(z):  # corta extremos para caudas pesadas não dominarem o ajuste
        return np.column_stack([np.ones(len(z)), np.clip((z - media) / desvio, -4, 4)])

    d = desenho(x)
    pesos = np.zeros(d.shape[1])
    pena = np.diag([0.0] + [L2] * x.shape[1])
    for _ in range(6):
        p = 1 / (1 + np.exp(-np.clip(d @ pesos, -30, 30)))
        hessiana = (d * (p * (1 - p))[:, None]).T @ d + pena + 1e-9 * np.eye(len(pesos))
        pesos -= np.linalg.solve(hessiana, d.T @ (p - y) + pena @ pesos)
    return lambda z: 1 / (1 + np.exp(-np.clip(desenho(z) @ pesos, -30, 30)))


def _walk_forward(retornos: np.ndarray, janelas: Sequence[int] = JANELAS) -> dict | None:
    """Previsões fora da amostra do retorno seguinte. Retornos nulos não contam (nem alta nem queda)."""
    x = _atributos(retornos, janelas)
    conhecidos, atual = x[:-1], x[-1:]
    seguinte = retornos[max(janelas):]
    conhecidos, seguinte = conhecidos[seguinte != 0], seguinte[seguinte != 0]
    y = (seguinte > 0).astype(float)
    m = len(y)
    inicio = min(200, max(100, m // 4))
    if m - inicio < MIN_FORA:
        return None
    prob, base, dentro = np.empty(m - inicio), np.empty(m - inicio), []
    for a in range(inicio, m, PASSO):
        b = min(a + PASSO, m)
        modelo = _ajustar(conhecidos[:a], y[:a])
        maioria = float(y[:a].mean() >= 0.5)
        prob[a - inicio:b - inicio] = modelo(conhecidos[a:b])
        base[a - inicio:b - inicio] = maioria
        dentro.append(np.mean(_acima_do_acaso(modelo(conhecidos[:a]) >= 0.5, y[:a])))
    alvo = y[inicio:]
    previsao = (prob >= 0.5).astype(float)
    return {"prob": prob, "previsao": previsao, "base": base, "alvo": alvo, "ganho_dentro": float(np.mean(dentro)),
            "prob_atual": float(_ajustar(conhecidos, y)(atual)[0])}


def _acima_do_acaso(previsao: np.ndarray, alvo: np.ndarray) -> np.ndarray:
    """Parcelas cuja média é o acerto menos o acerto esperado se previsão e alvo fossem independentes."""
    return 2 * (previsao - previsao.mean()) * (alvo - alvo.mean())


def _erro_padrao(d: np.ndarray) -> float:
    """Newey-West; nunca menor que o erro padrão sem dependência."""
    n = len(d)
    e = d - d.mean()
    iid = longa = float(e @ e) / n
    atrasos = int(4 * (n / 100) ** (2 / 9))
    for k in range(1, atrasos + 1):
        longa += 2 * (1 - k / (atrasos + 1)) * float(e[k:] @ e[:-k]) / n
    return math.sqrt(max(longa, iid) / (n - 1))


def analisar(closes: list[float], *, janelas: Sequence[int] = JANELAS, trava_sobreajuste: bool = True) -> dict:
    """Analisa fechamentos já fechados, do mais antigo ao mais recente.

    `janelas` e `trava_sobreajuste` existem só para a comparação das hipóteses.
    """
    if len(closes) < MIN_CANDLES:
        return _resposta(f"amostra insuficiente: {len(closes)} fechamentos, mínimo {MIN_CANDLES}")
    preco = np.asarray(closes, dtype=float)
    if preco.ndim != 1 or not np.all(np.isfinite(preco)) or np.any(preco <= 0):
        return _resposta("dados inválidos: preço ausente, infinito ou não positivo")
    r = _walk_forward(np.diff(np.log(preco)), janelas)
    if r is None:
        return _resposta("poucos retornos não nulos para avaliar fora da amostra")

    certo, certo_base = r["previsao"] == r["alvo"], r["base"] == r["alvo"]
    d = _acima_do_acaso(r["previsao"], r["alvo"])
    ganho, ep = float(d.mean()), _erro_padrao(d)
    campos = {"acerto_fora": float(certo.mean()), "base_fora": float(certo_base.mean())}
    altas = int(r["previsao"].sum())
    if min(altas, len(certo) - altas) < MIN_POR_LADO or ep == 0:
        return _resposta("modelo quase só prevê um lado; sem evidência de vantagem", **campos)

    p = 0.5 * math.erfc(ganho / ep / math.sqrt(2))
    sobreajuste = r["ganho_dentro"] > 0.01 and r["ganho_dentro"] - ganho > 1.645 * ep
    campos.update(ic95_diferenca=[ganho - 1.96 * ep, ganho + 1.96 * ep], p=p, sobreajuste=bool(sobreajuste))
    if p > ALFA or ganho <= 0:
        return _resposta("ganho fora da amostra compatível com o acaso", **campos)
    if campos["acerto_fora"] <= campos["base_fora"]:
        return _resposta("não acerta mais que a classe majoritária", **campos)
    if sobreajuste and trava_sobreajuste:
        return _resposta("sobreajuste: ganho dentro da amostra muito acima do ganho fora", **campos)
    campos.update(vantagem=True, abster=False, prob_alta=r["prob_atual"])
    return _resposta("ganho fora da amostra acima do acaso; não prova rentabilidade", **campos)
