"""Operação financeira (op_): estatística, ausência de vazamento do futuro, corte de dados, motor comum, controle aleatório e coerência dos resultados."""
import hashlib
import importlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
OP = ROOT / "research/homologacao/operacao"
sys.path.insert(0, str(OP))
S = importlib.import_module("op_stat")
D = importlib.import_module("op_dados")
M = importlib.import_module("op_motor")
A = importlib.import_module("op_autopsia")
H = 3600


def velas_sinteticas(n=1600, semente=1, t0=1_735_689_600):
    rng = np.random.default_rng(semente)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.004, n)))
    o = np.concatenate(([100.0], c[:-1]))
    h, l = np.maximum(o, c) * 1.001, np.minimum(o, c) * 0.999
    return {"t0": t0, "t": t0 + H * np.arange(n), "o": o, "h": h, "l": l, "c": c, "v": rng.uniform(1, 2, n)}


# ---------------------------------------------------------------- estatística
def test_auc_casos_conhecidos():
    assert S.auc([1, 2, 3, 4], [0, 0, 1, 1]) == 1.0
    assert S.auc([4, 3, 2, 1], [0, 0, 1, 1]) == 0.0
    assert S.auc([1, 1, 1, 1], [0, 1, 0, 1]) == 0.5               # empates
    assert S.auc([1, 2, 2, 3], [0, 1, 0, 1]) == pytest.approx(0.875)
    assert np.isnan(S.auc([1, 2], [1, 1]))


def test_holm_monotonico_e_conhecido():
    aj = S.holm([0.01, 0.04, 0.03])
    assert aj.tolist() == pytest.approx([0.03, 0.06, 0.06])
    assert all(0 <= x <= 1 for x in S.holm([0.9, 0.99]))


def test_bootstrap_em_blocos_determinista():
    rot = np.repeat(np.arange(10), 5)
    a = list(S.BlocoBoot(rot, 50, 7).amostras())
    b = list(S.BlocoBoot(rot, 50, 7).amostras())
    assert all((x == y).all() for x, y in zip(a, b))
    assert all(len(x) % 5 == 0 for x in a)                         # blocos inteiros


# ---------------------------------------------------------------- causalidade
def test_caracteristicas_de_entrada_nao_leem_o_futuro():
    v = velas_sinteticas()
    e = 1200
    f1 = A.feats_entrada(v, e)
    w = {k: (a.copy() if hasattr(a, "copy") else a) for k, a in v.items()}
    for k in ("o", "h", "l", "c", "v"):
        w[k][e:] = w[k][e:] * 7.3 + 5                               # destrói tudo de e em diante
    assert A.feats_entrada(w, e) == f1
    w2 = {k: (a.copy() if hasattr(a, "copy") else a) for k, a in v.items()}
    w2["c"][e - 1] *= 1.5                                           # mexer na vela e-1 (permitida) muda
    assert A.feats_entrada(w2, e) != f1


def test_caracteristicas_de_checkpoint_so_ate_e_mais_k():
    v = velas_sinteticas()
    e, k = 800, 3
    f1 = A.feats_checkpoint(v, e, k, v["c"][e - 1])
    w = {kk: (a.copy() if hasattr(a, "copy") else a) for kk, a in v.items()}
    for kk in ("o", "h", "l", "c"):
        w[kk][e + k:] *= 3
    assert A.feats_checkpoint(w, e, k, v["c"][e - 1]) == f1


def test_loader_rejeita_vela_reservada(tmp_path):
    linhas = "\n".join(f"{(D.CORTE_S + i * H) * 1000},1,1,1,1,1,0,0,0,0,0,0" for i in range(-2, 2))
    with zipfile.ZipFile(tmp_path / "BTCUSDT-1h-2026-12-15.zip", "w") as z:
        z.writestr("BTCUSDT-1h.csv", linhas)
    with pytest.raises(ValueError, match="reservada"):
        D.ler_candles(str(tmp_path))


def test_loader_le_candles_validos_em_grade(tmp_path):
    linhas = "\n".join(f"{(D.CORTE_S - 5 * H + i * H) * 1000},1,2,0.5,1.5,3,0,0,0,0,0,0" for i in range(5))
    with zipfile.ZipFile(tmp_path / "BTCUSDT-1h-2026-12-15.zip", "w") as z:
        z.writestr("BTCUSDT-1h.csv", linhas)
    v = D.ler_candles(str(tmp_path))["BTCUSDT"]
    assert len(v["c"]) == 5 and v["t"][-1] < D.CORTE_S


# ---------------------------------------------------------------- motor comum
def mundo(n=400):
    v = {"BTCUSDT": velas_sinteticas(n, 1), "ETHUSDT": velas_sinteticas(n, 2)}
    return v


def test_identidade_bruto_menos_custos_e_arredondamento():
    v = mundo()
    tr = [{"ativo": "BTCUSDT", "e": 50, "x": 80, "p_in": float(v["BTCUSDT"]["o"][50]), "p_out": float(v["BTCUSDT"]["o"][80])}]
    r = M.liquidar(tr, v, 10, 10_000.0, 0.05)
    assert r["n_operacoes"] == 1
    assert r["liquido_usd"] == pytest.approx(r["bruto_usd"] - r["custos_usd"])
    nov = 0.05 * 10_000.0
    q = r["liquido_usd"]                                              # só para usar o resultado; a quantidade real vem do nocional
    fill = tr[0]["p_in"] * (1 + M.SLIP)
    qtd = np.floor(nov / fill / M.PASSO["BTCUSDT"] + 1e-9) * M.PASSO["BTCUSDT"]
    assert qtd * fill <= nov + 1e-9 and (qtd + M.PASSO["BTCUSDT"]) * fill > nov - 1e-9
    assert r["custos_usd"] == pytest.approx(qtd * (tr[0]["p_in"] + tr[0]["p_out"]) * M.SLIP + M.TAXA * qtd * (tr[0]["p_in"] * (1 + M.SLIP) + tr[0]["p_out"] * (1 - M.SLIP)))


def test_minimo_da_corretora_recusa_e_piso_eleva():
    v = mundo()
    tr = [{"ativo": "ETHUSDT", "e": 50, "x": 80, "p_in": 100.0, "p_out": 101.0}]
    r1 = M.liquidar(tr, v, 10, 90.91, 0.05, min_notional=5.0)       # 5% de 90,91 = 4,55 < 5
    assert r1["n_operacoes"] == 0 and r1["recusadas"]["minimo"] == 1
    r2 = M.liquidar(tr, v, 10, 90.91, 0.05, min_notional=5.0, politica="piso")   # 5,0 cabe em 10% (9,09)
    assert r2["n_operacoes"] == 1
    r3 = M.liquidar(tr, v, 10, 90.91, 0.05, min_notional=10.0, politica="piso")  # 10 > 9,09: recusa
    assert r3["n_operacoes"] == 0


def test_limites_de_risco_uma_posicao_por_ativo_e_caixa():
    v = mundo()
    t = lambda e, x: {"ativo": "BTCUSDT", "e": e, "x": x, "p_in": 100.0, "p_out": 100.0}
    r = M.liquidar([t(50, 100), t(60, 90)], v, 10, 10_000.0, 0.05)
    assert r["n_operacoes"] == 1 and r["recusadas"]["limite"] == 1
    r = M.liquidar([t(50, 100)], v, 10, 10_000.0, 0.5)               # 50% > limite de 10%
    assert r["n_operacoes"] == 0
    r = M.liquidar([t(50, 100)], v, 10, 10_000.0, 0.5, limites=False)
    assert r["n_operacoes"] == 1


def test_liquidacao_final_cobra_saida_e_caixa_fica_em_zero():
    v = mundo()
    n = len(v["BTCUSDT"]["c"])
    r = M.liquidar([{"ativo": "BTCUSDT", "e": 20, "x": n, "p_in": 100.0, "p_out": 100.0}], v, 10, 10_000.0, 0.05)
    assert r["liquido_usd"] < 0 and r["custos_usd"] > 0              # preço igual: perde só custos (ida e volta)
    assert r["patrimonio_final"] == pytest.approx(10_000.0 + r["liquido_usd"])
    assert M.liquidar([], v, 10, 10_000.0, 0.05)["liquido_usd"] == 0.0


def test_controle_aleatorio_mesma_duracao_sem_sobreposicao_e_deterministico():
    v = mundo(3000)
    ops = [{"ativo": "BTCUSDT" if i % 2 else "ETHUSDT", "e": 100 + 30 * i, "x": 100 + 30 * i + 5 + i % 7} for i in range(40)]
    g1 = list(M.sorteios_G(ops, v, 20, 3, 5))
    g2 = list(M.sorteios_G(ops, v, 20, 3, 5))
    assert g1 == g2
    for tr in g1:
        assert len(tr) == 40
        assert sorted(t["x"] - t["e"] for t in tr if t["ativo"] == "BTCUSDT") == sorted(o["x"] - o["e"] for o in ops if o["ativo"] == "BTCUSDT")
        for a in ("BTCUSDT", "ETHUSDT"):
            iv = sorted((t["e"], t["x"]) for t in tr if t["ativo"] == a)
            assert all(b[0] >= a_[1] for a_, b in zip(iv, iv[1:]))
        assert all(t["e"] >= 20 and t["x"] <= 2999 for t in tr)
    assert g1[0] != g1[1]


def test_estrategias_sem_vazamento_C_e_D():
    v = mundo(1200)
    a = M.trades_C(v, 100)
    b = M.trades_D(v, 300, dias=5)
    w = {k: {kk: (x.copy() if hasattr(x, "copy") else x) for kk, x in d.items()} for k, d in v.items()}
    for k in w:
        for kk in ("o", "h", "l", "c"):
            w[k][kk][1000:] *= 2.0                                    # só o futuro distante muda
    a2, b2 = M.trades_C(w, 100), M.trades_D(w, 300, dias=5)
    assert [t for t in a if t["x"] < 1000] == [t for t in a2 if t["x"] < 1000]
    assert [t for t in b if t["x"] < 1000] == [t for t in b2 if t["x"] < 1000]


# ---------------------------------------------------------------- resultados e pré-registro
DADOS = ROOT / "docs/homologacao/dados"


def test_pre_registro_nao_foi_alterado():
    doc = (ROOT / "docs/homologacao/PRE_REGISTRO_AUTOPSIA.md").read_bytes().replace(b"\r\n", b"\n")
    esperado = (DADOS / "op_pre_registro.sha256").read_text().split()[0]
    assert hashlib.sha256(doc).hexdigest() == esperado


@pytest.mark.skipif(not (DADOS / "op_autopsia.json").exists(), reason="resultados ainda nao gerados")
def test_autopsia_coerente_com_o_registro():
    r = json.loads((DADOS / "op_autopsia.json").read_text("utf-8"))
    assert r["n_operacoes"] == 429 and r["conferencia"]["liquido"] == -743.51 and r["conferencia"]["bruto"] == -135.58
    d = r["Q1_entradas"]["decomposicao_bruto_usd_h24"]
    soma = d["deriva_acaso"]["valor"] + d["selecao_de_entrada"]["valor"] + d["saida_vs_segurar_24h"]["valor"]
    assert soma == pytest.approx(-135.58, abs=0.05) and d["soma_confere_bruto"] == pytest.approx(-135.58, abs=0.01)
    assert r["ultima_vela_usada"] < D.CORTE_S
    assert r["motivo_parseado"] == 429


@pytest.mark.skipif(not (DADOS / "op_comparacao.json").exists(), reason="resultados ainda nao gerados")
def test_comparacao_motor_reproduz_o_registro_e_G_tem_giro_igual():
    r = json.loads((DADOS / "op_comparacao.json").read_text("utf-8"))
    v = r["validacao_motor_registro"]
    assert v["liquido"] == pytest.approx(-743.51, abs=0.05) and v["bruto"] == pytest.approx(-135.58, abs=0.05)
    for c in r["celulas"]:
        g = c["res"]["G"]
        assert g["sorteios"] >= 1000
        if c["res"]["A"]["n_recusadas"] == 0:
            assert g["n_operacoes_media"] == pytest.approx(429, abs=0.5)
        assert c["res"]["F"]["liquido_usd"] == 0.0


def test_codigo_op_nao_usa_rede_nem_periodo_reservado():
    proibidos = ("import requests", "urllib", "socket", "http.client", "24t-HOLD" + "OUT")
    for p in OP.glob("op_*.py"):
        t = p.read_text("utf-8")
        assert not any(x in t for x in proibidos), p
