"""Missão 5 (pré-registro `PRE_REGISTRO_M5.md`): ausência de vazamento, custo, corte de dados, determinismo, aprovação exige os 6 critérios.
Só dados sintéticos e rede mockada; nenhum dado real é lido e nenhuma rede é usada."""
import math
import random
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/homologacao/baixa_frequencia"))
sys.path.insert(0, str(ROOT / "research/homologacao/rentabilidade_m5"))
import bf_estrategias as E  # noqa: E402
import bf_motor as M  # noqa: E402
import m5_analise as AN5  # noqa: E402
import m5_estrategias as S  # noqa: E402
import m5_funding as F  # noqa: E402

DIA = 86_400_000
T0 = 1_546_300_800_000                    # 2019-01-01 00:00 UTC
CORTE = 1_797_206_400_000                 # 2026-12-14 00:00 UTC (último candle diário aceito)
FIM_FUNDING = 1_797_292_799_999           # 2026-12-14 23:59:59.999 UTC
L = M.CENARIOS["oficial"]


def serie(n=500, semente=1, deriva=0.0006, vol=0.03, p0=100.0):
    rng = random.Random(semente)
    o, c, v, p = [], [], [], p0
    for _ in range(n):
        ab = p
        p = ab * (1 + deriva + rng.gauss(0, vol))
        o.append(ab); c.append(p); v.append(1000 * (1 + abs(rng.gauss(0, 0.5))))
    return np.array(o), np.array(c), np.array(v)


def dados_sinteticos(n=500):
    d = {}
    for k, a in enumerate(("BTCUSDT", "ETHUSDT")):
        o, c, v = serie(n, semente=3 + k, deriva=0.0005 + 0.0002 * k)
        d[a] = {"t": T0 + np.arange(n) * DIA, "o": o, "h": np.maximum(o, c), "l": np.minimum(o, c), "c": c, "v": v, "descartadas_pos_corte": 0}
    return d


# ------------------------------------------------------------------ M5-2 momentum ponderado por volume
def test_vwm30_volume_constante_e_media_dos_retornos():
    c = 100 * np.cumprod(1 + np.linspace(-0.01, 0.02, 80))
    v = np.full(80, 5.0)
    r = c[1:] / c[:-1] - 1
    vw = S.vwm30(c, v)
    assert np.isnan(vw[:30]).all()
    assert vw[40] == pytest.approx(r[40 - 30:40].mean(), rel=1e-12)       # r_i de i = d-29..d, i.e. r[i-1]


def test_vwm30_pondera_pelo_volume():
    n = 40
    c = np.full(n, 100.0)
    v = np.ones(n)
    c[35] = 110.0                                                           # um dia de +10% ...
    c[36:] = 110.0
    base = S.vwm30(c, v)[39]
    v2 = v.copy(); v2[35] = 50.0                                           # ... com 50x o volume pesa muito mais
    assert S.vwm30(c, v2)[39] > 5 * base


def test_m52_sinal_so_positivo_quando_vwm_positivo():
    c = 100 * np.cumprod(1 + np.full(60, 0.01)); v = np.ones(60)
    assert S.alvo_m52(c, v)[45] == 1.0
    c2 = 100 * np.cumprod(1 - np.full(60, 0.01))
    assert S.alvo_m52(c2, v)[45] == 0.0
    assert (S.alvo_m52(c, v)[:30] == 0).all()                             # sem 30 retornos: caixa


# ------------------------------------------------------------------ M5-3 combinação tendência + reversão
def test_m53_valores_possiveis_e_pesos():
    c = np.concatenate([100 * np.cumprod(1 + np.full(40, 0.01))])
    a = S.alvo_m53(c)
    assert a[35] == 0.5                                                    # tendência de alta, sem queda de 5 dias: só s_mom
    c2 = np.concatenate([100 * np.cumprod(1 + np.full(40, 0.01)), 100 * 1.01 ** 40 * np.array([0.995, 0.99, 0.985, 0.98, 0.975])])
    a2 = S.alvo_m53(c2)
    assert a2[44] == 1.0                                                   # alta de 30 d e queda de 5 d: ambos
    c3 = 100 * np.cumprod(1 + np.full(50, -0.01))
    assert S.alvo_m53(c3)[45] == 0.5                                       # baixa: só s_rev
    assert set(np.unique(S.alvo_m53(dados_sinteticos(300)["BTCUSDT"]["c"]))) <= {0.0, 0.5, 1.0}


def test_m53_correlacao_sinais_diagnostico():
    c = dados_sinteticos(400)["BTCUSDT"]["c"]
    rho = S.correlacao_sinais(c)
    assert -1.0 <= rho <= 1.0


# ------------------------------------------------------------------ sem vazamento
@pytest.mark.parametrize("nome", ["m52", "m53"])
def test_sem_vazamento_alterar_o_futuro_nao_muda_o_passado(nome):
    d = dados_sinteticos(400)
    c, v = d["BTCUSDT"]["c"].copy(), d["BTCUSDT"]["v"].copy()
    f = (lambda c_, v_: S.alvo_m52(c_, v_)) if nome == "m52" else (lambda c_, v_: S.alvo_m53(c_))
    base = f(c, v)
    c2, v2 = c.copy(), v.copy()
    c2[250:] *= 3.0; v2[250:] *= 9.0                                     # perturba só o futuro (a partir de 250)
    novo = f(c2, v2)
    assert np.array_equal(base[:250], novo[:250])
    assert np.array_equal(f(c[:300], v[:300]), base[:300])               # truncar o futuro não muda decisões passadas


def test_funding_filtro_sem_vazamento_e_janela_estritamente_anterior():
    n = 60
    t = T0 + np.arange(n) * DIA
    # liquidações de 8 h; taxa = 0.0001 até o fim do dia 40; muito alta a partir do início do dia 41
    ft = np.arange(T0, T0 + n * DIA, DIA // 3)
    fr = np.where(ft < T0 + 41 * DIA, 0.0001, 0.01)
    fm = S.fm7(t, ft, fr)
    assert np.isnan(fm[:5]).all()
    assert fm[40] == pytest.approx(0.0001)                               # o dia 40 fecha em t[41]; a liquidação de t[41] NÃO entra
    assert fm[41] > 0.0001
    # sem vazamento: alterar o funding depois do fechamento do dia 40 não muda fm[:41]
    fr2 = fr.copy(); fr2[ft >= T0 + 41 * DIA] = 0.5
    assert np.array_equal(S.fm7(t, ft, fr2)[:41], fm[:41], equal_nan=True)


def test_m54_bloqueia_com_funding_acima_do_limiar():
    c = 100 * np.cumprod(1 + np.full(60, 0.01))
    fm = np.full(60, 0.0001); fm[45:] = 0.0005
    a = S.alvo_m54(c, fm)
    assert a[44] == 1.0 and a[45] == 0.0
    fm[50] = np.nan                                                       # funding ausente: não bloqueia (pré-registro)
    assert S.alvo_m54(c, fm)[50] == 1.0
    fmn = np.full(60, np.nan)
    assert (S.alvo_m54(c, fmn)[35:] == E.alvo_lf1(c)[35:]).all()


# ------------------------------------------------------------------ custo
def test_custo_reduz_resultado_e_e_somado():
    d = dados_sinteticos(400)
    t, O, C = AN5.montar(d, 30)
    al = np.stack([S.alvo_m53(d[a]["c"]) for a in ("BTCUSDT", "ETHUSDT")], 1)[30:]
    r0 = E.bolsos(O, C, al, 10_000.0, 0.0)
    r1 = E.bolsos(O, C, al, 10_000.0, L)
    r2 = E.bolsos(O, C, al, 10_000.0, M.CENARIOS["estresse"])
    assert r0["equity"][-1] > r1["equity"][-1] > r2["equity"][-1]
    assert r1["custo_total"] == pytest.approx(L * r1["notional"], rel=1e-9)
    assert r0["custo_total"] == 0.0


def test_cenarios_de_custo_iguais_ao_pre_registro():
    assert M.CENARIOS == {"baixo": 0.00075 + 0.0002, "oficial": 0.0015, "elevado": 0.002, "estresse": 0.0035}


# ------------------------------------------------------------------ corte de dados (funding)
def test_funding_recusa_host_e_rota_fora_da_lista():
    assert F.url("BTCUSDT", T0).startswith("https://fapi.binance.com/fapi/v1/fundingRate?")
    for ruim in ("https://evil.example/fapi/v1/fundingRate?a=1", "http://fapi.binance.com/fapi/v1/fundingRate?a=1",
                 "https://fapi.binance.com/fapi/v1/order?a=1", "https://api.binance.com/fapi/v1/fundingRate?a=1"):
        with pytest.raises(F.UrlProibida):
            F.validar_url(ruim)


def test_funding_end_time_nunca_passa_do_corte():
    assert F.FIM_MS == FIM_FUNDING
    assert f"endTime={FIM_FUNDING}" in F.url("ETHUSDT", T0)
    with pytest.raises(F.UrlProibida):
        F.validar_url(F.url("ETHUSDT", T0).replace(f"endTime={FIM_FUNDING}", f"endTime={FIM_FUNDING + 1}"))


def test_funding_descarta_registros_apos_o_corte():
    reg = [{"fundingTime": FIM_FUNDING - 10, "fundingRate": "0.0001"}, {"fundingTime": FIM_FUNDING + 1, "fundingRate": "0.0001"},
           {"fundingTime": CORTE + 5 * DIA, "fundingRate": "0.5"}]
    assert [r["fundingTime"] for r in F.filtrar_corte(reg)] == [FIM_FUNDING - 10]


def test_funding_baixar_com_rede_mockada_respeita_limites():
    chamadas, dormiu = [], []

    def fetch(u):
        chamadas.append(u)
        ini = int(u.split("startTime=")[1].split("&")[0])
        return [{"symbol": "BTCUSDT", "fundingTime": ini + k * (DIA // 3), "fundingRate": "0.0001"} for k in range(1000)]

    reg = F.baixar("BTCUSDT", fetch=fetch, dormir=dormiu.append, ate_ms=T0 + 300 * DIA, inicio_ms=T0)
    assert 1 <= len(chamadas) <= F.MAX_REQUISICOES
    assert all(r["fundingTime"] <= FIM_FUNDING for r in reg)
    assert len(dormiu) >= len(chamadas) - 1 and all(x >= 1.0 for x in dormiu)       # <= 1 requisição por segundo


def test_funding_falha_vira_indisponivel_e_nao_repete():
    chamadas = []

    def fetch(u):
        chamadas.append(u)
        raise OSError("HTTP 451")

    with pytest.raises(F.FundingIndisponivel):
        F.baixar("BTCUSDT", fetch=fetch, dormir=lambda s: None, ate_ms=T0 + DIA * 30, inicio_ms=T0)
    assert len(chamadas) == 1


def test_funding_cobertura_insuficiente_nao_executa():
    ft = np.arange(T0, T0 + 100 * DIA, DIA // 3)
    assert F.cobertura(ft, T0, T0 + 100 * DIA) >= 0.99
    assert F.cobertura(ft[: len(ft) // 2], T0, T0 + 100 * DIA) < 0.8


# ------------------------------------------------------------------ determinismo
def test_analise_deterministica_bit_a_bit():
    d = dados_sinteticos(420)
    a = AN5.analisar(d, ("m52", "m53"), i0=30, n_controle=40, B=200)
    b = AN5.analisar(d, ("m52", "m53"), i0=30, n_controle=40, B=200)
    assert AN5.serializar(a) == AN5.serializar(b)


def test_sementes_declaradas():
    assert AN5.SEMENTE == 20261222 and AN5.N_TESTES == (154, 300) and AN5.FAMILIA_TESTES == 6


# ------------------------------------------------------------------ aprovação exige os 6 critérios
CRIT = ("1_retorno_liquido_oficial_positivo", "2_ic_inferior_dif_vs_bh_equiv_positivo_e_holm_vs_caixa", "3_drawdown_menor_ou_igual_ao_bh_50_50",
        "4_retorno_cenario_elevado_positivo", "5_regimes_e_folds", "6_percentil_controle_aleatorio_ge_95")


def test_aprovacao_exige_os_seis_criterios():
    assert AN5.veredito_de({k: True for k in CRIT}).startswith("CANDIDATA A TESTE PROSPECTIVO")
    for k in CRIT:
        c = {x: True for x in CRIT}; c[k] = False
        assert AN5.veredito_de(c) == "REPROVADA", k
    assert AN5.veredito_de({k: True for k in CRIT[:5]}) == "REPROVADA"      # critério ausente = reprovada


def test_holm_usa_familia_fixa_de_seis_mesmo_sem_funding():
    p = AN5.holm_familia({"m52 vs caixa": 0.001, "m52 vs bh_equiv": 0.01, "m53 vs caixa": 0.002, "m53 vs bh_equiv": 0.5})
    assert set(p) == {"m52 vs caixa", "m52 vs bh_equiv", "m53 vs caixa", "m53 vs bh_equiv", "m54 vs caixa", "m54 vs bh_equiv"}
    assert p["m54 vs caixa"]["p_bruto"] == 1.0 and p["m54 vs caixa"]["p_holm"] == 1.0
    assert p["m52 vs caixa"]["p_holm"] == pytest.approx(min(1, 6 * 0.001))   # menor p multiplicado por 6, não por 4


def test_resultado_completo_tem_todos_os_campos_e_benchmarks():
    d = dados_sinteticos(420)
    r = AN5.analisar(d, ("m52", "m53"), i0=30, n_controle=30, B=200)
    for h in ("m52", "m53"):
        assert h in r["veredito"] and set(CRIT) <= set(r["veredito"][h]["criterios"])
    of = r["tabela"]["oficial"]
    for k in ("caixa", "bh_50_50", "bh_equiv_m52", "bh_equiv_m53", "lf1", "sma"):
        assert k in of
    assert of["caixa"]["retorno_liquido_pct"] == 0.0
    assert r["controle_aleatorio"]["m52"] is not None
    assert r["bootstrap"]["semente"] == 20261222
