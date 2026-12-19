"""24-W: TREND V2 com séries sintéticas (sem dados reais)."""
import random

import pytest

from palacio.aprimoramento import centro as C
from palacio.aprimoramento import trend_v2 as T
from palacio.data.binance import Candle

CONFIGS = [T.ESCOLHIDA, ("adx", {"minimo": 25}), ("separacao", {"k": 1.5, "m": 3})]


def serie(n: int, deriva: float = 0.0, sigma: float = 0.01, semente: int = 1) -> list[Candle]:
    r, p, out = random.Random(semente), 100.0, []
    for i in range(n):
        o, p = p, p * (1 + deriva + r.gauss(0, sigma))
        out.append(Candle(open_time=i * 3_600_000, open=o, high=max(o, p) * 1.002, low=min(o, p) * 0.998, close=p, volume=1000.0))
    return out


def vaivem(n: int) -> list[Candle]:
    return [Candle(open_time=i * 3_600_000, open=100, high=102, low=98, close=101 if i % 2 else 99, volume=1.0) for i in range(n)]


@pytest.mark.parametrize("config", CONFIGS)
def test_direcao_em_tendencia_clara(config):
    assert T.sinal_de(serie(200, 0.01, 0.002), *config) == "BUY"
    assert T.sinal_de(serie(200, -0.01, 0.002), *config) == "SELL"


@pytest.mark.parametrize("config", CONFIGS)
def test_abstem_em_vaivem_e_sem_dados(config):
    assert T.sinal_de(vaivem(200), *config) == "WAIT"
    assert T.sinal_de(serie(10, 0.01), *config) == "WAIT"
    assert T.sinal_de([], *config) == "WAIT"


@pytest.mark.parametrize("config", CONFIGS)
def test_causal_o_futuro_nao_muda_a_decisao(config):
    velas = serie(500, 0.001, 0.02, semente=7)
    assert all(C.causal(lambda s, i: T.sinal_de(s[max(0, i + 1 - C.JANELA):i + 1], *config), velas, t) for t in range(40, 499, 17))


def test_usa_no_maximo_300_velas():
    velas = serie(600, 0.001, 0.02, semente=3)
    assert T.sinal(velas) == T.sinal(velas[-300:])


def test_nunca_contraria_a_direcao_do_v1():
    velas = serie(600, 0.0, 0.02, semente=11)
    for t in range(60, 600, 7):
        w = velas[:t]
        d = T.direcao([c.close for c in w])
        for config in CONFIGS:
            assert T.sinal_de(w, *config) in ("WAIT", "BUY" if d > 0 else "SELL")


def test_eficiencia():
    assert T.eficiencia([1, 2, 3, 4], 3) == 1.0
    assert T.eficiencia([1, 2, 1], 2) == 0.0
    assert T.eficiencia([5, 5, 5], 2) == 0.0
    assert T.eficiencia([1, 2], 2) is None


def test_hipotese_desconhecida():
    with pytest.raises(ValueError):
        T.sinal_de(serie(100, 0.01), "outra", {})
