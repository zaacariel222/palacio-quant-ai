"""Testes do motor V2: causalidade, custos, regras de entrada e filtro de defeitos."""
import csv
import numpy as np
import pytest
from motor_v2 import Painel, carteira, donchian, momentum, reversao, rompimento_vol, regime, CUSTO, PASSO


def painel(c, h=None, l=None):
    c = np.asarray(c, float)
    if c.ndim == 1: c = c[:, None]
    h = c * 1.001 if h is None else h; l = c * 0.999 if l is None else l
    return Painel(np.arange(len(c)) * PASSO, c.copy(), h, l, c, [f"A{j}" for j in range(c.shape[1])])


@pytest.mark.parametrize("f", [lambda p: donchian(p, 20), lambda p: reversao(p, 2.0), lambda p: rompimento_vol(p, 0.5),
                               lambda p: momentum(p, 42), lambda p: regime(p, donchian(p, 20), 300)])
def test_sem_olhar_o_futuro(f):
    rng = np.random.default_rng(1)
    c = 100 * np.cumprod(1 + rng.normal(0, 0.02, (800, 5)), axis=0)
    d1 = f(painel(c))
    c2 = c.copy(); c2[600:] *= rng.uniform(0.5, 2.0, c2[600:].shape)
    d2 = f(painel(c2))
    assert np.array_equal(d1[:600], d2[:600])


def test_custo_de_ida_e_volta_e_latencia():
    c = np.r_[np.full(50, 100.0), np.full(50, 110.0)]
    p = painel(c)
    d = np.zeros((100, 1)); d[60:70] = 1          # decide na barra 60, sai na 70
    g, w, ops = carteira(p, d)
    assert w[60, 0] == pytest.approx(0.1) and w[59, 0] == 0
    assert len(ops) == 1 and ops[0] == pytest.approx((1 - CUSTO) ** 2 - 1)   # preço parado no período: só custo
    assert g.sum() == pytest.approx(-2 * 0.1 * CUSTO)


def test_donchian_entra_no_rompimento():
    c = np.r_[np.full(30, 100.0), np.full(5, 105.0)]
    d = donchian(painel(c), 20)
    assert d[29, 0] == 0 and d[30, 0] == 1


def test_filtro_de_defeito_exclui_salto(tmp_path):
    for nome, mult in (("BOMUSDT", 1.0), ("RUIMUSDT", 5.0)):
        with open(tmp_path / f"{nome}_4h.csv", "w", newline="") as f:
            w = csv.writer(f)
            for i in range(50):
                x = 10.0 * (mult if (nome == "RUIMUSDT" and i == 25) else 1)
                w.writerow([i * PASSO, x, x, x, x, 1])
    p, excl = Painel.ler(tmp_path)
    assert p.nomes == ["BOMUSDT"] and "RUIMUSDT" in excl


def test_no_maximo_dez_vagas():
    rng = np.random.default_rng(2)
    c = 100 * np.cumprod(1 + rng.normal(0, 0.01, (100, 15)), axis=0)
    g, w, ops = carteira(painel(c), np.ones((100, 15)))
    assert (w.sum(axis=1) <= 1 + 1e-12).all() and ((w > 0).sum(axis=1) <= 10).all()
