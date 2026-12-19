"""24-W: VOLUME V2 experimental, com séries sintéticas."""
import random

from palacio.aprimoramento import volume_v2 as V
from palacio.data.binance import Candle

DIA = 86_400_000


def vela(i, o, c, vol, h=None, lo=None):
    return Candle(open_time=i * DIA, open=o, high=h or max(o, c) * 1.002, low=lo or min(o, c) * 0.998, close=c, volume=vol)


def serie(n=80, semente=1, deriva=0.0):
    r, p, out = random.Random(semente), 100.0, []
    for i in range(n):
        o, p = p, p * (1 + deriva + r.gauss(0, 0.01))
        out.append(vela(i, o, p, r.uniform(900, 1100)))
    return out


def salto(w, alta=0.4, volume=15000.0, volta=1.0):
    n, base = len(w), w[-1].close
    topo = base * (1 + alta)
    fim = topo - volta * (topo - base)
    return [*w, vela(n, base, topo, volume), vela(n + 1, topo, fim, volume * 0.6)]


def test_sem_historico_nao_sinaliza():
    assert V.sinais([]) == set() and V.sinais(serie(V.MINIMO - 1)) == set()


def test_serie_calma_sem_alarme():
    assert V.sinais(serie()) == set()


def test_pico_colapso_e_liquidez():
    w = serie()
    assert "pico_anormal" in V.sinais([*w[:-1], w[-1].model_copy(update={"volume": 8000.0})])
    baixo = V.sinais([*w[:-1], w[-1].model_copy(update={"volume": 100.0})])
    assert {"colapso", "liquidez_insuficiente"} <= baixo
    assert "liquidez_insuficiente" in V.sinais([*w[:-5], *(v.model_copy(update={"volume": v.volume * 0.1}) for v in w[-5:])])
    assert "liquidez_insuficiente" in V.sinais([v.model_copy(update={"volume": 0.0}) for v in w])


def test_salto_devolvido_e_suspeito():
    assert "padrao_suspeito" in V.sinais(salto(serie()))


def test_salto_mantido_volume_comum_ou_antigo_nao_e_suspeito():
    w = serie()
    assert "padrao_suspeito" not in V.sinais(salto(w, volta=0.1))
    assert "padrao_suspeito" not in V.sinais(salto(w, volume=1000.0))
    depois = salto(w)
    ultimo = depois[-1].close
    depois += [vela(len(depois) + i, ultimo, ultimo, 1000.0) for i in range(V.PADRAO.suspeito_velas + 1)]
    assert "padrao_suspeito" not in V.sinais(depois)


def test_divergencia_e_rompimento_sem_volume():
    w = serie()
    p = w[-1].close
    for i in range(10):
        o, p = p, p * 1.02
        w.append(vela(len(w), o, p, 400.0))
    assert {"divergencia", "rompimento_sem_confirmacao"} <= V.sinais(w)


def test_causalidade():
    completa = salto(serie(120, semente=7)) + serie(40, semente=9)
    completa = [v.model_copy(update={"open_time": i * DIA}) for i, v in enumerate(completa)]
    outra = completa[:122] + [v.model_copy(update={"close": v.close * 3, "high": v.high * 3, "volume": v.volume * 50}) for v in completa[122:]]
    for t in range(1, 123):
        assert V.sinais(completa[:t]) == V.sinais(outra[:t])
    antes = list(completa)
    V.sinais(completa)
    assert completa == antes


def test_so_os_sinais_do_protocolo():
    for s in range(30):
        assert V.sinais(salto(serie(semente=s))) <= set(V.SINAIS)
