"""Campeonato experimental: motor, sinais sem vazamento, conselho real x regra vetorial, Shapley e leitura de dados. Só dados sintéticos."""
import importlib
import itertools
import random
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "research/homologacao", ROOT / "research/homologacao/campeonato"):
    sys.path.insert(0, str(p))
motor = importlib.import_module("cp_motor")
comp = importlib.import_module("cp_competidores")
sinais = importlib.import_module("cp_sinais")
dados_locais = importlib.import_module("dados_locais")
H = 3_600_000


def velas(n=700, semente=5, t0=1_735_689_600_000, deriva=0.0, vol=0.004):
    rng, p, out = random.Random(semente), 100.0, []
    for i in range(n):
        o = p
        p = o * (1 + deriva + rng.gauss(0, vol))
        out.append((t0 + i * H, o, max(o, p) * 1.001, min(o, p) * 0.999, p, 10 + rng.random()))
    return out


def rodar(v, ent_idx, sai_idx=(), protecao=True, i0=50):
    n = len(v)
    e, s = np.zeros(n, bool), np.zeros(n, bool)
    for i in ent_idx:
        e[i] = True
    for i in sai_idx:
        s[i] = True
    z = motor.Sinal(np.zeros(n, bool), np.zeros(n, bool))
    return motor.simular({"A": v, "B": v}, {"A": motor.Sinal(e, s), "B": z}, i0, n - 1, protecao)


def test_caixa_nao_muda_o_patrimonio():
    v = velas(200)
    r = rodar(v, [])
    assert np.all(r["equity"] == motor.PATRIMONIO) and r["ops"] == []


def test_execucao_na_abertura_seguinte_e_custo_dos_dois_lados():
    v = [(1_735_689_600_000 + i * H, 100.0, 100.0, 100.0, 100.0, 1.0) for i in range(120)]     # preço constante
    r = rodar(v, [60], [70])
    (op,) = r["ops"]
    assert op["i_ent"] == 61 and op["i_sai"] == 71                           # decide em 60 e 70, executa em 61 e 71
    assert op["liquido"] == pytest.approx(-2 * 0.0015 * op["nocional"], rel=1e-9)
    assert op["nocional"] == pytest.approx(0.05 * motor.PATRIMONIO, rel=1e-9)
    assert r["equity"][-1] == pytest.approx(motor.PATRIMONIO + op["liquido"])


def test_stop_e_alvo():
    base = [(1_735_689_600_000 + i * H, 100.0, 100.0, 100.0, 100.0, 1.0) for i in range(80)]
    queda = base[:62] + [(base[0][0] + i * H, 96.0, 96.0, 96.0, 96.0, 1.0) for i in range(62, 80)]
    (op,) = rodar(queda, [60], [])["ops"]
    assert op["motivo"] == "stop" and op["bruto"] < 0
    alta = base[:62] + [(base[0][0] + i * H, 107.0, 107.0, 107.0, 107.0, 1.0) for i in range(62, 80)]
    (op,) = rodar(alta, [60], [])["ops"]
    assert op["motivo"] == "alvo" and op["bruto"] > 0
    assert rodar(queda, [60], [], protecao=False)["ops"] == []                # sem proteção nem saída: segue aberta (MTM no patrimônio)


def test_limites_de_exposicao_e_cooldown():
    v = velas(300)
    n = len(v)
    e = np.ones(n, bool)
    z = np.zeros(n, bool)
    sn = {"A": motor.Sinal(e, z), "B": motor.Sinal(e, z)}
    r = motor.simular({"A": v, "B": v}, sn, 50, n - 1, True)
    assert r["exposicao"].max() <= motor.MAX_TOTAL + 1e-9 and r["exposicao"].max() <= 0.12
    r2 = rodar(v, list(range(50, 300)), [60, 100])
    ops = sorted((o for o in r2["ops"] if o["ativo"] == "A"), key=lambda o: o["i_ent"])
    assert ops[0]["i_sai"] == 61 and ops[1]["i_ent"] - ops[0]["i_sai"] >= 1 + motor.COOLDOWN_H     # nova entrada só depois do cooldown


def test_motor_deterministico():
    v = velas(400)
    a = rodar(v, [60, 150, 250], [100, 200])
    b = rodar(v, [60, 150, 250], [100, 200])
    assert np.array_equal(a["equity"], b["equity"]) and a["ops"] == b["ops"]


def test_veto_bloqueia_entrada():
    v = velas(200)
    n = len(v)
    e = np.zeros(n, bool)
    e[60] = True
    sn = {"A": motor.Sinal(e, np.zeros(n, bool), veto=lambda a, i, estado: (False, ["x"])), "B": motor.Sinal(np.zeros(n, bool), np.zeros(n, bool))}
    assert motor.simular({"A": v, "B": v}, sn, 50, n - 1)["ops"] == []


def test_sinais_sem_vazamento_do_futuro():
    v = velas(520)
    k0, k1 = 330, 360
    base = sinais.calcular(v, "X", k0, k1)
    trunc = sinais.calcular(v[: k1 + 1], "X", k0, k1)
    futuro = v[: k1 + 1] + [(v[k1][0] + (j + 1) * H, 1e5, 2e5, 1.0, 1.5e5, 1e9) for j in range(80)]
    com_futuro = sinais.calcular(futuro, "X", k0, k1)
    for k in sinais.CAMPOS:
        assert np.array_equal(base[k][k0:k1 + 1], trunc[k][k0:k1 + 1]), k
        assert np.array_equal(base[k][k0:k1 + 1], com_futuro[k][k0:k1 + 1]), k
    assert base["ein_t"][k0:k1 + 1].std() > 0


def test_conselho_real_igual_regra_vetorial():
    combos = list(itertools.product((0, 1, 2), repeat=len(comp.VOZES)))
    cod = np.array(combos, dtype=np.int8).T
    ent, sai = comp.regra_vetorial(cod)
    for j, k in enumerate(combos):
        p = comp.conselho_real(k)
        assert (p == "APOIAR BUY") == bool(ent[j]) and (p == "APOIAR WAIT") == bool(sai[j]), k
        assert not (ent[j] and sai[j])


def test_conselho_nao_opera_com_voz_unica():
    assert comp.conselho_real((1, 0, 0, 0, 0, 0)) == "ABSTER"
    assert comp.conselho_real((1, 1, 0, 0, 0, 0)) == "APOIAR BUY"
    assert comp.conselho_real((1, 1, 2, 2, 0, 0)) == "ABSTER"               # empate


def test_aleatorio_reprodutivel_por_semente():
    a, b, c = comp.aleatorio(500, 50, 3, 0), comp.aleatorio(500, 50, 3, 0), comp.aleatorio(500, 50, 4, 0)
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]) and not np.array_equal(a[0], c[0])
    assert not a[0][:50].any()


def test_nao_operar_como_veto_usa_so_o_passado():
    v = velas(900)
    vt = comp.com_nao_operar(v, np.ones(900, bool), np.zeros(900, bool))
    k = 800
    r1 = vt.veto("A", k, {"ultimos_liquidos": [], "outras_posicoes": 0})
    futuro = v[: k + 1] + [(v[k][0] + (j + 1) * H, 1e5, 2e5, 1.0, 1.5e5, 1e9) for j in range(60)]
    vt2 = comp.com_nao_operar(futuro, np.ones(len(futuro), bool), np.zeros(len(futuro), bool))
    assert vt2.veto("A", k, {"ultimos_liquidos": [], "outras_posicoes": 0}) == r1


def test_leitura_de_dados_descarta_periodo_reservado(tmp_path):
    corte = dados_locais.CORTE_MS
    linhas = ["t,o,h,l,c,v"] + [f"{corte - 3 * H + i * H},1,1,1,1,1" for i in range(8)]
    (tmp_path / "XUSDT_1h.csv").write_text("\n".join(linhas))
    r = dados_locais.ler("XUSDT", tmp_path)
    assert len(r) == 3 and r[-1][0] < corte


def test_pesquisa_nao_toca_o_holdout():
    for p in (ROOT / "research/homologacao").rglob("*.py"):
        t = p.read_text("utf-8")
        if p.name == "test_campeonato.py":
            continue
        assert "24t-HOLDOUT" not in t.replace("NUNCA", ""), p


def test_shapley_eficiencia_e_simetria():
    valores = {(): 0.0, (0,): 1.0, (1,): 1.0, (2,): 0.0, (0, 1): 3.0, (0, 2): 1.0, (1, 2): 1.0, (0, 1, 2): 4.0}
    f = lambda S: valores[tuple(S)]
    s = comp.shapley_exato(3, f)
    assert sum(s) == pytest.approx(f((0, 1, 2)))                            # eficiência
    assert s[0] == pytest.approx(s[1])                                      # jogadores simétricos
    assert comp.shapley_exato(3, f) == s                                    # determinístico
