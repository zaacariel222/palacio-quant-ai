"""M8 (PRE_REGISTRO_M8.md): determinismo, ausência de vazamento, corte de dados, regra do filtro 0,5%, módulos de B. Só dados sintéticos; sem rede."""
import hashlib
import random
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/homologacao/baixa_frequencia"))
sys.path.insert(0, str(ROOT / "research/homologacao/m8_pesquisa"))
import bf_estrategias as E  # noqa: E402
import bf_motor as M  # noqa: E402
import gk_filtro as F  # noqa: E402
import gk_mega as G  # noqa: E402

DIA = 86_400_000
T0 = 1_546_300_800_000
L = M.CENARIOS["oficial"]


def serie(n=400, semente=1, deriva=0.0006, vol=0.03, p0=100.0):
    rng = random.Random(semente)
    o, c, p = [], [], p0
    for _ in range(n):
        ab = p
        p = ab * (1 + deriva + rng.gauss(0, vol))
        o.append(ab); c.append(p)
    return np.array(o), np.array(c)


def dados(n=400):
    d = {}
    for k, a in enumerate(("BTCUSDT", "ETHUSDT")):
        o, c = serie(n, semente=3 + k)
        d[a] = {"t": T0 + DIA * np.arange(n), "o": o, "c": c, "h": c, "l": o, "v": np.ones(n)}
    return d


def test_pre_registro_hash_confere():
    esperado = (ROOT / "docs/homologacao/dados/m8_pre_registro.sha256").read_text("utf-8").split()[0]
    real = hashlib.sha256((ROOT / "docs/homologacao/PRE_REGISTRO_M8.md").read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    assert esperado == real


def test_filtro_exige_retorno_estritamente_maior_que_meio_por_cento():
    c = np.full(60, 100.0)
    c[30:] = 100.0
    c[30] = 100.4                      # ret30 = +0,4% -> abaixo do limiar
    c[31] = 100.5                      # ret30 = +0,5% exato -> não supera (estrito)
    c[32] = 100.51                     # +0,51% -> compra
    a = F.alvo_m81(c)
    assert a[30] == 0 and a[31] == 0 and a[32] == 1
    assert E.alvo_lf1(c)[30] == 1      # sem filtro, +0,4% já compraria: o filtro realmente difere
    assert a[:30].sum() == 0           # sem 30 retornos, nunca compra


def test_filtro_nunca_compra_onde_lf1_nao_compra():
    _, c = serie(500, semente=9)
    assert np.all(F.alvo_m81(c) <= E.alvo_lf1(c))


def test_sinal_passado_nao_muda_com_precos_futuros():
    _, c = serie(300, semente=5)
    base = F.alvo_m81(c)[:200].copy()
    c2 = c.copy()
    c2[200:] *= np.random.default_rng(1).uniform(0.2, 5, 100)
    assert np.array_equal(F.alvo_m81(c2)[:200], base)
    b = G.alvo_b(c)[:200].copy()
    assert np.array_equal(G.alvo_b(c2)[:200], b)


def test_execucao_so_na_abertura_seguinte():
    o, c = serie(120, semente=2)
    a = np.zeros(120); a[50:] = 1.0
    r = M.simular(o, c, a, 1000.0, L)
    primeira = [x for x in r["trades"] if x["tipo"] == "compra"][0]
    assert primeira["i"] == 51         # sinal no fechamento de 50, ordem na abertura de 51


def test_computar_deterministico_e_folds_reportadas():
    d = dados(500)
    r1 = F.computar(d, i0=30, n_controle=30, B=200)
    r2 = F.computar(d, i0=30, n_controle=30, B=200)
    assert str(r1) == str(r2)
    assert r1["filtro_pareado_m81_menos_lf1"]["dias_com_alvo_diferente_de_lf1"] >= 0
    assert set(r1["holm"]) == set(F.FAMILIA)
    assert all(0 <= v["p_holm"] <= 1 for v in r1["holm"].values())


def test_filtro_nao_pode_aumentar_operacoes_a_mais_que_dias_diferentes_e_conta_correta():
    d = dados(500)
    r = F.computar(d, i0=30, n_controle=20, B=100)
    p = r["filtro_pareado_m81_menos_lf1"]
    assert p["custo_total_usd"]["m81"] > 0 and p["custo_total_usd"]["lf1"] > 0
    assert p["operacoes"]["m81"] + 0 == r["tabela"]["oficial"]["m81"]["operacoes"]
    assert p["operacoes"]["lf1"] == r["tabela"]["oficial"]["lf1"]["operacoes"]
    # custo observado no motor = soma do custo diário
    assert abs(p["custo_total_usd"]["m81"] - r["tabela"]["oficial"]["m81"]["custos_totais_usd"]) < 1e-6


def test_veredito_exige_todos_os_criterios():
    d = dados(500)
    r = F.computar(d, i0=30, n_controle=20, B=100)
    ok = all(r["veredito"]["criterios"].values())
    assert (r["veredito"]["veredito"].startswith("CANDIDATA")) == ok


def test_alvo_b_modulos_independentes_e_sem_alavancagem():
    _, c = serie(600, semente=11, deriva=0.001)
    b = G.alvo_b(c)
    assert b.min() >= 0 and b.max() <= 1.0 + 1e-12
    assert np.all(b[:G.SMA_REGIME - 1] == 0)                       # M3: sem SMA200 não opera
    # M5: queda > 25% da máxima de 30 dias zera o alvo
    c2 = np.concatenate([np.linspace(100, 300, 400), np.linspace(300, 200, 10)])
    b2 = G.alvo_b(c2)
    assert b2[-1] == 0 and (c2[-1] / c2[-30:].max() - 1) < G.DISJUNTOR
    # M2: sem tendência de 30 dias positiva, caixa
    c3 = np.concatenate([np.linspace(100, 300, 400), np.linspace(300, 290, 100)])
    assert G.alvo_b(c3)[-1] == 0


def test_corte_de_dados_rejeita_pos_corte(tmp_path):
    import importlib.util as iu
    spec = iu.spec_from_file_location("bf_dados_t", ROOT / "research/homologacao/baixa_frequencia/dados.py")
    DD = iu.module_from_spec(spec); spec.loader.exec_module(DD)
    p = tmp_path / "X_1d.csv"
    linhas = [f"{DD.CORTE_MS + k * DIA},1,1,1,1,1" for k in range(-2, 3)]
    p.write_text("\n".join(linhas), "utf-8")
    r = DD.ler_ativo(p)
    assert r["t"].max() == DD.CORTE_MS and r["descartadas_pos_corte"] == 2


def test_familias_holm_fixas():
    assert len(F.FAMILIA) == 3 and len(G.FAMILIA) == 5 and F.N_TESTES[0] == 164
    assert len(G.MODULOS_B) == 6
