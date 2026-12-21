"""Investigação do EINSTEIN: ausência de vazamento (ponto-no-tempo), consistência com o motor e nulo determinístico. Só dados sintéticos."""
import importlib
import random
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in ("research/homologacao", "research/homologacao/campeonato", "research/homologacao/einstein"):
    sys.path.insert(0, str(ROOT / p))
N = importlib.import_module("nucleo")
inv = importlib.import_module("investigar")
motor = importlib.import_module("cp_motor")
from palacio.homologacao import nao_operar as NO  # noqa: E402

H = 3_600_000


def velas(n=900, semente=7, deriva=0.0004, vol=0.006):
    rng, p, out = random.Random(semente), 100.0, []
    for i in range(n):
        o = p
        p = o * (1 + deriva + rng.gauss(0, vol))
        out.append((1_735_689_600_000 + i * H, o, max(o, p) * 1.001, min(o, p) * 0.999, p, 10 + rng.random()))
    return out


def adulterar_futuro(v, a_partir):
    """Troca TODAS as velas depois de `a_partir` por valores absurdos."""
    return v[:a_partir] + [(x[0], 1e6, 2e6, 5e5, 1.5e6, 1e9) for x in v[a_partir:]]


def test_t_na_decisao_nao_depende_do_futuro():
    v = velas()
    cs = N.candles(v)
    cs_ruim = N.candles(adulterar_futuro(v, 500))
    for i in (320, 400, 499):
        assert N.t_em(cs, i) == N.t_em(cs_ruim, i)              # decisão em i só vê velas até i


def test_serie_truncada_igual_a_serie_completa():
    v = velas()
    completa = N.t_serie(v, 320, len(v) - 1)
    for corte in (450, 600):
        trunc = N.t_serie(v[:corte], 320, corte - 1)
        assert np.array_equal(trunc[320:corte], completa[320:corte])


def test_caracteristicas_da_entrada_so_usam_velas_anteriores():
    v = velas()
    ie = 500                                                      # a vela ie abre na entrada; features usam velas[:ie]
    a = NO.features_pit(v, ate=ie)
    b = NO.features_pit(adulterar_futuro(v, ie), ate=ie)
    assert a == b


def test_liquido_igual_ao_do_motor():
    v = [(1_735_689_600_000 + i * H, 100.0 + (i > 70) * 5, 200.0, 50.0, 100.0 + (i > 70) * 5, 1.0) for i in range(120)]
    n = len(v)
    e, s = np.zeros(n, bool), np.zeros(n, bool)
    e[60], s[80] = True, True
    z = motor.Sinal(np.zeros(n, bool), np.zeros(n, bool))
    (op,) = motor.simular({"A": v, "B": v}, {"A": motor.Sinal(e, s), "B": z}, 50, n - 1, False)["ops"]
    assert N.liquido(op["nocional"], v[op["i_ent"]][1], v[op["i_sai"]][1]) == pytest.approx(op["liquido"], rel=1e-9)


def test_regra_de_sinais_do_einstein():
    t = np.array([0.0, 2.0, 1.96, -1.0])
    e, s = N.sinais_de(t)
    assert list(e) == [False, True, False, False] and list(s) == [True, False, False, True]


def test_nulo_determinista_e_com_media_negativa_pelo_custo():
    v = {"BTCUSDT": velas(deriva=0.0), "ETHUSDT": velas(semente=9, deriva=0.0)}
    ops = [{"ativo": "BTCUSDT", "i_ent": 100, "i_sai": 110, "nocional": 500.0}, {"ativo": "ETHUSDT", "i_ent": 120, "i_sai": 140, "nocional": 500.0}]
    inv.SORTEIOS = 4000
    a = inv.nulo(v, ops, 200, 850, np.random.default_rng(1))
    b = inv.nulo(v, ops, 200, 850, np.random.default_rng(1))
    assert np.array_equal(a, b)
    assert a.mean() < 0.01                                        # sem deriva, o custo de 0,30% por operação puxa a média para baixo
    c = inv.nulo_bloco(v, ops, 200, 850, np.random.default_rng(1))
    assert len(c) == 4000 and np.isfinite(c).all()
