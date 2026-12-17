import numpy as np

import auditoria_economica as A


class P:
    def __init__(self, o, c):
        self.o, self.c = np.asarray(o, float), np.asarray(c, float)
        self.t = np.arange(len(self.o))


def test_retorno_de_execucao_sem_olhar_alem_de_i_mais_2():
    rng = np.random.default_rng(1)
    o = 1 + rng.random((12, 3)); c = 1 + rng.random((12, 3))
    r = A.retorno_execucao(P(o, c))
    assert np.isclose(r[3, 1], o[5, 1] / o[4, 1] - 1)
    o2 = o.copy(); o2[6:] *= 5                       # muda o futuro depois de i+2
    assert np.allclose(A.retorno_execucao(P(o2, c))[:4], r[:4])


def test_deslistado_usa_ultimo_fechamento():
    o = np.array([[1.0], [2.0], [np.nan], [np.nan]]); c = np.array([[1.0], [2.2], [np.nan], [np.nan]])
    assert np.isclose(A.retorno_execucao(P(o, c))[0, 0], 2.2 / 2.0 - 1)


def test_decomposicao_soma_exata():
    rng = np.random.default_rng(3)
    T, K = 50, 6
    r = rng.normal(0, 0.02, (T, K)); r[5, 2] = np.nan
    W = rng.random((T, K)) * (rng.random((T, K)) > 0.5) / K
    U = rng.random((T, K)) > 0.3; U[:, 0] = True
    d = A.decompor(W, r, U, 4)
    assert np.allclose(d["mercado"] + d["momento"] + d["selecao"], d["total"])
    assert np.isclose(d["momento"].mean(), np.mean((W.sum(1)[4:T - 2] - d["exposicao_media"]) * d["universo"]))


def test_bootstrap_detecta_vantagem_e_nao_inventa():
    rng = np.random.default_rng(5)
    assert A.bootstrap_blocos(rng.normal(0.01, 0.01, 1000), reps=500) < 0.01
    assert A.bootstrap_blocos(rng.normal(0.0, 0.01, 1000) - 0.0005, reps=500) > 0.5


def test_n_efetivo():
    assert np.isclose(A.n_efetivo(np.array([0.25, 0.25, 0.25, 0.25, 0])), 4)
    assert np.isclose(A.n_efetivo(np.array([0.9, 0.1])), 1 / (0.81 + 0.01))
