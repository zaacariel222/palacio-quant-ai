"""24-U: replay cronológico sem vazamento de futuro (dados sintéticos)."""
import random
import sys
from pathlib import Path

import pytest

from palacio.coletivo import replay as R

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "fase24" / "evolucao_24u"))
import academia_historica as AH  # noqa: E402


def velas(n=700, semente=1):
    r, p, out = random.Random(semente), 100.0, []
    for i in range(n):
        a = p
        p = max(1.0, p * (1 + r.gauss(0.0003, 0.03)))
        out.append((AH.INICIO + i * AH.DIA, a, max(a, p) * 1.01, min(a, p) * 0.99, p, 10.0))
    return out


@pytest.mark.parametrize("regra", list(R.REGRAS))
@pytest.mark.parametrize("memoria", [False, True])
def test_mudar_o_futuro_nao_muda_o_passado(regra, memoria):
    v = velas()
    corte = 500
    alterado = v[:corte] + [(t, o * 3, h * 3, lo * 3, c * 3, vol) for t, o, h, lo, c, vol in v[corte:]]
    a, b = R.rodar(v, regra, usar_memoria=memoria), R.rodar(alterado, regra, usar_memoria=memoria)
    limite = v[corte - 1][0]
    antes = lambda s: [x for x in s["retornos"] if x[0] < limite]                                       # noqa: E731
    assert antes(a) == antes(b)
    fim = R._data(limite)
    assert [e for e in a["experiencias"] if e["encerrado_em"] < fim] == [e for e in b["experiencias"] if e["encerrado_em"] < fim]


def test_a_regra_nunca_recebe_dia_futuro(monkeypatch):
    v, vistos = velas(260), []
    monkeypatch.setitem(R.REGRAS, "espia", lambda p, pos: vistos.append(len(p)) or False)
    R.rodar(v, "espia")
    assert vistos == list(range(R.AQUECIMENTO + 1, len(v) - 1))


def test_custos_e_classificacao_de_erros():
    v = velas()
    sem, com = R.rodar(v, "sma_20_50", custo=0.0), R.rodar(v, "sma_20_50", custo=0.01)
    assert sum(x for _, x in com["retornos"]) < sum(x for _, x in sem["retornos"])
    assert all(e["erros"] for e in com["experiencias"] if e["liquido"] <= 0) and not any(e["erros"] for e in com["experiencias"] if e["liquido"] > 0)
    assert R.rodar(v, "caixa")["experiencias"] == [] and all(x == 0 for _, x in R.rodar(v, "caixa")["retornos"])


def test_periodo_reservado_e_recusado(tmp_path):
    (tmp_path / "BTCUSDT_1d.csv").write_text(f"{AH.RESERVADO},1,1,1,1,1\n")
    with pytest.raises(RuntimeError):
        AH.ler(tmp_path, "BTCUSDT")


def test_qualidade_detecta_lacuna_e_incoerencia():
    v = velas(10)
    del v[4]
    v[0] = (v[0][0], 5.0, 4.0, 3.0, 5.0, 0.0)
    q = AH.qualidade(v)
    assert q["lacunas_dias"] == 1 and q["incoerentes"] == 1 and q["sem_volume"] == 1
