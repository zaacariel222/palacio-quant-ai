import numpy as np

import risco_v4 as R


def rets(k, n=60, seed=0, comum=0.0):
    rng = np.random.default_rng(seed)
    base = rng.normal(0, 0.01, (n, 1))
    return comum * base + (1 - comum) * rng.normal(0, 0.01, (n, k))


def test_teto_do_regime():
    assert R.teto_regime(True, 0.6) == 1.0 and R.teto_regime(True, 0.4) == 0.5
    assert R.teto_regime(False, 0.6) == 0.5 and R.teto_regime(False, float("nan")) == 0.0


def test_concentracao_exposicao_e_nunca_aumenta():
    r = R.Risco(5, j_btc=0)
    w = r.aplicar(100, np.array([0.6, 0.3, 0.1, 0, 0]), 1.0, 1.0, rets(5) * 0.2)
    assert w[0] <= 0.40 + 1e-12 and w[1] <= 0.20 + 1e-12 and w.sum() <= 1 + 1e-12
    assert np.all(w <= np.array([0.6, 0.3, 0.1, 0, 0]) + 1e-12)
    w2 = R.Risco(5, 0).aplicar(100, np.array([0.3, 0.3, 0.3, 0.1, 0]), 1.0, 0.5, rets(5) * 0.2)
    assert w2.sum() <= 0.5 + 1e-12
    assert R.Risco(5, 0).aplicar(1, np.full(5, 0.2), 1.0, 0.0, rets(5)).sum() == 0


def test_descarta_par_muito_correlacionado():
    X = rets(3, seed=1); X[:, 2] = X[:, 1] * 1.01             # ativo 2 é cópia do 1
    w = R.Risco(3, None).aplicar(100, np.array([0.0, 0.2, 0.19]), 1.0, 1.0, X * 0.2)
    assert w[1] > 0 and w[2] == 0


def test_vol_alvo_reduz_exposicao():
    X = rets(5, seed=2, comum=0.9) * 5                         # vol diária alta e correlacionada
    w = R.Risco(5, None, {"corr_par": 1.01}).aplicar(100, np.full(5, 0.2), 1.0, 1.0, X)
    vol = np.sqrt(w @ np.cov(X.T) @ w * 365)
    assert vol <= 0.25 + 1e-9


def test_perdas_e_disjuntor():
    r = R.Risco(2, None)
    X = rets(2, seed=3) * 0.1
    cheio = r.aplicar(1, np.array([0.2, 0.2]), 1.0, 1.0, X).sum()
    meia = r.aplicar(2, np.array([0.2, 0.2]), 0.89, 1.0, X).sum()
    assert np.isclose(meia, cheio * 0.5)
    assert r.aplicar(3, np.array([0.2, 0.2]), 0.81, 1.0, X).sum() == 0 and r.disjuntor == 3
    assert r.aplicar(9, np.array([0.2, 0.2]), 0.85, 1.0, X).sum() == 0          # < 7 dias
    assert r.aplicar(10, np.array([0.2, 0.2]), 0.85, 0.0, X).sum() == 0         # regime adverso: continua em caixa
    w = r.aplicar(11, np.array([0.2, 0.2]), 0.85, 1.0, X).sum()                 # volta com metade
    assert np.isclose(w, cheio * 0.5) and r.pico == 0.85
    assert np.isclose(r.aplicar(12, np.array([0.2, 0.2]), 0.85 * 1.06, 1.0, X).sum(), cheio)
