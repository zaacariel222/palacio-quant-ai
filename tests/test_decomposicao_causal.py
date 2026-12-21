"""Decomposição causal: saídas alternativas sem olhar o futuro, teto oráculo rotulado, estatística determinística e calibrada. Só dados sintéticos."""
import importlib
import math
import random
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in ("research/homologacao/causal", "research/homologacao"):
    sys.path.insert(0, str(ROOT / p))
X = importlib.import_module("exits")
E = importlib.import_module("estat")
H = 3_600_000


def velas(n=1500, semente=3, deriva=0.0, vol=0.006):
    rng, p, out = random.Random(semente), 100.0, []
    for i in range(n):
        o = p
        p = o * (1 + deriva + rng.gauss(0, vol))
        out.append((1_735_689_600_000 + i * H, o, max(o, p) * 1.001, min(o, p) * 0.999, p, 1.0))
    return out


def test_tempo_fixo_e_limite_do_fim():
    v = velas(100)
    assert X.idx_tempo_fixo(v, 10, 24) == 34 and X.idx_tempo_fixo(v, 90, 24) == 99


def test_saidas_nao_olham_o_futuro():
    v = velas()
    for f in (X.idx_trailing, X.idx_stop_alvo):
        for i in (100, 400, 800):
            j = f(v, i)
            ruim = v[: j] + [(x[0], 9e9, 9e9, 1e-9, 1e-9, 1.0) for x in v[j:]]       # adultera TUDO a partir da abertura de execução
            assert f(ruim, i) == j                                                     # decisão tomada com velas até j-1


def test_stop_e_alvo_executam_na_abertura_seguinte():
    v = [(1_735_689_600_000 + i * H, 100.0, 100.0, 100.0, 100.0, 1.0) for i in range(60)]
    v[10:] = [(x[0], 96.0, 96.0, 96.0, 96.0, 1.0) for x in v[10:]]
    assert X.idx_stop_alvo(v, 5) == 11                                                 # fechamento de 10 = 96 (-4%): decide em 10, executa na abertura de 11


def test_oraculo_e_teto_e_usa_o_futuro():
    v = velas()
    for i in (50, 300, 900):
        liq = {k: X.liquido(X.NOCIONAL, v[i][1], v[f(v, i, i + 5)][1]) for k, f in X.REGRAS.items()}
        assert liq["ORACULO_TETO_TEORICO"] >= max(liq.values()) - 1e-9
    assert "ORACULO_TETO_TEORICO" in X.REGRAS and not any("ORACULO" in k for k in ("S1_fixo_24h", "S2_fixo_72h"))


def test_liquido_precos_iguais_custa_dois_lados():
    assert X.liquido(500.0, 100.0, 100.0) == pytest.approx(-2 * 0.0015 * 500.0, rel=1e-6)


def test_bootstrap_determinista_e_nan_com_poucos_blocos():
    x = np.random.default_rng(1).normal(0, 1, 400)
    t = 1_735_689_600_000 + np.arange(400) * H * 5
    a = E.ic_media(x, t, np.random.default_rng(9))
    assert a == E.ic_media(x, t, np.random.default_rng(9)) and a[0] < float(x.mean()) < a[1]
    pouco = E.ic_media(x[:20], t[:20], np.random.default_rng(9))
    assert all(math.isnan(z) for z in pouco)


def test_nulo_calibrado_entradas_aleatorias_nao_sao_significativas():
    v = velas(3000, deriva=0.0002)
    ab = {"A": np.array([x[1] for x in v])}
    rng = np.random.default_rng(5)
    falsos = 0
    for k in range(20):
        idx = rng.integers(100, 2800, 300)
        ent = [("A", int(i), v[int(i)][0]) for i in idx]
        e = E.entrada_vs_nulo(ab, ent, 12, 100, 2900, np.random.default_rng(k), B=1000)
        falsos += bool(e["ic95_dif_pp"][0] > 0 or e["ic95_dif_pp"][1] < 0)
    assert falsos <= 4                                         # nível nominal 5% de cada lado, com folga para 20 repetições


def test_sinal_permutacao_detecta_deriva_forte_e_nao_ruido():
    t = 1_735_689_600_000 + np.arange(400) * H * 5
    rng = np.random.default_rng(2)
    assert E.p_sinal_permutacao(rng.normal(1.0, 1, 400), t, np.random.default_rng(3)) < 0.01
    assert E.p_sinal_permutacao(rng.normal(0.0, 1, 400), t, np.random.default_rng(3)) > 0.05
