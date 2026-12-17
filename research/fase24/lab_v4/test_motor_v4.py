import numpy as np

import motor_v4 as V
from motor_v4 import M

DIA = 86_400_000
T0 = 1514764800000            # 2018-01-01 (segunda-feira)


def painel(T=400, K=25, seed=0, preco_const=False, vol=3e8):
    rng = np.random.default_rng(seed)
    c = np.ones((T, K)) if preco_const else np.exp(np.cumsum(rng.normal(0.001, 0.03, (T, K)), axis=0))
    o = np.vstack([c[:1], c[:-1]]) * (1 if preco_const else 1 + rng.normal(0, 0.002, (T, K)))
    h, l = np.maximum(o, c) * 1.01, np.minimum(o, c) * 0.99
    vq = np.full((T, K), vol) * (1 + np.arange(K))[None, :]
    nomes = ["BTCUSDT"] + [f"A{k}USDT" for k in range(1, K)]
    return M.Painel(T0 + np.arange(T, dtype=np.int64) * DIA, o, h, l, c, vq, nomes)


def todos(cx):
    return {"A": V.sinal_A(cx, 30, 3), "B": V.sinal_B(cx, 50), "C": V.sinal_C(cx, -1.5), "D": V.sinal_D(cx, 20)}


def test_sem_olhar_o_futuro():
    p = painel(); cx = V.Contexto(p); S = todos(cx); corte = 300
    p2 = painel()
    for a in ("o", "h", "l", "c"):
        getattr(p2, a)[corte + 1:] *= np.linspace(0.3, 3, p2.c.shape[1])[None, :]
    p2.vq[corte + 1:] *= 0.01
    cx2 = V.Contexto(p2); S2 = todos(cx2)
    for k in S:
        assert np.allclose(S[k][:corte + 1], S2[k][:corte + 1]), k
    assert np.array_equal(cx.teto[:corte + 1], cx2.teto[:corte + 1])
    F, F2 = V.sinal_F(*S.values()), V.sinal_F(*S2.values())
    a = V.simular(cx, F, 120)["patrimonio"]; b = V.simular(cx2, F2, 120)["patrimonio"]
    assert np.allclose(a[120:corte + 1], b[120:corte + 1])       # decisão em corte executa em corte+1


def test_semanais_so_mudam_na_segunda():
    cx = V.Contexto(painel())
    for S in (V.sinal_A(cx, 30, 3), V.sinal_B(cx, 50)):
        muda = np.where(np.any(S[1:] != S[:-1], axis=1))[0] + 1
        assert len(muda) and cx.seg[muda].all()


def test_custo_zero_preco_constante_e_custo_de_ida_e_volta():
    p = painel(T=300, preco_const=True); cx = V.Contexto(p); cx.teto[:] = 1.0
    S = np.zeros(p.c.shape); S[150:200, 3] = 0.2
    sem = V.simular(cx, S, 100, usar_risco=False, custo=0.0)["patrimonio"]
    assert np.allclose(sem[100:], 1.0)
    r = V.simular(cx, S, 100, usar_risco=False)
    perda = 1 - r["patrimonio"][-1]
    liq = cx.liq[150, 3]
    imp = V.IMPACTO * np.sqrt(0.2 * V.CAPITAL_REF / (V.PARTICIPACAO * liq))
    esperado = 0.2 * (2 * V.TAXA + 2 * V.DESLIZ + 2 * imp)
    assert abs(perda - esperado) < 0.0002 and len(r["operacoes"]) == 1
    assert r["operacoes"][0][2] < 0


def test_limite_de_liquidez_nas_compras():
    p = painel(T=300, preco_const=True, vol=2.5e6); cx = V.Contexto(p); cx.teto[:] = 1.0
    S = np.zeros(p.c.shape); S[150:, 1] = 0.2
    r = V.simular(cx, S, 100, usar_risco=False, custo=0.0)
    lim = V.PARTICIPACAO * cx.liq[150, 1] / V.CAPITAL_REF
    assert np.isclose(r["exposicao"][151], min(0.2, lim), rtol=1e-6)


def test_atraso_de_um_dia():
    p = painel(T=300); cx = V.Contexto(p); cx.teto[:] = 1.0
    S = np.zeros(p.c.shape); S[150:, 2] = 0.2
    a = V.simular(cx, S, 100, usar_risco=False)["exposicao"]; b = V.simular(cx, S, 100, usar_risco=False, atraso=1)["exposicao"]
    assert a[151] > 0 and b[151] == 0 and b[152] > 0


def test_risco_nunca_passa_de_100_por_cento():
    p = painel(); cx = V.Contexto(p); cx.teto[:] = 1.0
    S = np.full(p.c.shape, 0.3)
    r = V.simular(cx, S, 120)
    assert np.nanmax(r["exposicao"]) <= 1.0 + 1e-9
