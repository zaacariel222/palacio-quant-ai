"""TREND V3 (24-X): só dados sintéticos."""
import math
import random
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from palacio.aprimoramento import trend_v3 as T
from palacio.orchestrator.analysts import trend
from palacio.schemas import Action

DIA = 86_400_000
T0 = int(datetime(2020, 1, 6, tzinfo=timezone.utc).timestamp() * 1000)  # segunda-feira


def serie(n=500, semente=1, deriva=0.0, sigma=0.03):
    rng = random.Random(semente)
    precos, p = [], 100.0
    for _ in range(n):
        p *= math.exp(rng.gauss(deriva, sigma))
        precos.append(p)
    return [T0 + i * DIA for i in range(n)], precos


def usa_futuro(estrategia, tempos, precos, cortes):
    """True se alterar o que vem depois de um corte muda alguma decisão até o corte."""
    base = estrategia(tempos, precos)
    for c in cortes:
        for fator in (0.2, 5.0):
            alterados = precos[:c + 1] + [p * fator for p in precos[c + 1:]]
            if estrategia(tempos, alterados)[:c + 1] != base[:c + 1]:
                return True
    return False


@pytest.mark.parametrize("nome", T.ESTRATEGIAS)
def test_causalidade(nome):
    tempos, precos = serie()
    assert not usa_futuro(lambda t, p: T.exposicoes(nome, t, p), tempos, precos, range(30, 499, 7))


def test_teste_de_causalidade_consegue_falhar():
    tempos, precos = serie()

    def vazada(t, p):  # decide com o fechamento seguinte
        return [1.0 if p[min(i + 1, len(p) - 1)] > p[i] else 0.0 for i in range(len(p))]

    assert usa_futuro(vazada, tempos, precos, range(30, 499, 7))


@pytest.mark.parametrize("nome", ["T1", "T2", "T3"])
def test_revisao_so_no_domingo(nome):
    tempos, precos = serie(semente=3)
    w = T.exposicoes(nome, tempos, precos)
    dias = {datetime.fromtimestamp(tempos[i] / 1000, timezone.utc).weekday()
            for i in range(1, len(w)) if w[i] != w[i - 1]}
    assert dias == {6}


def test_regras_t1_t2_t3():
    tempos, precos = serie(semente=4, deriva=0.002)
    t1, t2, t3 = (T.exposicoes(n, tempos, precos) for n in ("T1", "T2", "T3"))
    domingos = [i for i in range(len(tempos)) if i % 7 == 6]
    anterior = 0.0
    for i in domingos:
        if i >= 90:
            assert t1[i] == (1.0 if precos[i] > precos[i - 90] else 0.0)
            assert (t2[i] > 0) == (t1[i] > 0)
            if anterior > 0 and t2[i] > 0 and t2[i] != anterior:
                assert abs(t2[i] - anterior) >= 0.10
            anterior = t2[i]
        if i >= 199:
            assert t3[i] == (1.0 if precos[i] > sum(precos[i - 199:i + 1]) / 200 else 0.0)
        else:
            assert t3[i] == 0.0
    assert all(0.0 <= x <= 1.0 for x in t2)
    assert any(0.0 < x < 1.0 for x in t2)


def test_v1_igual_ao_trend_de_producao():
    tempos, precos = serie(n=200, semente=5)
    w = T.exposicoes("V1", tempos, precos)
    for i in range(29, 200):
        velas = [SimpleNamespace(close=p, high=p * 1.01, low=p * 0.99) for p in precos[:i + 1]]
        ctx = SimpleNamespace(candles=velas, source="sintético", now=datetime.now(timezone.utc))
        sinal = trend(ctx).signal
        if sinal is not Action.WAIT:
            assert w[i] == (1.0 if sinal is Action.BUY else 0.0)


def test_execucao_na_abertura_e_custos():
    r = T.simular([100.0, 110.0, 120.0], [105.0, 115.0, 130.0], [1.0, 1.0, 0.0], custo=0.001)
    unidades = 1 / 1.001 / 100
    assert r["curva"][0] == pytest.approx(unidades * 105)
    assert r["curva"][-1] == pytest.approx(unidades * 120 * 0.999)  # sai na abertura do 3o dia
    assert r["custos"] == pytest.approx(unidades * (100 + 120) * 0.001)
    assert r["trocas"] == 2


def test_zera_no_fim_e_peso_fracionario():
    r = T.simular([100.0], [100.0], [0.5], custo=0.001)
    assert r["exposicao"] == pytest.approx(0.5)
    assert r["curva"][-1] == pytest.approx(1 - r["custos"])
    assert r["giro"] == pytest.approx(1.0, rel=0.01)
    with pytest.raises(ValueError):
        T.simular([1.0], [1.0], [1.5])


def test_caixa_e_metricas():
    r = T.simular([1.0, 2.0], [2.0, 1.0], [0.0, 0.0])
    assert r["curva"] == [1.0, 1.0] and r["custos"] == 0
    m = T.metricas([1.2, 0.9, 1.1])
    assert m["liquido"] == pytest.approx(0.1)
    assert m["queda_maxima"] == pytest.approx(-0.25)
