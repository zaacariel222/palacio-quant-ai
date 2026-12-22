"""M9 missão 6: laboratório de fontes (metodologia sem vazamento; dados sintéticos; nenhum dado real no git)."""
import json
import random
from pathlib import Path

import numpy as np
import pytest

from palacio.evolucao import ev_fontes as F

H = F.H
RAIZ = Path(__file__).resolve().parents[1]
T0 = 1_740_787_200_000


def _mundo(n_dias=500, efeito=0.0, semente=3):
    """Mercado sintético; funding = ruído, e (se efeito>0) |z| alto antecede quedas."""
    rng = random.Random(semente)
    funding, velas, p = [], [], 100.0
    estresse = {}
    for k in range(n_dias * 3):
        t = T0 + k * 8 * H
        f = rng.gauss(0, 1e-4)
        funding.append((t, f))
        estresse[t] = abs(f) > 1.5e-4
    t = T0 - 40 * H
    while t < T0 + n_dias * 24 * H + 30 * H:
        t8 = (t // (8 * H)) * 8 * H
        antes = max((x for x in estresse if x <= t and x > t - 24 * H and estresse[x]), default=None)
        mu = -0.004 * efeito if antes is not None else 0.0
        r = mu + rng.gauss(0, 0.004)
        o, c = p, p * (1 + r)
        velas.append((t, o, max(o, c) * 1.001, min(o, c) * 0.999, c))
        p = c
        t += H
    return funding, velas


def test_features_nao_enxergam_o_futuro():
    funding, velas = _mundo(200)
    t = T0 + 120 * 24 * H
    ate_t = [v for v in velas if v[0] < t]
    f1 = F.features_em(t, funding, ate_t)
    alteradas = [v if v[0] < t else (v[0], 1e9, 1e9, 1e-9, 1e9) for v in velas]
    funding2 = [(a, b if a <= t else 9.0) for a, b in funding]
    assert F.features_em(t, funding2, [v for v in alteradas if v[0] < t]) == f1       # mexer no futuro não muda a feature
    with pytest.raises(F.VazamentoError):
        F.features_em(t, funding, ate_t + [velas[len(ate_t)]])                         # vela com abertura >= t é recusada


def test_corte_duro_de_dezembro_2026():
    regs = [{"t": F.CORTE_MS - 1}, {"t": F.CORTE_MS}, {"t": F.CORTE_MS + 5}]
    assert [r["t"] for r in F.cortar(regs)] == [F.CORTE_MS - 1]


def test_auc_valores_conhecidos():
    assert F.auc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == 1.0
    assert F.auc([0, 1, 0, 1], [0.5, 0.5, 0.5, 0.5]) == 0.5
    assert F.auc([1, 1, 0, 0], [0.1, 0.2, 0.8, 0.9]) == 0.0


def test_sem_efeito_real_nao_declara_melhora():
    funding, velas = _mundo(700, efeito=0.0)
    r = F.avaliar(F.montar(funding, velas), reps=300)
    assert r["estado"] == "ok" and all(h["veredito"] == "MELHORA_NAO_DEMONSTRADA" for h in r["hipoteses"].values())


def test_com_efeito_plantado_o_laboratorio_detecta():
    funding, velas = _mundo(700, efeito=3.0)
    r = F.avaliar(F.montar(funding, velas), reps=300)
    assert r["hipoteses"]["abs_z"]["dif"] > 0 and r["hipoteses"]["abs_z"]["veredito"].startswith("MELHORA_NO_TESTE")


def test_resultado_real_commitado_e_apenas_agregado():
    j = json.loads((RAIZ / "research/m9/fontes/RESULTADO_FUNDING.json").read_text(encoding="utf-8"))
    assert j["rotulo"].startswith("EXPLORATÓRIO") and "linhas" not in j
    assert all("veredito" in h for h in j["hipoteses"].values())
    assert j["qualidade"]["ultimo"] < F.CORTE_MS
