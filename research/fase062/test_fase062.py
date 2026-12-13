"""Testes da Fase 06.2: alinhamento temporal das fontes, qualidade dos dados, PSI, ausência de promoção."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "fase061"))
sys.path.insert(0, str(HERE.parent / "fase06"))
import lab  # noqa: E402
import pesquisa_continua as PC  # noqa: E402
from memory import Memory  # noqa: E402

DAY = 86_400_000


def bars(n=100, gap_at=None):
    t = np.arange(n, dtype=np.int64) * 3_600_000
    if gap_at:
        t[gap_at:] += 3_600_000
    c = np.linspace(100, 110, n)
    return lab.Bars("X", "1h", t, c, c * 1.01, c * 0.99, c, np.ones(n), np.ones(n) * 100)


def test_qualidade_detecta_lacuna_nova():
    a, b = PC.data_quality(bars()), PC.data_quality(bars(gap_at=50))
    assert a["lacunas"] == 0 and b["lacunas"] == 1
    assert PC.quality_changes(a, b) == ["lacunas: 0 → 1"]


def test_psi_zero_sem_deriva_e_alto_com_deriva():
    rng = np.random.default_rng(0)
    ref = rng.normal(size=2000)
    assert PC.psi(ref, rng.normal(size=500)) < 0.05
    assert PC.psi(ref, rng.normal(loc=2, size=500)) > 0.25


def test_redundancia():
    x = np.arange(100.0)
    X = np.column_stack([x, x * 2 + 1, np.sin(x)])
    r = PC.redundancy(X, ["a", "b", "c"])
    assert [(p["a"], p["b"]) for p in r] == [("a", "b")]


def test_promocao_continua_proibida(tmp_path):
    m = Memory(tmp_path / "m.sqlite")
    with pytest.raises(PermissionError):
        m.promote("qualquer")
    m.close()


def test_fontes_respeitam_defasagem():
    pytest.importorskip("sklearn")
    import ml_lab
    t = np.array([0, 1, 2, 3]) * DAY
    pairs = [(0, 10.0), (DAY, 11.0), (2 * DAY, 12.0), (3 * DAY, 13.0)]
    # defasagem de 1 dia: a decisão do dia d só vê o valor de d−1
    assert list(ml_lab._series_by_day(t, pairs, 1)[1:]) == [10.0, 11.0, 12.0]
    assert np.isnan(ml_lab._series_by_day(t, pairs, 1)[0])
