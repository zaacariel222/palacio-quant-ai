"""Propriedade point-in-time do replay (src/palacio/coletivo/replay.py): a regra só vê o passado; o futuro é inacessível."""
import random

import pytest

from palacio.coletivo import replay


def _velas(n=420, seed=7):
    rng, p, out = random.Random(seed), 100.0, []
    for i in range(n):
        o = p
        p *= 1 + rng.uniform(-0.02, 0.02)
        out.append((i * 3_600_000, o, max(o, p) * 1.003, min(o, p) * 0.997, p, 1.0))
    return out


def test_regra_so_recebe_ate_o_instante_e_espiar_o_futuro_falha(monkeypatch):
    v = _velas()
    tamanhos = []

    def espia(passado, pos):
        tamanhos.append(len(passado))
        passado[len(passado)]  # tenta ler a vela seguinte
        return True

    monkeypatch.setitem(replay.REGRAS, "espia", espia)
    with pytest.raises(IndexError):
        replay.rodar(v, "espia")
    assert tamanhos == [replay.AQUECIMENTO + 1]  # primeira decisão vê só velas[:AQUECIMENTO+1]


def test_tamanho_cresce_um_a_um(monkeypatch):
    v, tamanhos = _velas(260), []
    monkeypatch.setitem(replay.REGRAS, "mede", lambda p, pos: tamanhos.append(len(p)) or False)
    replay.rodar(v, "mede")
    assert tamanhos == list(range(replay.AQUECIMENTO + 1, len(v) - 1))


@pytest.mark.parametrize("regra", ["sma_20_50", "donchian_20_10", "momentum_90"])
def test_alterar_o_futuro_nao_muda_o_passado(regra):
    v = _velas()
    corte = 330
    v2 = v[:corte] + [(t, o * 3, h * 3, l * 3, c * 3, vol) for t, o, h, l, c, vol in v[corte:]]
    a, b = replay.rodar(v, regra)["retornos"], replay.rodar(v2, regra)["retornos"]
    # o retorno do passo i usa velas até i+2; todos os passos com i+2 < corte têm de coincidir
    k = corte - 2 - replay.AQUECIMENTO
    assert k > 0 and a[:k] == b[:k]
