"""Fase 24-F: casos sintéticos com resultado matematicamente conhecido, comparação com o motor_v2
e teste de perturbação do futuro (look-ahead) para todas as famílias do Lab V2."""
import sys
from pathlib import Path

import numpy as np
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI)); sys.path.insert(0, str(AQUI.parent / "lab_v2"))
import motor_ref as R  # noqa: E402
import motor_v2 as V  # noqa: E402

T_ = 0.0015


def _um_ativo(precos, desejo):
    p = np.asarray(precos, float)[:, None]
    return p, p.copy(), np.asarray(desejo, float)[:, None]


# ---------- 1. resultados conhecidos ----------
def test_preco_constante_entrada_e_saida_custa_exatamente_duas_taxas():
    o, c, d = _um_ativo([100] * 6, [1, 1, 0, 0, 0, 0])
    r = R.simular(o, c, d, taxa=T_)
    assert r.patrimonio[-1] == pytest.approx(1 - 0.2 * T_, abs=1e-15)
    assert len(r.operacoes) == 1 and r.operacoes[0].retorno == pytest.approx((1 - T_) / (1 + T_) - 1, abs=1e-15)
    assert r.taxas_pagas == pytest.approx(0.2 * T_, abs=1e-15)


def test_deslizamento_formula_fechada():
    s = 0.001
    o, c, d = _um_ativo([100] * 6, [1, 1, 0, 0, 0, 0])
    r = R.simular(o, c, d, taxa=T_, desliz=s)
    esperado = 0.9 - 0.1 * T_ + 0.1 * (1 - s) / (1 + s) * (1 - T_)
    assert r.patrimonio[-1] == pytest.approx(esperado, abs=1e-14)


@pytest.mark.parametrize("g,N", [(0.01, 50), (-0.01, 50), (0.05, 30)])
def test_crescimento_geometrico_unidades_vs_pesos(g, N):
    """Entra na abertura 1 e sai na abertura 1+N: unidades → 0,9 + 0,1(1+g)^N; pesos sem taxa → (1+0,1g)^N."""
    preco = [100 * (1 + g) ** i for i in range(N + 3)]
    d = [1] * N + [0, 0, 0]          # decide no fechamento 0..N-1 → mantém da abertura 1 à abertura N+1 (N passos)
    o, c, dd = _um_ativo(preco, d)
    u = R.simular(o, c, dd, taxa=0.0, modo="unidades")
    w = R.simular(o, c, dd, taxa=0.0, modo="pesos", taxa_no_reajuste=False)
    assert u.patrimonio[-1] == pytest.approx(0.9 + 0.1 * (1 + g) ** N, rel=1e-12)
    assert w.patrimonio[-1] == pytest.approx((1 + 0.1 * g) ** N, rel=1e-12)


def test_sem_look_ahead_salto_entre_fechamento_e_abertura_nao_e_capturado():
    # sinal no fechamento 2; o salto de +50% acontece antes da abertura 3 → não pode virar lucro
    c = np.array([100, 100, 100, 150, 150, 150, 150], float)[:, None]
    o = np.array([100, 100, 100, 150, 150, 150, 150], float)[:, None]
    d = np.array([0, 0, 1, 1, 1, 0, 0], float)[:, None]
    r = R.simular(o, c, d, taxa=0.0)
    assert r.patrimonio[-1] == pytest.approx(1.0, abs=1e-15)


def test_deslistado_sai_no_ultimo_fechamento():
    nan = np.nan
    o = np.array([100, 100, 110, 120, nan, nan], float)[:, None]
    c = np.array([100, 105, 115, 90, nan, nan], float)[:, None]
    d = np.array([1, 1, 1, 1, 0, 0], float)[:, None]
    r = R.simular(o, c, d, taxa=0.0)
    # entra na abertura 1 a 100; último fechamento 90 → posição −10% → patrimônio 0,99
    assert r.patrimonio[-1] == pytest.approx(0.99, abs=1e-14)
    assert r.operacoes[0].motivo_saida.startswith("sem preço")


def test_limite_de_10_vagas_escolhe_maior_retorno_20():
    T, K = 30, 15
    c = np.ones((T, K)) * 100
    for j in range(K):
        c[:, j] = 100 * (1 + 0.001 * (j + 1)) ** np.arange(T)
    d = np.zeros((T, K)); d[25:] = 1
    r = R.simular(c.copy(), c, d, taxa=0.0)
    assert r.n_posicoes.max() == 10
    escolhidos = sorted(op.ativo for op in r.operacoes)
    assert escolhidos == list(range(5, 15))


def test_identidade_contabil_patrimonio_final_igual_soma_das_operacoes():
    rng = np.random.default_rng(1)
    T, K = 400, 25
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.03, (T, K)), axis=0))
    o = np.vstack([c[:1], c[:-1]]) * np.exp(rng.normal(0, 0.003, (T, K)))
    d = (rng.random((T, K)) < 0.3).astype(float)
    d[-2:] = 0
    r = R.simular(o, c, d, taxa=T_, desliz=0.0005)
    resultado_ops = sum(op.recebido_saida - op.custo_entrada for op in r.operacoes)
    assert r.patrimonio[-1] == pytest.approx(1 + resultado_ops, abs=1e-10)
    assert all(np.isfinite(r.patrimonio))


# ---------- 2. comparação com o motor_v2 ----------
def _painel_aleatorio(seed=7, T=1500, K=30, listar=True):
    rng = np.random.default_rng(seed)
    lr = rng.normal(0.0002, 0.02, (T, K))
    c = 100 * np.exp(np.cumsum(lr, axis=0))
    o = np.vstack([c[:1], c[:-1]]) * np.exp(rng.normal(0, 0.002, (T, K)))
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.01, (T, K))))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.01, (T, K))))
    if listar:  # listagens tardias e deslistagens
        for j in range(0, K, 5):
            a = rng.integers(100, 600); o[:a, j] = h[:a, j] = l[:a, j] = c[:a, j] = np.nan
        for j in range(2, K, 7):
            b = rng.integers(900, 1400); o[b:, j] = h[b:, j] = l[b:, j] = c[b:, j] = np.nan
    t = np.arange(T, dtype=np.int64) * V.PASSO
    return V.Painel(t, o, h, l, c, [f"A{j}" for j in range(K)])


def test_sinais_reescritos_iguais_aos_do_motor_v2():
    p = _painel_aleatorio()
    for n in (20, 55, 120):
        assert np.array_equal(R.sinal_donchian(p.h, p.l, p.c, n), V.donchian(p, n)), n
    for L in (42, 168):
        assert np.array_equal(R.sinal_momentum(p.c, L), V.momentum(p, L)), L


@pytest.mark.parametrize("familia,par", [("donchian", 55), ("momentum", 42), ("reversao", 2.0), ("rompimento_vol", 1.0)])
def test_motor_v2_reproduzido_pelo_motor_de_referencia_no_modo_pesos(familia, par):
    p = _painel_aleatorio(listar=False)
    d = getattr(V, familia)(p, par)
    g, w, ops = V.carteira(p, d, T_, 300)
    eq_v2 = np.prod(1 + g)
    r = R.simular(p.o, p.c, d, inicio=300, taxa=T_, modo="pesos", taxa_no_reajuste=False)
    # o motor_v2 marca de abertura a abertura e o de referência no fechamento; diferenças só de 2ª ordem
    assert np.log(r.patrimonio[-1]) == pytest.approx(np.log(eq_v2), abs=0.02)


def test_operacoes_do_motor_v2_batem_com_o_livro_da_referencia_no_modo_unidades():
    p = _painel_aleatorio(listar=False)
    d = V.donchian(p, 55)
    _, _, ops_v2 = V.carteira(p, d, T_, 300)
    r = R.simular(p.o, p.c, d, inicio=300, taxa=T_)
    ops_ref = [op.retorno for op in r.operacoes]
    assert len(ops_ref) == len(ops_v2)
    assert np.mean(ops_ref) == pytest.approx(np.mean(ops_v2), abs=0.002)


# ---------- 3. perturbação do futuro: nenhuma família pode olhar adiante ----------
@pytest.mark.parametrize("cfg", [("donchian", 55), ("reversao", 1.5), ("rompimento_vol", 0.5), ("momentum", 168),
                                 ("donchian", 120, 300), ("rompimento_vol", 0.5, 300)])
def test_perturbar_o_futuro_nao_muda_decisoes_passadas(cfg):
    p = _painel_aleatorio(seed=11)
    k = 1000

    def desejo(pp):
        d = getattr(V, cfg[0])(pp, cfg[1])
        return V.regime(pp, d, cfg[2]) if len(cfg) > 2 else d

    d0 = desejo(p)
    rng = np.random.default_rng(99)
    q = V.Painel(p.t, *(x.copy() for x in (p.o, p.h, p.l, p.c)), p.nomes)
    for x in (q.o, q.h, q.l, q.c):
        x[k + 1:] *= np.exp(rng.normal(0, 0.2, x[k + 1:].shape))
    d1 = desejo(q)
    assert np.array_equal(d0[:k + 1], d1[:k + 1])
    assert not np.array_equal(d0[k + 1:], d1[k + 1:])  # o futuro mudou de fato
