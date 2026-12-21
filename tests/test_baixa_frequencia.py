"""Baixa frequência (pré-registro congelado): vazamento, execução, custos, tamanho/banda, histerese, comparadores, corte de dados.
Só dados sintéticos; nenhum dado real é lido aqui."""
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/homologacao/baixa_frequencia"))
import bf_agentes as AG  # noqa: E402
import bf_estatistica as ES  # noqa: E402
import bf_estrategias as E  # noqa: E402
import bf_motor as M  # noqa: E402
import importlib.util as _iu  # noqa: E402
_spec = _iu.spec_from_file_location("bf_dados", ROOT / "research/homologacao/baixa_frequencia/dados.py")
DD = _iu.module_from_spec(_spec)
sys.modules["bf_dados"] = DD
_spec.loader.exec_module(DD)

DIA = 86_400_000
T0 = 1_704_067_200_000          # 2024-01-01 00:00 UTC, segunda-feira
L = M.CENARIOS["oficial"]       # 0,0015 por lado


def serie(n=400, semente=3, deriva=0.0005, vol=0.03, p0=100.0):
    rng = random.Random(semente)
    c, o, p = [], [], p0
    for _ in range(n):
        ab = p
        p = ab * (1 + deriva + rng.gauss(0, vol))
        o.append(ab)
        c.append(p)
    return np.array(o), np.array(c)


def tempos(n):
    return T0 + np.arange(n) * DIA


# ---------------------------------------------------------------- dados / corte
def escrever_csv(caminho, n, t0=1_546_300_800_000, pular=None):
    linhas = []
    for i in range(n):
        if pular is not None and i >= pular:
            k = i + 1
        else:
            k = i
        linhas.append(f"{t0 + k * DIA},100.0,101.0,99.0,100.5,10.0")
    caminho.write_text("\n".join(linhas) + "\n")


def test_corte_duro_constante():
    assert DD.CORTE_MS == 1_797_206_400_000                    # 2026-12-14 00:00 UTC


def test_leitor_descarta_pos_corte_e_registra(tmp_path):
    n_ate_corte = (DD.CORTE_MS - 1_546_300_800_000) // DIA + 1
    escrever_csv(tmp_path / "BTCUSDT_1d.csv", n_ate_corte + 5)   # 5 candles além do corte
    d = DD.ler_ativo(tmp_path / "BTCUSDT_1d.csv")
    assert d["t"].max() <= DD.CORTE_MS and len(d["t"]) == n_ate_corte
    assert d["descartadas_pos_corte"] == 5


def test_leitor_lacuna_falha(tmp_path):
    escrever_csv(tmp_path / "X_1d.csv", 50, pular=20)
    with pytest.raises(AssertionError):
        DD.ler_ativo(tmp_path / "X_1d.csv")


def test_meta_tem_hash_e_cobertura_sem_candles(tmp_path):
    escrever_csv(tmp_path / "BTCUSDT_1d.csv", 40)
    escrever_csv(tmp_path / "ETHUSDT_1d.csv", 40)
    base = DD.carregar(tmp_path)
    meta = DD.meta(base, tmp_path)
    txt = json.dumps(meta)
    assert len(meta["BTCUSDT"]["sha256"]) == 64 and meta["BTCUSDT"]["n_candles"] == 40
    assert meta["BTCUSDT"]["primeira_data"] == "2019-01-01" and meta["BTCUSDT"]["lacunas"] == 0
    assert "100.5" not in txt                                   # nenhum preço
    assert meta["corte_open_time_ms"] == DD.CORTE_MS


def test_variavel_de_ambiente_obrigatoria(monkeypatch):
    monkeypatch.delenv("PALACIO_DADOS_1D", raising=False)
    with pytest.raises(SystemExit):
        DD.pasta()


# ---------------------------------------------------------------- motor: execução e custos
def test_custo_manual_entrada_e_saida():
    o = np.array([100.0, 100.0, 110.0, 120.0])
    c = np.array([100.0, 105.0, 115.0, 118.0])
    r = M.simular(o, c, np.array([1.0, 1.0, 0.0, 0.0]), 5000.0, L)
    n_compra = 5000 / (1 + L)
    final = n_compra * (120 / 100) * (1 - L)
    assert r["equity"][-1] == pytest.approx(final, rel=1e-12)
    assert r["equity"][1] == pytest.approx(n_compra * 1.05, rel=1e-12)       # caixa 0 após a compra com custo
    assert r["custo_total"] == pytest.approx(L * (n_compra + n_compra * 1.2), rel=1e-12)
    assert len(r["ops"]) == 1 and r["ops"][0]["liquido"] == pytest.approx(final - 5000, rel=1e-12)
    assert [t["i"] for t in r["trades"]] == [1, 3]                           # compra na abertura de 1; venda na abertura de 3


def test_execucao_so_apos_o_sinal():
    o = np.array([100.0, 100.0, 110.0, 120.0])
    c = np.array([100.0, 105.0, 115.0, 118.0])
    r = M.simular(o, c, np.array([0.0, 1.0, 0.0, 0.0]), 5000.0, L)          # sinal no fecho de 1 -> compra na abertura de 2 (110)
    assert r["equity"][-1] == pytest.approx(5000 / (1 + L) * (120 / 110) * (1 - L), rel=1e-12)
    r2 = M.simular(o, c, np.array([0.0, 0.0, 0.0, 1.0]), 5000.0, L)          # sinal no último fecho: não há abertura seguinte
    assert r2["trades"] == [] and np.allclose(r2["equity"], 5000.0)


def test_encerramento_final_com_custo():
    o = np.array([100.0, 100.0, 110.0, 120.0])
    c = np.array([100.0, 105.0, 115.0, 118.0])
    r = M.simular(o, c, np.ones(4), 5000.0, L)
    assert r["equity"][-1] == pytest.approx(5000 / (1 + L) * (118 / 100) * (1 - L), rel=1e-12)
    assert r["trades"][-1]["i"] == 3 and r["trades"][-1]["tipo"] == "liquidacao_final"
    assert len(r["ops"]) == 1 and r["exposicao"][-1] == 0.0


def test_sem_alavancagem_e_caixa_nao_negativo():
    o, c = serie(300, 11)
    rng = np.random.default_rng(1)
    alvo = rng.random((300, 2)) * 0.6
    r = M.simular(np.stack([o, o], 1), np.stack([c, c], 1), alvo, 10_000.0, M.CENARIOS["estresse"])
    assert (r["exposicao"] <= 1 + 1e-12).all() and r["caixa_min"] >= -1e-9
    r1 = M.simular(o, c, np.ones(300), 10_000.0, L)                          # alvo 100% não ultrapassa o patrimônio
    assert (r1["exposicao"] <= 1 + 1e-12).all() and r1["caixa_min"] >= -1e-9


def test_alvo_acima_de_um_e_limitado():
    o, c = serie(50, 2)
    r = M.simular(o, c, np.full(50, 3.0), 1000.0, L)
    assert (r["exposicao"] <= 1 + 1e-12).all()


def test_cenarios_de_custo_pre_registrados():
    assert M.CENARIOS["baixo"] == pytest.approx(0.00075 + 0.0002)
    assert M.CENARIOS["oficial"] == pytest.approx(0.0010 + 0.0005)
    assert M.CENARIOS["elevado"] == pytest.approx(0.0010 + 0.0010)
    assert M.CENARIOS["estresse"] == pytest.approx(0.0015 + 0.0020)


# ---------------------------------------------------------------- sem vazamento
@pytest.mark.parametrize("k", [100, 180, 260])
def test_sinais_sem_vazamento(k):
    o, c = serie(400, 7)
    _, ce = serie(400, 9)
    t = tempos(400)
    c2 = c.copy(); c2[k + 1:] *= 3.7                                          # altera o futuro
    ce2 = ce.copy(); ce2[k + 1:] *= 0.2
    assert np.array_equal(E.alvo_lf1(c)[: k + 1], E.alvo_lf1(c2)[: k + 1])
    assert np.array_equal(E.alvo_lf2(c)[: k + 1], E.alvo_lf2(c2)[: k + 1])
    assert np.array_equal(E.alvo_sma(c)[: k + 1], E.alvo_sma(c2)[: k + 1])
    assert np.array_equal(E.escolha_lf3(t, c, ce)[: k + 1], E.escolha_lf3(t, c2, ce2)[: k + 1])
    # truncar o futuro não muda as decisões passadas
    assert np.array_equal(E.alvo_lf1(c[: k + 1]), E.alvo_lf1(c)[: k + 1])
    assert np.array_equal(E.escolha_lf3(t[: k + 1], c[: k + 1], ce[: k + 1]), E.escolha_lf3(t, c, ce)[: k + 1])


def test_simulacao_decisoes_passadas_nao_dependem_do_futuro():
    o, c = serie(300, 5)
    c2, o2 = c.copy(), o.copy()
    c2[201:] *= 2; o2[201:] *= 2
    a = M.simular(o, c, E.alvo_lf1(c), 5000.0, L)
    b = M.simular(o2, c2, E.alvo_lf1(c2), 5000.0, L)
    assert np.allclose(a["equity"][:201], b["equity"][:201])


# ---------------------------------------------------------------- H-LF1 / H-LF2
def test_lf1_regra_30_dias():
    c = np.concatenate([np.full(31, 100.0), [101.0, 99.0, 100.0]])
    a = E.alvo_lf1(c)
    assert (a[:30] == 0).all()                                                # sem 30 retornos: caixa
    assert a[30] == 0                                                         # ret30 = 0 -> caixa (estrito)
    assert a[31] == 1 and a[32] == 0                                          # c[31]/c[1]-1 > 0 ; c[32]/c[2]-1 < 0


def test_lf2_tamanho_alvo_vol():
    _, c = serie(120, 4, vol=0.02)
    r = np.diff(c[-21:]) / c[-21:-1]
    vol = np.std(r, ddof=1) * math.sqrt(365)
    assert E.vol20(c)[-1] == pytest.approx(vol, rel=1e-12)
    assert E.tamanho_vol(c)[-1] == pytest.approx(min(1.0, 0.40 / vol), rel=1e-12)
    _, calmo = serie(120, 4, vol=0.001, deriva=0.001)
    assert E.tamanho_vol(calmo)[-1] == 1.0                                     # vol baixa: teto 1 (sem alavancagem)
    assert (E.tamanho_vol(c)[~np.isnan(E.tamanho_vol(c))] <= 1.0).all()
    _, volatil = serie(120, 4, vol=0.08)
    assert E.tamanho_vol(volatil)[-1] < 0.5                                    # vol alta: reduz


def test_lf2_alvo_e_sinal_vezes_tamanho():
    _, c = serie(200, 6, deriva=0.004, vol=0.02)
    a, s, t = E.alvo_lf2(c), E.alvo_lf1(c), E.tamanho_vol(c)
    m = s == 1
    assert m.any() and np.allclose(a[m], t[m]) and (a[~m] == 0).all()


def test_lf2_banda_de_10_pontos():
    o = np.full(8, 100.0)
    r = M.simular(o, o.copy(), np.array([0.5, 0.55, 0.45, 0.70, 0.70, 0.0, 0.0, 0.0]), 5000.0, L, banda=0.10)
    assert [t["i"] for t in r["trades"]] == [1, 4, 6]       # entra em 1; 0,55/0,45 ficam na banda; 0,70 (dec. em 3) -> ajuste em 4; saída (dec. em 5) -> 6
    assert r["trades"][1]["tipo"] == "compra"
    assert E.BANDA_LF2 == 0.10 and E.ALVO_VOL == 0.40 and E.JANELA_VOL == 20


def test_lf2_saida_total_ignora_banda():
    o = np.full(6, 100.0)
    r = M.simular(o, o.copy(), np.array([0.05, 0.0, 0.0, 0.0, 0.0, 0.0]), 5000.0, L, banda=0.10)
    assert [t["i"] for t in r["trades"]] == [1, 2]            # alvo 0 sempre zera, mesmo com exposição < 10 p.p.


# ---------------------------------------------------------------- H-LF3
@pytest.mark.parametrize("atual,rb,re,esperado", [
    (-1, 0.10, 0.05, 0), (-1, 0.05, 0.10, 1), (-1, -0.01, -0.02, -1), (-1, -0.01, 0.03, 1),
    (0, 0.10, 0.14, 0), (0, 0.10, 0.16, 1),            # 4 p.p. não troca; 6 p.p. troca
    (1, 0.14, 0.10, 1), (1, 0.16, 0.10, 0),
    (0, -0.02, 0.03, 1), (0, -0.02, -0.03, -1),         # ativo atual <= 0: sai (para o outro se positivo, senão caixa)
    (1, 0.05, -0.01, 0), (1, 0.0, 0.0, -1),
])
def test_histerese_lf3(atual, rb, re, esperado):
    assert E.decidir_rotacao(atual, rb, re) == esperado


def test_histerese_exatamente_5pp_nao_troca():
    assert E.decidir_rotacao(0, 0.10, 0.15 - 1e-12) == 0


def test_lf3_decide_so_aos_domingos_e_uma_troca_por_semana():
    t = tempos(500)
    _, cb = serie(500, 21, vol=0.04); _, ce = serie(500, 22, vol=0.05)
    esc = E.escolha_lf3(t, cb, ce)
    dow = ((t // DIA) + 3) % 7                                                  # 0 = segunda ... 6 = domingo
    mud = np.nonzero(esc[1:] != esc[:-1])[0] + 1
    assert len(mud) > 3 and (dow[mud] == 6).all()                               # só muda em domingo (decisão no fechamento de domingo)
    sem = (t[mud] // DIA - 3) // 7
    assert len(set(sem)) == len(sem)                                            # no máximo 1 mudança por semana
    assert (esc[:30] == -1).all()                                               # sem 30 retornos: caixa


def test_lf3_capital_unico_execucao_de_troca_com_custos():
    o = np.stack([np.full(6, 100.0), np.full(6, 50.0)], 1)
    alvo = np.array([[1, 0], [0, 1], [0, 1], [0, 1], [0, 1], [0, 1]], float)    # decisão no fecho 1: troca BTC -> ETH na abertura 2
    r = M.simular(o, o.copy(), alvo, 1000.0, L)
    tipos = [(t["i"], t["ativo"], t["tipo"]) for t in r["trades"]]
    assert tipos[0] == (1, 0, "compra") and (2, 0, "venda") in tipos and (2, 1, "compra") in tipos
    n1 = 1000 / (1 + L); cash2 = n1 * (1 - L); n2 = cash2 / (1 + L)
    assert r["equity"][3] == pytest.approx(n2, rel=1e-9)


# ---------------------------------------------------------------- comparadores
def test_comparador_caixa():
    o, c = serie(100)
    r = M.simular(o, c, np.zeros(100), 10_000.0, L)
    assert np.allclose(r["equity"], 10_000.0) and r["custo_total"] == 0 and r["ops"] == []


def test_comparador_bh_50_50():
    o, c = serie(120, 8)
    _, ce = serie(120, 9)
    oe = np.concatenate([[100.0], ce[:-1]])
    r = E.bh(np.stack([o, oe], 1), np.stack([c, ce], 1), 10_000.0, L, pesos=(0.5, 0.5))
    manual = sum(5000 / (1 + L) * (cc[-1] / oo[1]) * (1 - L) for oo, cc in ((o, c), (oe, ce)))
    assert r["equity"][-1] == pytest.approx(manual, rel=1e-12)
    assert r["custo_total"] > 0 and len(r["ops"]) == 2


def test_comparador_bh_exposicao_equivalente():
    o, c = serie(120, 8)
    _, ce = serie(120, 9)
    oe = np.concatenate([[100.0], ce[:-1]])
    f = 0.37
    r = E.bh(np.stack([o, oe], 1), np.stack([c, ce], 1), 10_000.0, L, pesos=(0.5 * f, 0.5 * f))
    # cada bolso: compra 5000*f (valor) com custo por cima; resto fica em caixa
    manual = sum(5000 - 5000 * f * (1 + L) + 5000 * f * (cc[-1] / oo[1]) * (1 - L) for oo, cc in ((o, c), (oe, ce)))
    assert r["equity"][-1] == pytest.approx(manual, rel=1e-12)
    assert r["exposicao"][1] == pytest.approx(f, rel=0.05)


def test_sma_20_50_regra_e_execucao():
    c = np.concatenate([np.linspace(100, 90, 60), np.linspace(90, 140, 60)])
    a = E.alvo_sma(c)
    assert (a[:49] == 0).all()                                                  # SMA50 indisponível: caixa
    i = int(np.argmax(a == 1))
    assert i > 60 and c[i - 19: i + 1].mean() > c[i - 49: i + 1].mean() and a[i - 1] == 0
    assert (a[:i] == 0).all() and a[-1] == 1


def test_controle_aleatorio_mesmo_tempo_e_mesmas_mudancas():
    rng = np.random.default_rng(20261221)
    for k, m, n in [(5, 120, 900), (1, 300, 400), (40, 380, 900), (3, 3, 50)]:
        iv = E.intervalos_aleatorios(n, k, m, rng)
        assert len(iv) == k and sum(b - a for a, b in iv) == m
        assert all(b > a for a, b in iv) and all(0 <= a and b <= n for a, b in iv)
        assert all(iv[j][1] < iv[j + 1][0] for j in range(k - 1))               # separados por >= 1 dia de caixa
    a = E.intervalos_aleatorios(900, 5, 120, np.random.default_rng(1))
    b = E.intervalos_aleatorios(900, 5, 120, np.random.default_rng(1))
    assert a == b


def test_controle_aleatorio_forma_fechada_igual_ao_motor():
    o, c = serie(200, 13)
    iv = [(10, 40), (60, 61), (150, 200)]                                       # último vai até o fim: liquida no fecho final
    for peso in (1.0, 0.6):
        alvo = np.zeros(200)
        for a, b in iv:
            alvo[a - 1: b - 1] = peso                                           # dias mantidos [a,b) = alvo de a-1 .. b-2
        r = M.simular(o, c, alvo, 5000.0, L)
        assert E.valor_intervalos(o, c, iv, peso, 5000.0, L) == pytest.approx(r["equity"][-1], rel=1e-12)


def test_controle_aleatorio_nao_depende_dos_dados_para_sortear():
    r1 = E.intervalos_aleatorios(500, 7, 90, np.random.default_rng(4))
    o, c = serie(500, 1)
    assert E.intervalos_aleatorios(500, 7, 90, np.random.default_rng(4)) == r1


# ---------------------------------------------------------------- estatística
def test_bootstrap_estacionario_bloco_medio_20_e_determinismo():
    idx = ES.indices_bootstrap(2000, 200, 20, seed=20261221)
    assert idx.shape == (200, 2000) and idx.min() >= 0 and idx.max() < 2000
    saltos = (np.diff(idx, axis=1) != 1) & (np.diff(idx, axis=1) != -1999)
    assert 1 / 20 * 0.85 < saltos.mean() < 1 / 20 * 1.15
    assert np.array_equal(idx, ES.indices_bootstrap(2000, 200, 20, seed=20261221))


def test_holm():
    p = [0.001, 0.04, 0.03, 0.2, 0.011, 0.5]
    aj = ES.holm(p)
    ordenado = sorted(p)
    assert aj[0] == pytest.approx(0.006) and aj[4] == pytest.approx(max(0.006, 5 * 0.011)) and aj[5] == pytest.approx(0.5)
    assert all(a >= b for a, b in zip(aj, p)) and all(a <= 1 for a in aj) and len(aj) == 6 and ordenado


def test_metricas_basicas():
    ops = [{"liquido": 10.0}, {"liquido": -5.0}, {"liquido": -2.0}, {"liquido": -1.0}, {"liquido": 4.0}]
    assert ES.profit_factor(ops) == pytest.approx(14 / 8)
    assert ES.pior_sequencia_perdas(ops) == 3
    r = np.array([0.01, -0.02, 0.03, 0.0, 0.01])
    assert ES.sharpe(r) == pytest.approx(r.mean() / r.std(ddof=1) * math.sqrt(365))
    assert ES.max_drawdown(np.array([100, 120, 90, 130, 117.0])) == pytest.approx(-0.25)


def test_sharpe_deflacionado_cai_com_n():
    r = np.random.default_rng(0).normal(0.0008, 0.02, 2900)
    a, b = ES.sharpe_deflacionado(r, 145), ES.sharpe_deflacionado(r, 300)
    assert 0 <= b <= a <= 1


# ---------------------------------------------------------------- agentes: ferramenta de ablação (SINTÉTICO)
def test_contrato_exportacao_oraculo_magnus():
    s = AG.contrato_exportacao()
    assert set(s["required"]) >= {"agente", "ativo", "t_decisao_ms", "voto"} and s["properties"]["voto"]["enum"] == [0, 1, 2]
    AG.validar_exportacao({"agente": "ORACLE", "ativo": "BTCUSDT", "t_decisao_ms": T0, "voto": 1})
    with pytest.raises(ValueError):
        AG.validar_exportacao({"agente": "ORACLE", "ativo": "BTCUSDT", "t_decisao_ms": T0, "voto": 3})


def test_ablacao_sintetica_rotulada_e_completa():
    o, c = serie(500, 31)
    rng = np.random.default_rng(5)
    votos = {a: rng.integers(0, 3, 500).astype(np.int8) for a in ("TREND", "NEURAL", "VOLUME", "EINSTEIN")}
    r = AG.ablacao({"BTCUSDT": votos}, {"BTCUSDT": (o, c)}, capital=5000.0, lado=L, sintetico=True, n_controle=20, semente=1)
    assert r["rotulo"] == "SINTÉTICO"
    assert {"completo", "sem_TREND", "sem_NEURAL", "sem_VOLUME", "sem_EINSTEIN"} <= set(r["conselhos"])
    for v in r["conselhos"].values():
        assert {"retorno_pct", "operacoes", "percentil_controle_mesmo_giro"} <= set(v)


def test_ablacao_recusa_sinal_real_de_oraculo_e_magnus():
    with pytest.raises(ValueError):
        AG.carregar_sinais_reais(("ORACLE",))
    with pytest.raises(ValueError):
        AG.carregar_sinais_reais(("MAGNUS",))


def test_regra_do_conselho_igual_ao_campeonato():
    cod = np.array([[1, 1, 2, 0], [1, 2, 2, 0], [2, 0, 1, 0]], dtype=np.int8)      # 3 vozes x 4 dias
    ent, sai = AG.regra_conselho(cod)
    assert list(ent) == [True, False, False, False] and list(sai) == [False, False, True, False]


def test_ablacao_inferencia_vs_caixa_com_holm():
    o, c = serie(400, 41, deriva=0.001)
    rng = np.random.default_rng(8)
    votos = {a: rng.integers(0, 3, 400).astype(np.int8) for a in ("TREND", "NEURAL", "VOLUME", "EINSTEIN")}
    r = AG.ablacao({"BTCUSDT": votos}, {"BTCUSDT": (o, c)}, capital=5000.0, lado=L, sintetico=True, n_controle=10, semente=2, B_boot=300)
    com = [v for v in r["conselhos"].values() if "p_holm_familia_da_ablacao" in v]
    assert len(com) == r["n_variantes_na_familia"] >= 5
    assert all(v["p_holm_familia_da_ablacao"] >= v["p_unilateral_vs_caixa"] for v in com)
