"""24-X: NEURAL V3 em históricos curtos (sintético, sem rede)."""
import numpy as np

from palacio.aprimoramento import neural_v2, neural_v3


def serie(semente, n=300, phi=0.0, sigma=0.02, ate=None):
    r = sigma * np.random.default_rng([24, semente]).standard_normal(n - 1)
    for i in range(1, n - 1 if ate is None else ate):
        r[i] += phi * r[i - 1]
    return list(100 * np.exp(np.concatenate([[0.0], np.cumsum(r)])))


def alega(series=200, **kw):
    return sum(neural_v3.analisar(serie(i, **kw))["vantagem"] for i in range(series)) / series


def test_ruido_com_300_velas_quase_nunca_alega():
    assert alega() <= 0.05


def test_detecta_ar_02_com_300_velas_muito_mais_que_a_v2():
    assert alega(phi=0.2) >= 0.72
    assert sum(neural_v2.analisar(serie(i, phi=0.2))["vantagem"] for i in range(50)) / 50 < 0.5


def test_dependencia_menor_que_o_custo_nao_e_vantagem():
    casos = [neural_v3.analisar(serie(i, phi=0.2, sigma=0.001)) for i in range(100)]
    assert not any(c["vantagem"] for c in casos)
    assert sum(c["dependencia"] for c in casos) >= 60


def test_vantagem_extinta_e_alegada_menos_que_a_persistente():
    assert alega(phi=0.3, ate=209) < alega(phi=0.3) - 0.4


def test_mesma_interface_e_abstencao():
    chaves = set(neural_v2.analisar(serie(0)))
    for entrada in ([], serie(0)[:149], [100.0] * 300, serie(0)[:-1] + [float("nan")], serie(0)[:-1] + [-1.0]):
        saida = neural_v3.analisar(entrada)
        assert chaves <= set(saida)
        assert saida["abster"] and not saida["vantagem"] and saida["prob_alta"] is None
    saida = neural_v3.analisar(serie(1, phi=0.4))
    assert saida["vantagem"] and not saida["abster"] and 0 < saida["prob_alta"] < 1
