"""Fase 22 — testes da mecânica com séries ARTIFICIAIS (só verificam o código; não são evidência de nada)."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import avaliacao as av  # noqa: E402
import universo as un  # noqa: E402

DIA = un.DIA_MS


def test_regras_do_universo():
    assert un.base_elegivel("LINK", "USDT")
    assert not un.base_elegivel("BTC", "USDT")            # já examinado
    assert not un.base_elegivel("LINK", "BTC")            # cotação errada
    assert not un.base_elegivel("FDUSD", "USDT")          # stablecoin
    assert not un.base_elegivel("ETHUP", "USDT")          # alavancado


def test_serie_curta_ou_com_faltas_e_excluida():
    ok = [[i * DIA, 1, 1, 1, "1.0", 1] for i in range(1200)]
    assert un.serie_elegivel(ok)[0]
    assert not un.serie_elegivel(ok[:1000])[0]
    buracos = [l for i, l in enumerate(ok) if i % 50]     # 2% faltando
    assert not un.serie_elegivel(buracos)[0]
    assert not un.serie_elegivel(ok[:-1] + [[1200 * DIA, 1, 1, 1, "0", 1]])[0]


def test_vizinhos_do_pre_registro():
    assert sorted(av.vizinhos(10, 40)) == sorted([(8, 32), (8, 40), (8, 48), (10, 32), (10, 48),
                                                  (12, 32), (12, 40), (12, 48)])
    assert all(a < b for a, b in av.vizinhos(8, 24))


def _painel(semente=1, n_ativos=12, dias=1500, comum=True):
    rng = np.random.default_rng(semente)
    inicio = av.INICIO - 200
    ativos = {}
    fator = rng.normal(0, 0.02, dias)
    for i in range(n_ativos):
        f = inicio if comum else inicio + int(rng.integers(0, 300))
        n = dias - (f - inicio)
        r = 0.5 * fator[-n:] + rng.normal(0, 0.02, n)
        ativos[f"A{i}USDT"] = (f, 100 * np.exp(np.cumsum(r)))
    return av.Painel(ativos)


def test_sem_olhar_o_futuro():
    p = _painel()
    base = p.carteira(av.sma(10, 30))
    corte = 700
    alterado = {n: (f, c.copy()) for n, (f, c) in p.ativos.items()}
    for n, (f, c) in alterado.items():
        c[p.d0 - f + corte:] *= 3.0                          # muda só o futuro depois do corte
    novo = av.Painel(alterado).carteira(av.sma(10, 30))
    assert np.allclose(base[:corte - 1], novo[:corte - 1])


def test_permutacao_igual_para_ativos_com_a_mesma_cobertura():
    p = _painel()
    chaves = np.random.default_rng(5).random(p.d1 + 5)
    perm = p.permutado(chaves)
    a, b = "A0USDT", "A1USDT"
    def ret(c):
        return c[1:] / c[:-1]
    m = slice(p.d0 - p.ativos[a][0] - 1, None)
    orig = np.corrcoef(ret(p.ativos[a][1])[m], ret(p.ativos[b][1])[m])[0, 1]
    novo = np.corrcoef(ret(perm[a])[m], ret(perm[b])[m])[0, 1]
    assert novo == pytest.approx(orig, abs=1e-12)           # correlação entre ativos preservada
    assert not np.allclose(ret(perm[a])[m], ret(p.ativos[a][1])[m])   # mas a ordem mudou


def test_sharpe_deflacionado_cresce_com_a_media_e_pune_ruido():
    rng = np.random.default_rng(3)
    ruido = rng.normal(0, 0.02, 2000)
    assert av.sharpe_deflacionado(ruido) < 0.95
    assert av.sharpe_deflacionado(ruido + 0.004) > av.sharpe_deflacionado(ruido + 0.001)


def test_ruido_puro_nao_aprova_nada():
    res = av.avaliar(_painel(semente=7, comum=False), n_perm=40, n_boot=60)
    assert res["decisao"]["resultado"] == "WAIT"
    assert set(res["estrategias"]) == set(av.CANDIDATAS) | set(av.CONTROLES)
    for e in res["estrategias"].values():
        assert 0 < e["p_t1"] <= 1 and 0 < e["p_t2"] <= 1
