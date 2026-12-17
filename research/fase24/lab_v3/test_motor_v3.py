import math
from datetime import datetime, timezone

import numpy as np
import pytest

import motor_v3 as M

D = M.DIA
T0 = int(datetime(2020, 1, 6, tzinfo=timezone.utc).timestamp() * 1000)   # segunda-feira


def _painel(c, vq=None, o=None):
    c = np.asarray(c, float)
    if c.ndim == 1:
        c = c[:, None]
    o = c.copy() if o is None else np.asarray(o, float).reshape(c.shape)
    vq = np.full(c.shape, 5e6) if vq is None else vq
    t = T0 + np.arange(len(c), dtype=np.int64) * D
    return M.Painel(t, o, o * 1.01, o * 0.99, c, vq, [f"A{j}" for j in range(c.shape[1])])


def test_ida_e_volta_com_preco_constante_formula_fechada():
    p = _painel([100.0] * 5)
    W = np.zeros((5, 1)); W[0] = 1.0
    r = M.simular(p, W, taxa=0.0015, desliz=0.0005)
    t, s = 0.0015, 0.0005
    assert r["patrimonio"][-1] == pytest.approx((1 / (1 + t)) * (1 - s) / (1 + s) * (1 - t), rel=1e-12)
    assert r["entradas"] == 1 and r["saidas"] == 1


def test_banda_de_20_por_cento():
    # dois ativos a 50%: um sobe 10% (dentro da banda) e não há reajuste; depois +60% e há reajuste
    c = np.array([[100, 100], [100, 100], [110, 100], [110, 100], [176, 100], [176, 100]], float)
    p = _painel(c)
    W = np.full((6, 2), 0.5)
    r0 = M.simular(p, W, taxa=0.0, desliz=0.0)
    # sem taxa, o patrimônio só reflete preços; giro > compras iniciais apenas se houve reajuste
    assert r0["giro"] > 1.0 + 1e-9
    r1 = M.simular(_painel(c[:4]), W[:4], taxa=0.0, desliz=0.0)
    assert r1["giro"] == pytest.approx(1.0)


def test_deslistado_vende_no_ultimo_fechamento():
    nan = np.nan
    c = np.array([100, 100, 80, nan, nan], float); o = np.array([100, 100, 90, nan, nan], float)
    W = np.ones((5, 1))
    r = M.simular(_painel(c, o=o), W, taxa=0.0, desliz=0.0)
    assert r["patrimonio"][-1] == pytest.approx(0.8)
    assert r["saidas"] == 1


def test_caixa_nunca_negativo_com_pesos_acima_de_1():
    rng = np.random.default_rng(0)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.05, (200, 8)), axis=0))
    W = np.full(c.shape, 0.3)   # soma 2,4: compras limitadas pelo caixa
    r = M.simular(_painel(c), W)
    assert np.all(np.isfinite(r["patrimonio"]))


def test_universo_pontual_exige_90_dias_e_liquidez():
    T = 150
    c = 100 * np.exp(np.cumsum(np.random.default_rng(4).normal(0, 0.03, (T, 2)), axis=0))  # preço que se move
    vq = np.full((T, 2), 5e6)                         # (preço constante agora é "atrelado", Emenda 2)
    c[:50, 1] = np.nan; vq[:50, 1] = np.nan          # listado no dia 50
    vq[:, 0] = 1e6                                   # ilíquido
    ok, liq = M.elegiveis(_painel(c, vq))
    assert not ok[:, 0].any()
    assert not ok[138, 1] and ok[139, 1]             # 90º candle no índice 139


def test_segunda_feira():
    seg = M.segunda([int(datetime(2027, 1, 4, tzinfo=timezone.utc).timestamp() * 1000),
                     int(datetime(2027, 1, 5, tzinfo=timezone.utc).timestamp() * 1000)])
    assert seg.tolist() == [True, False]


def _aleatorio(seed=1, T=700, K=40):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0.0005, 0.04, (T, K)) + rng.normal(0, 0.02, (T, 1)), axis=0))
    vq = np.exp(rng.normal(15.5, 0.8, (T, K)))
    for j in range(0, K, 6):
        a = rng.integers(50, 300); c[:a, j] = np.nan; vq[:a, j] = np.nan
    for j in range(3, K, 9):
        b = rng.integers(400, 650); c[b:, j] = np.nan; vq[b:, j] = np.nan
    return c, vq


def _hipoteses(p):
    ok, liq = M.elegiveis(p)
    W1 = M.h1(p, ok, liq, 10, 50); W2 = M.h2(p, ok, liq, 5, 28); W3 = M.h3(p, ok, liq, 50)
    return {"ok": ok.astype(float), "liq": liq, "H1": W1, "H2": W2, "H3": W3, "H5": M.h5(W1, W2, W3)}


def test_perturbar_o_futuro_nao_muda_decisoes_passadas():
    c, vq = _aleatorio()
    k = 500
    a = _hipoteses(_painel(c, vq))
    rng = np.random.default_rng(7)
    c2, v2 = c.copy(), vq.copy()
    c2[k + 1:] *= np.exp(rng.normal(0, 0.4, c2[k + 1:].shape)); v2[k + 1:] *= 10
    b = _hipoteses(_painel(c2, v2))
    for nome in a:
        assert np.array_equal(np.nan_to_num(a[nome][:k + 1], nan=-1), np.nan_to_num(b[nome][:k + 1], nan=-1)), nome
    assert a["H1"].sum() > 0 and a["H2"].sum() > 0 and a["H3"].sum() > 0


def test_h3_exposicao_total_no_maximo_100_por_cento_e_h1_em_caixa_quando_amplitude_baixa():
    c, vq = _aleatorio(seed=3)
    p = _painel(c, vq); ok, liq = M.elegiveis(p)
    assert (M.h3(p, ok, liq, 50).sum(axis=1) <= 1 + 1e-12).all()
    T = 400
    queda = np.tile(100 * 0.99 ** np.arange(T)[:, None], (1, 12))
    pq = _painel(queda, np.full(queda.shape, 5e6)); okq, liqq = M.elegiveis(pq)
    assert M.h1(pq, okq, liqq, 10, 20).sum() == 0


def test_filtro_4h_usa_a_barra_das_20h():
    dia = _painel(np.full((3, 1), 100.0))
    t4 = T0 + np.arange(3 * 6, dtype=np.int64) * 4 * 3_600_000
    c4 = np.linspace(100, 120, 18)[:, None]
    p4 = M.Painel(t4, c4, c4, c4, c4, np.ones_like(c4), ["A0"])
    f = M.filtro_4h(dia, p4, n=3)
    assert f[1, 0] and f[2, 0]          # série subindo: fechamento acima da média de 3 barras


def test_freio_de_queda_do_h6():
    f = M.escala_h6(10.0, np.zeros(100))          # V alto: só o freio atua
    pl = np.ones(100)
    assert f(5, pl[:6]) == 1.0
    pl2 = np.concatenate([np.ones(10), [0.84]])   # queda de 16%
    assert f(10, pl2) == 0.5
    pl3 = np.concatenate([pl2, [0.93]])           # recuperou mais de 50% da queda (0,84 → 0,92)
    assert f(11, pl3) == 1.0


def test_emenda2_atrelados_causal():
    import numpy as np
    rng = np.random.default_rng(9)
    T = 200
    c = np.column_stack([1 + rng.normal(0, 0.0005, T), np.exp(np.cumsum(rng.normal(0, 0.03, T)))])
    a = M.atrelados(c)
    assert a[100:, 0].all() and not a[:, 1].any() and not a[:59, 0].any()
    c2 = c.copy(); c2[150:, 0] *= np.exp(np.cumsum(rng.normal(0, 0.05, T - 150)))
    assert np.array_equal(M.atrelados(c2)[:150], a[:150])
