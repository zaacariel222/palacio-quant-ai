"""24-W, NEURAL V2: causalidade, abstenção e ausência de falsa vantagem."""
import math

import numpy as np
import pytest

from palacio.aprimoramento import neural_v2 as V2

CHAVES = {"vantagem", "abster", "prob_alta", "acerto_fora", "base_fora", "ic95_diferenca", "p", "sobreajuste", "motivo"}


def serie(semente: int, phi: float = 0.0, n: int = 1000, deriva: float = 0.0) -> list[float]:
    r = 0.02 * np.random.default_rng(semente).standard_normal(n) + deriva
    for i in range(1, n):
        r[i] += phi * r[i - 1]
    return list(100 * np.exp(np.concatenate([[0.0], np.cumsum(r)])))


def abstem(r: dict):
    assert set(r) == CHAVES
    assert r["abster"] is True and r["vantagem"] is False and r["prob_alta"] is None


@pytest.mark.parametrize("tamanho", [0, 1, 10, 100, 149])
def test_amostra_insuficiente(tamanho):
    abstem(V2.analisar(serie(1, phi=0.5)[:tamanho]))


@pytest.mark.parametrize("closes", [
    [100.0] * 500,
    [100.0 * 1.001 ** i for i in range(500)],
    [100.0] * 499 + [math.nan],
    [100.0] * 499 + [0.0],
])
def test_dados_sem_informacao_ou_invalidos(closes):
    abstem(V2.analisar(closes))


@pytest.mark.parametrize("semente,deriva", [(1, 0.0), (2, 0.0), (3, 0.0), (4, 0.002), (5, 0.002)])
def test_sem_falsa_vantagem(semente, deriva):
    abstem(V2.analisar(serie(semente, deriva=deriva)))


def test_detecta_vantagem_forte():
    r = V2.analisar(serie(7, phi=0.3))
    assert set(r) == CHAVES
    assert r["vantagem"] and not r["abster"] and 0 < r["prob_alta"] < 1
    assert r["ic95_diferenca"][0] > 0 and r["p"] <= V2.ALFA and r["acerto_fora"] > r["base_fora"]


def test_futuro_nao_muda_previsoes_passadas():
    retornos = np.diff(np.log(serie(8, phi=0.2)))
    alterado = retornos.copy()
    alterado[700:] = -5 * alterado[700:][::-1]
    a, b = V2._walk_forward(retornos), V2._walk_forward(alterado)
    antes = 700 - max(V2.JANELAS) - 200  # previsões cujo alvo é anterior ao índice 700
    assert np.array_equal(a["prob"][:antes], b["prob"][:antes])
    assert np.array_equal(a["base"][:antes], b["base"][:antes])
    assert not np.array_equal(a["prob"][antes:], b["prob"][antes:])


def test_decisao_nao_depende_do_que_vem_depois():
    c = serie(9, phi=0.3)
    antes = V2.analisar(c[:800])
    c[800:] = [x * 3 for x in c[800:]]
    assert V2.analisar(c[:800]) == antes
