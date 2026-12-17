import viabilidade_24i as V


def test_sem_vantagem_nenhum_capital_empata():
    assert V.capital_de_equilibrio(-0.03, 1800) is None and V.capital_de_equilibrio(0.0, 1800) is None


def test_equilibrio_fecha():
    fixo = V.custo_fixo_anual(0.0, 5.0)
    k = V.capital_de_equilibrio(0.10, fixo)
    assert abs(V.resultado_anual(k, 0.10, fixo)) < 1e-6
    assert round(fixo, 2) == round(12 * (108.99 + 333.08 / 12), 2)


def test_ia_soma_custo():
    assert V.custo_fixo_anual(5.0, 6.0) - V.custo_fixo_anual(0.0, 6.0) == 12 * 30
