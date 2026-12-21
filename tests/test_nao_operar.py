"""Inteligência para NÃO operar: funções puras, ponto no tempo (sem vazamento do futuro) e inércia. Dados 100% sintéticos."""
import ast
import random
from pathlib import Path

import pytest

from palacio.homologacao import nao_operar as NO

ROOT = Path(__file__).resolve().parents[1]
H = 3_600_000


def velas(n=900, semente=3, t0=1_735_689_600_000):
    rng, p, out = random.Random(semente), 100.0, []
    for i in range(n):
        o = p
        p = o * (1 + rng.gauss(0, 0.006))
        out.append((t0 + i * H, o, max(o, p) * (1 + abs(rng.gauss(0, 0.002))), min(o, p) * (1 - abs(rng.gauss(0, 0.002))), p, 10 + rng.random() * 5))
    return out


@pytest.mark.parametrize("k", [100, 500, 800])
def test_sem_vazamento_do_futuro(k):
    v = velas()
    base = NO.features_pit(v, ate=k)
    assert base == NO.features_pit(v[:k])                                   # truncar não muda nada
    futuro = [(v[k - 1][0] + (j + 1) * H, 1e6, 2e6, 1.0, 1.5e6, 9e9) for j in range(50)]       # futuro absurdo
    assert NO.features_pit(v[:k] + futuro, ate=k) == base                   # o que vem depois de k é ignorado
    assert NO.features_pit(v[:k + 30], ate=k) == base
    assert NO.features_pit(v, ate=k + 30) != base                           # a função não é trivial


def test_hora_da_entrada_e_a_da_vela_seguinte():
    v = velas()
    f = NO.features_pit(v, ate=300)
    assert f["hora_utc"] == (v[300][0] // H) % 24 == ((v[299][0] + H) // H) % 24


def test_dados_insuficientes_falha_fechada():
    f = NO.features_pit(velas(30))
    ok, m = NO.lateral(f)
    assert not ok and "dados insuficientes" in m[0]
    assert NO.avaliar(f)[0] is False


def test_criterios_unitarios():
    f = {"adx14": 10.0, "atr_pct": 0.1, "rank_vol": 0.9, "close": 99.0, "sma50": 100.0, "vol_ratio_24h": 0.5, "hora_utc": 3}
    assert NO.lateral(f)[0] is False and NO.lateral({**f, "adx14": 25.0}) == (True, [])
    assert NO.sem_vantagem(f)[0] is False and NO.sem_vantagem({**f, "atr_pct": 0.5})[0] is True      # 0,5 x sqrt(24) = 2,45% >= 0,9%
    assert NO.incerteza(f)[0] is False and NO.incerteza({**f, "rank_vol": 0.5})[0] is True
    assert NO.sem_confirmacao(f)[0] is False and NO.sem_confirmacao({**f, "close": 101.0})[0] is True
    assert NO.liquidez(f)[0] is False and NO.liquidez({**f, "vol_ratio_24h": 1.0})[0] is True
    assert NO.horario(f)[0] is False and NO.horario({**f, "hora_utc": 12})[0] is True
    assert NO.sequencia_improdutiva([1.0, -1, -2, -3])[0] is False and NO.sequencia_improdutiva([-1, -2, 3])[0] is True
    assert NO.sequencia_improdutiva([-1, -2])[0] is True                    # menos de 3 operações: não bloqueia
    assert NO.exposicao(1)[0] is False and NO.exposicao(0) == (True, [])
    assert NO.custo_maior_que_ganho(0.2)[0] is False and NO.custo_maior_que_ganho(0.5)[0] is True


def test_avaliar_agrega_motivos_e_e_pura():
    f = {"adx14": 10.0, "atr_pct": 0.1, "rank_vol": 0.9, "close": 99.0, "sma50": 100.0, "vol_ratio_24h": 0.5, "hora_utc": 3}
    a = NO.avaliar(f, [-1, -1, -1], 1)
    assert a[0] is False and len(a[1]) == 8
    assert NO.avaliar(f, [-1, -1, -1], 1) == a and f["adx14"] == 10.0       # mesma entrada, mesma saída, sem mutação
    bom = {**f, "adx14": 30.0, "atr_pct": 0.6, "rank_vol": 0.3, "close": 101.0, "vol_ratio_24h": 1.2, "hora_utc": 12}
    assert NO.avaliar(bom, [1, 1, 1], 0) == (True, [])
    assert NO.avaliar(bom, criterios=("F1_lateral",)) == (True, [])
    with pytest.raises(KeyError):
        NO.avaliar(bom, criterios=("inexistente",))


def test_inerte_desligado_e_nao_ligado_ao_pipeline():
    assert NO.LIGADO is False
    ok, m = NO.decidir({"adx14": 1.0})
    assert ok is True and "desligado" in m[0]
    for p in (ROOT / "src/palacio").rglob("*.py"):
        if "homologacao" in p.parts:
            continue
        for no in ast.walk(ast.parse(p.read_text("utf-8"))):
            nomes = [a.name for a in no.names] if isinstance(no, ast.Import) else [no.module or ""] + [a.name for a in no.names] if isinstance(no, ast.ImportFrom) else []
            assert not any("nao_operar" in x for x in nomes), p


def test_sem_rede_nem_io_no_modulo():
    fonte = (ROOT / "src/palacio/homologacao/nao_operar.py").read_text("utf-8")
    for proibido in ("requests", "urllib", "socket", "open(", "subprocess", "datetime.now", "time.time", "random"):
        assert proibido not in fonte
