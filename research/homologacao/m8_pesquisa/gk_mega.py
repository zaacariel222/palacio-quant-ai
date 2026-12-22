"""Missão 4 (PRE_REGISTRO_M8.md §4): Mega Brain (A/C) contra arquitetura simplificada de 6 módulos (B), referência simples (D) e caixa (E).
Sem IA paga. A (24 agentes com IA) não é reconstruível: só o resultado real do sistema original é citado. C = conselho determinístico reconstruído do cache local."""
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent / "baixa_frequencia"))
import bf_agentes as AG  # noqa: E402
import bf_analise as AN  # noqa: E402
import bf_estatistica as ES  # noqa: E402
import bf_estrategias as E  # noqa: E402
import bf_motor as M  # noqa: E402

SEMENTE = 20261223
SMA_REGIME = 200
ALVO_VOL = 0.40
BANDA = 0.10
JANELA_RISCO = 30
DISJUNTOR = -0.25
CAPITAL = AN.CAPITAL
ATIVOS = ("BTCUSDT", "ETHUSDT")
FAMILIA = ("T1 B-D1 (W1)", "T2 B-D1 (W2)", "T3 C-D1 (W2)", "T4 B-C (W2)", "T5 B-bh_equiv (W1)")
ALFA = 0.05
N_TESTES = (164, 300)
MODULOS_B = ("M1 dados (candles diários fechados)", "M2 sinal de tendência (ret30 > 0)", "M3 filtro de regime (close > SMA200)",
             "M4 dimensionamento (min(1, 40%/vol20), banda 10 pp)", "M5 risco independente (disjuntor de preço: queda > 25% da máxima de 30 d)",
             "M6 execução simulada (abertura de d+1, custos)")
T0_W2 = AG.T0_SINAIS_MS


def sma(c, n):
    c = np.asarray(c, float)
    out = np.full(len(c), np.nan)
    if len(c) >= n:
        cs = np.concatenate([[0.0], np.cumsum(c)])
        out[n - 1:] = (cs[n:] - cs[:-n]) / n
    return out


def max_movel(c, n):
    c = np.asarray(c, float)
    out = np.full(len(c), np.nan)
    if len(c) >= n:
        out[n - 1:] = np.lib.stride_tricks.sliding_window_view(c, n).max(axis=1)
    return out


def alvo_b(c):
    """Alvo do bolso de B no fechamento de d (só usa fechamentos <= d)."""
    c = np.asarray(c, float)
    s2 = E.alvo_lf1(c)                                                     # M2
    s3 = (c > np.nan_to_num(sma(c, SMA_REGIME), nan=np.inf)).astype(float)  # M3 (sem SMA200 => fora)
    tam = np.nan_to_num(E.tamanho_vol(c, ALVO_VOL), nan=0.0)               # M4
    mx = max_movel(c, JANELA_RISCO)
    with np.errstate(invalid="ignore"):
        disparo = (np.nan_to_num(c / mx - 1, nan=0.0) < DISJUNTOR).astype(float)   # M5
    return s2 * s3 * tam * (1 - disparo)


def indice_w2(t):
    i = np.nonzero(np.asarray(t) == T0_W2)[0]
    assert len(i) == 1, "início de W2 (2025-03-01) ausente"
    return int(i[0])


def montar(dados, i0):
    t = dados["BTCUSDT"]["t"][i0:]
    O = np.stack([dados[a]["o"][i0:] for a in ATIVOS], 1)
    C = np.stack([dados[a]["c"][i0:] for a in ATIVOS], 1)
    return t, O, C


def alvos(dados, i0):
    cb, ce = dados["BTCUSDT"]["c"], dados["ETHUSDT"]["c"]
    return {"B": np.stack([alvo_b(cb), alvo_b(ce)], 1)[i0:], "D1": np.stack([E.alvo_lf1(cb), E.alvo_lf1(ce)], 1)[i0:]}


def conselho(dados, i0, pasta_cache, vozes, lado):
    """C: conselho determinístico (regra de bf_agentes) com sinais reais do cache local, a partir de i0 (= W2)."""
    t = dados["BTCUSDT"]["t"]
    n = len(t) - i0
    ohlc = {a: (dados[a]["o"][i0:], dados[a]["c"][i0:]) for a in ATIVOS}
    votos = AG.carregar_sinais_reais(tuple(vozes), pasta_cache, n_dias=n)
    for a in votos:
        for v in votos[a].values():
            v[-1] = 0                                                       # último dia: decisão inexecutável
    res, _, _ = AG._rodar(votos, ohlc, tuple(vozes), "conselho", CAPITAL, lado)
    return res


def _metr(res, t, cen):
    m = AN.metricas(res, t, cen)
    return {k: m[k] for k in ("retorno_liquido_pct", "retorno_anualizado_pct", "queda_maxima_pct", "sharpe", "sortino", "operacoes", "exposicao_media_pct",
                              "custos_totais_usd", "nocional_negociado_usd", "meses_positivos", "meses_negativos", "resultado_usd")}


def _dif(a, b, idx):
    d = a - b
    return ES.resumo_ic(ES.boot_media(d, idx), d.mean())


def janela(dados, i0, pasta_cache=None, B=ES.B):
    t, O, C = montar(dados, i0)
    al = alvos(dados, i0)
    n = len(t)
    lado = M.CENARIOS["oficial"]
    r = {"B": E.bolsos(O, C, al["B"], CAPITAL, lado, banda=BANDA), "D1": E.bolsos(O, C, al["D1"], CAPITAL, lado)}
    r["D2_bh_50_50"] = E.bh(O, C, CAPITAL, lado)
    r["E_caixa"] = E.caixa(n, CAPITAL)
    r["bh_equiv_B"] = E.bh(O, C, CAPITAL, lado, pesos=(AN.exposicao_media(r["B"]) / 2,) * 2)
    if pasta_cache is not None:
        r["C"] = conselho(dados, i0, pasta_cache, AG.VOZES_COM_SINAL, lado)
    tab = {k: _metr(v, t, "oficial") for k, v in r.items()}
    bruto = {}
    for k, ar, ban in (("B", al["B"], BANDA), ("D1", al["D1"], None)):
        g = E.bolsos(O, C, ar, CAPITAL, 0.0, banda=ban)
        bruto[k] = 100 * (g["equity"][-1] / CAPITAL - 1)
    if "C" in r:
        bruto["C"] = 100 * (conselho(dados, i0, pasta_cache, AG.VOZES_COM_SINAL, 0.0)["equity"][-1] / CAPITAL - 1)
    ret = {k: AN.retornos(v) for k, v in r.items()}
    idx = ES.indices_bootstrap(n - 1, B, seed=SEMENTE)
    return {"t": t, "n": n, "res": r, "tabela": tab, "bruto_pct": bruto, "ret": ret, "idx": idx}


def inferencia(w1, w2):
    """Família de 5 testes (Holm) da Missão 4, fixada no pré-registro."""
    brutos = {}
    brutos["T1 B-D1 (W1)"] = _dif(w1["ret"]["B"], w1["ret"]["D1"], w1["idx"])
    brutos["T2 B-D1 (W2)"] = _dif(w2["ret"]["B"], w2["ret"]["D1"], w2["idx"])
    brutos["T3 C-D1 (W2)"] = _dif(w2["ret"]["C"], w2["ret"]["D1"], w2["idx"])
    brutos["T4 B-C (W2)"] = _dif(w2["ret"]["B"], w2["ret"]["C"], w2["idx"])
    brutos["T5 B-bh_equiv (W1)"] = _dif(w1["ret"]["B"], w1["ret"]["bh_equiv_B"], w1["idx"])
    aj = ES.holm([brutos[k]["p_unilateral"] for k in FAMILIA])
    holm = {k: {"p_bruto": brutos[k]["p_unilateral"], "p_holm": q} for k, q in zip(FAMILIA, aj)}
    extra = {"B_vs_caixa_W1": _dif(w1["ret"]["B"], np.zeros(w1["n"] - 1), w1["idx"]), "B_vs_caixa_W2": _dif(w2["ret"]["B"], np.zeros(w2["n"] - 1), w2["idx"]),
             "D1_vs_bh_equiv_B_W1": _dif(w1["ret"]["D1"], w1["ret"]["bh_equiv_B"], w1["idx"]),
             "C_vs_caixa_W2": _dif(w2["ret"]["C"], np.zeros(w2["n"] - 1), w2["idx"])}
    dsr = {"B_W1": {f"N={k}": ES.sharpe_deflacionado(w1["ret"]["B"], k) for k in N_TESTES}, "D1_W1": {f"N={k}": ES.sharpe_deflacionado(w1["ret"]["D1"], k) for k in N_TESTES}}
    return {"testes": brutos, "holm": holm, "descritivos_fora_do_holm": extra, "sharpe_deflacionado": dsr}


def regras(inf):
    ic, h = inf["testes"], inf["holm"]
    b = bool(ic["T1 B-D1 (W1)"]["ic95"][0] > 0 and h["T1 B-D1 (W1)"]["p_holm"] < ALFA and ic["T2 B-D1 (W2)"]["observado"] > 0)
    c = bool(ic["T3 C-D1 (W2)"]["ic95"][0] > 0 and h["T3 C-D1 (W2)"]["p_holm"] < ALFA)
    return {"B_justifica_complexidade_sobre_D": b, "C_conselho_deterministico_justifica_complexidade": c, "A_coletividade_com_IA_justifica_custo": "NÃO VERIFICADO"}
