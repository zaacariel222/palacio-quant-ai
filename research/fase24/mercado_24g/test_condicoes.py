import numpy as np
import pytest

import condicoes as C


def _painel(seed=3, T=3000, K=40):
    rng = np.random.default_rng(seed)
    comum = rng.normal(0, 0.01, (T, 1))
    c = 100 * np.exp(np.cumsum(comum + rng.normal(0, 0.01, (T, K)), axis=0))
    v = np.exp(rng.normal(13, 0.5, (T, K)))
    c[:200, ::7] = np.nan; v[:200, ::7] = np.nan
    return c, v


def test_indice_de_pesos_iguais_conhecido():
    c = np.array([[100, 100], [110, 90], [121, 81]], float)
    # retornos médios: (10% − 10%)/2 = 0 em cada barra
    assert np.allclose(C.indice_pesos_iguais(c), [1, 1, 1])


def test_amplitude_conhecida():
    T = 130
    c = np.ones((T, 4)) * 100
    c[-1] = [101, 101, 99, 100]   # dois acima, um abaixo, um igual (não está acima)
    assert C.amplitude(c)[-1] == pytest.approx(0.5)


def test_correlacao_de_series_identicas_e_um():
    rng = np.random.default_rng(0)
    base = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, 200)))
    c = np.column_stack([base] * 6); v = np.ones_like(c) * 1e6
    assert C.correlacao_media(c, v)[-1] == pytest.approx(1.0)


def test_pico_de_volume_e_liquidez_baixa():
    v = np.ones((200, 2)) * 1000.0
    v[150, 0] = 3500.0
    p = C.pico_de_volume(v)
    assert p[150, 0] and not p[150, 1] and p.sum() == 1
    assert C.liquidez_baixa(v, 2000)[100].all() and not C.liquidez_baixa(v, 500)[100].any()


def test_risco_sistemico_em_queda_correlacionada():
    T, K = 1500, 10
    rng = np.random.default_rng(5)
    comum = np.concatenate([rng.normal(0.001, 0.01, 1000), rng.normal(-0.004, 0.02, 500)])
    c = 100 * np.exp(np.cumsum(comum[:, None] + rng.normal(0, 0.002, (T, K)), axis=0))
    out = C.condicoes(c, np.ones_like(c) * 1e6)
    assert out["risco_sistemico"][1200:].mean() > 0.5
    assert not out["risco_sistemico"][:900].any()
    assert out["baixa"][1300:].mean() > 0.5 and out["alta"][600:900].mean() > 0.3


def test_perturbar_o_futuro_nao_muda_condicoes_passadas():
    c, v = _painel()
    k = 2000
    a = C.condicoes(c, v)
    rng = np.random.default_rng(9)
    c2, v2 = c.copy(), v.copy()
    c2[k + 1:] *= np.exp(rng.normal(0, 0.3, c2[k + 1:].shape)); v2[k + 1:] *= 5
    b = C.condicoes(c2, v2)
    for nome in a:
        x, y = a[nome][:k + 1], b[nome][:k + 1]
        assert np.array_equal(np.nan_to_num(x, nan=-9), np.nan_to_num(y, nan=-9)), nome
    pa, pb = C.pico_de_volume(v), C.pico_de_volume(v2)
    assert np.array_equal(pa[:k + 1], pb[:k + 1])
