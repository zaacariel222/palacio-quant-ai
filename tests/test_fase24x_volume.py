"""24-X: VOLUME V3 (1 h) experimental, com séries sintéticas."""
import importlib.util
import random
from pathlib import Path

from palacio.aprimoramento import volume_v3 as V
from palacio.data.binance import Candle

HORA = 3_600_000
_spec = importlib.util.spec_from_file_location(
    "avaliar_volume_v3", Path(__file__).resolve().parents[1] / "research/fase24/conclusao_24x/avaliar_volume_v3.py")
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)


def vela(i, o, c, vol, h=None, lo=None):
    return Candle(open_time=i * HORA, open=o, high=h or max(o, c) * 1.001, low=lo or min(o, c) * 0.999, close=c, volume=vol)


def perfil(i):
    """Sazonalidade forte: horas 12-15 negociam 8 vezes mais."""
    return 8000.0 if i % 24 in (12, 13, 14, 15) else 1000.0


def serie(n=400, semente=1):
    r, p, out = random.Random(semente), 100.0, []
    for i in range(n):
        o, p = p, p * (1 + r.gauss(0, 0.005))
        out.append(vela(i, o, p, perfil(i) * r.uniform(0.9, 1.1)))
    return out


def salto(w, alta=0.05, vezes=6.0, volta=1.0):
    n, base = len(w), w[-1].close
    topo = base * (1 + alta)
    fim = topo - volta * (topo - base)
    return [*w, vela(n, base, topo, perfil(n) * vezes), vela(n + 1, topo, fim, perfil(n + 1))]


def test_sem_historico_nao_sinaliza():
    assert V.sinais([]) == set() and V.sinais(serie(V.MINIMO - 1)) == set()


def test_alta_devolvida_e_queda_recomprada_em_todos_os_candidatos():
    for p in V.CANDIDATOS.values():
        assert "padrao_suspeito" in V.sinais(salto(serie(), vezes=9), p)
        assert "padrao_suspeito" in V.sinais(salto(serie(), alta=-0.05, vezes=9), p)


def test_volume_alto_sozinho_salto_mantido_ou_volume_comum_nao_e_suspeito():
    w = serie()
    pico = V.sinais([*w[:-1], w[-1].model_copy(update={"volume": w[-1].volume * 50})])
    assert "pico_anormal" in pico and "padrao_suspeito" not in pico
    assert "padrao_suspeito" not in V.sinais(salto(w, volta=0.1))
    assert "padrao_suspeito" not in V.sinais(salto(w, vezes=1.0))
    assert "padrao_suspeito" not in V.sinais(salto(w)[:-1])  # antes da devolução não há o que afirmar


def test_sazonalidade():
    w = serie(400 - 400 % 24 + 13)  # última vela numa hora de volume alto
    assert V.sinais(w).isdisjoint({"pico_anormal", "liquidez_insuficiente", "colapso"})
    noite = serie(24 * 15 + 3)
    noite[-1] = noite[-1].model_copy(update={"volume": 6000.0})  # menor que o pico diurno, 6x a própria hora
    assert "pico_anormal" in V.sinais(noite)
    baixo = serie()
    baixo[-1] = baixo[-1].model_copy(update={"volume": 50.0})
    assert {"colapso", "liquidez_insuficiente"} <= V.sinais(baixo)
    assert "liquidez_insuficiente" in V.sinais([v.model_copy(update={"volume": 0.0}) for v in baixo])


def test_janela_de_producao_e_atalho():
    w = salto(serie(900, semente=3))
    for t in range(880, len(w) + 1):
        assert V.sinais(w[:t]) == V.sinais(w[:t][-V.JANELA:])
        assert V.padrao_suspeito(w[:t]) == ("padrao_suspeito" in V.sinais(w[:t]))


def test_causalidade_da_injecao_e_do_detector():
    """A injeção recebe a série inteira: mudar o futuro (preço e volume) não pode mudar o que é injetado nem os sinais."""
    base = serie(900, semente=5)
    s, d = 800, 2
    outra = base[:s + d + 1] + [v.model_copy(update={"close": v.close * 3, "high": v.high * 3, "volume": v.volume * 50})
                                for v in base[s + d + 1:]]
    a, b = A.injetar(base, s, 6, 6, 1, 0.9, d), A.injetar(outra, s, 6, 6, 1, 0.9, d)
    assert a == b and len(a) == s + d + 1 and a[:s] == base[:s]
    assert A.sigma720(base, s) == A.sigma720(outra, s) and A.mediana_hora(base, s) == A.mediana_hora(outra, s)
    assert "padrao_suspeito" in V.sinais(a)
    antes = list(base)
    for t in (300, 600, 801, 899):
        V.sinais(base[:t])
    assert base == antes


def test_so_os_sinais_do_protocolo():
    for s in range(10):
        assert V.sinais(salto(serie(semente=s))) <= set(V.SINAIS)
