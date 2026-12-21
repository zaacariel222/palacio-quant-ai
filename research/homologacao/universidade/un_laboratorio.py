"""Laboratório de comparação da Universidade: MESMOS dados/período/custos do experimento de baixa frequência (reaproveita bf_agentes, bf_estrategias
e bf_motor; não repete o experimento, só acrescenta variantes e métricas por agente). Sinais históricos: apenas os que EXISTEM (cache de
sinais determinísticos; ORACLE/MAGNUS e os demais sem sinal direcional ficam 'sem evidência disponível')."""
import sys
from pathlib import Path

import numpy as np

BF = Path(__file__).resolve().parents[1] / "baixa_frequencia"
sys.path.insert(0, str(BF))
import bf_agentes as AG  # noqa: E402
import bf_analise as AN  # noqa: E402
import bf_estrategias as E  # noqa: E402
import bf_motor as M  # noqa: E402

from palacio.universidade import laboratorio as LB  # noqa: E402

VOZES = AG.VOZES_COM_SINAL + AG.VOZES_EXTRAS_COM_SINAL          # TREND VOLUME EINSTEIN NEURAL LEVELS VISION
LADO = M.CENARIOS["oficial"]
ALFA = 0.05 / (6 + 2)      # Bonferroni sobre a família declarada: 6 remoções individuais + 2 remoções de departamento


def carregar_votos(dados, cache):
    t = dados["BTCUSDT"]["t"]
    i0 = int(np.nonzero(t == AG.T0_SINAIS_MS)[0][0])
    n = len(t) - i0
    ohlc = {a: (dados[a]["o"][i0:], dados[a]["c"][i0:]) for a in ("BTCUSDT", "ETHUSDT")}
    votos = AG.carregar_sinais_reais(VOZES, cache, n_dias=n)
    for a in votos:
        for v in votos[a].values():
            v[-1] = 0                                    # último dia: sem abertura seguinte
    obj = {}
    idx = AG.I0_HORA + 24 * np.arange(n) + 23
    for a in ("BTCUSDT", "ETHUSDT"):
        z = np.load(Path(cache) / f"sinais_{a}.npz")
        obj[a] = z["trend_obj"][idx].copy()
        obj[a][-1] = 0
    return votos, ohlc, obj, n


def _alvo_nucleo(votos_a, obj_a):
    ent = (votos_a["TREND"] == 1) & (obj_a == 0) & (votos_a["VOLUME"] != 2)
    return AG.estado(ent, votos_a["TREND"] == 2)


def _rodar_alvos(ohlc, alvos_por_ativo, capital):
    ativos = list(alvos_por_ativo)
    O = np.stack([ohlc[a][0] for a in ativos], 1)
    C = np.stack([ohlc[a][1] for a in ativos], 1)
    A = np.stack([alvos_por_ativo[a] for a in ativos], 1)
    return E.bolsos(O, C, A, capital, LADO), E.bolsos(O, C, A, capital, 0.0)


def laboratorio(votos, ohlc, obj, departamentos: dict, capital=AN.CAPITAL, b_boot=2000):
    ativos = list(votos)

    def alvos(vz):
        return {a: AG._alvos(votos[a], tuple(vz), "conselho") for a in ativos}

    def rodar(vz):
        al = alvos(vz)
        liq, brt = _rodar_alvos(ohlc, al, capital)
        return al, liq, brt

    variantes = {"completo_6_vozes": tuple(VOZES)}
    for v in VOZES:
        variantes[f"sem_{v}"] = tuple(x for x in VOZES if x != v)
    for d, membros in departamentos.items():
        resto = tuple(x for x in VOZES if x not in membros)
        variantes[f"sem_departamento_{d}"] = resto
        variantes[f"so_departamento_{d}"] = tuple(x for x in VOZES if x in membros)
    res, alv = {}, {}
    for nome, vz in variantes.items():
        if len(vz) < 2:
            res[nome] = {"nota": "menos de 2 vozes: o conselho não decide"}
            continue
        al, liq, brt = rodar(vz)
        res[nome] = (liq, brt, vz)
        alv[nome] = np.concatenate([al[a] for a in ativos])
    saida = {}
    comp_liq, comp_brt, _ = res["completo_6_vozes"]
    retC = LB.retornos_de_equity(list(comp_liq["equity"]))
    eqC = list(comp_liq["equity"])
    for nome, r in res.items():
        if isinstance(r, dict):
            saida[nome] = r
            continue
        liq, brt, vz = r
        eq = list(liq["equity"])
        saida[nome] = {"vozes": list(vz), "retorno_liquido_pct": round(100 * (eq[-1] / eq[0] - 1), 4),
                       "retorno_bruto_pct": round(100 * (brt["equity"][-1] / capital - 1), 4), "operacoes": len(liq["ops"]),
                       "custos_usd": round(liq["custo_total"], 2), "queda_maxima_pct": round(100 * LB.queda_maxima(eq), 2),
                       "exposicao_media_pct": round(100 * float(liq["exposicao_dia"][1:].mean()), 2)}
    # referências no mesmo motor/custos
    n = len(eqC)
    expo = float(comp_liq["exposicao_dia"][1:].mean())
    O = np.stack([ohlc[a][0] for a in ativos], 1)
    C = np.stack([ohlc[a][1] for a in ativos], 1)
    refs = {"so_caixa": E.caixa(n, capital), "comprar_manter_100": E.bh(O, C, capital, LADO),
            "comprar_manter_exposicao_equivalente": E.bh(O, C, capital, LADO, pesos=(expo / 2, expo / 2))}
    nuc = {a: _alvo_nucleo(votos[a], obj[a]) for a in ativos}
    liq_n, brt_n = _rodar_alvos(ohlc, nuc, capital)
    refs["nucleo_deterministico_sem_IA"] = liq_n
    for nome, r in refs.items():
        eq = list(r["equity"])
        saida[nome] = {"retorno_liquido_pct": round(100 * (eq[-1] / eq[0] - 1), 4), "queda_maxima_pct": round(100 * LB.queda_maxima(eq), 2),
                       "operacoes": len(r["ops"]), "custos_usd": round(r["custo_total"], 2),
                       "exposicao_media_pct": round(100 * float(r["exposicao_dia"][1:].mean()), 2)}
        saida[nome]["completo_menos_este_pp"] = round(100 * (eqC[-1] / eqC[0] - eq[-1] / eq[0]), 4)
        saida[nome]["ic_diferenca_diaria"] = LB.ic_diferenca([a - b for a, b in zip(retC, LB.retornos_de_equity(eq))], b=b_boot)
    saida["completo_menos_exposicao_equivalente_nota"] = f"exposição média do completo = {100 * expo:.2f}% (peso fixo por ativo)"
    # métricas marginais por agente (leave-one-out) e por grupo
    marg = {}
    for v in VOZES:
        r = res[f"sem_{v}"]
        liq, brt, _ = r
        m = LB.metricas_marginais(retC, LB.retornos_de_equity(list(liq["equity"])), eqC, list(liq["equity"]), alv["completo_6_vozes"], alv[f"sem_{v}"],
                                  len(comp_liq["ops"]), len(liq["ops"]), b=b_boot, alfa=ALFA)
        m["bruta_pp"] = round(100 * (comp_brt["equity"][-1] - brt["equity"][-1]) / capital, 4)
        marg[v] = m
    grupos = {}
    for d in departamentos:
        liq, brt, _ = res[f"sem_departamento_{d}"] if not isinstance(res[f"sem_departamento_{d}"], dict) else (None, None, None)
        if liq is None:
            grupos[d] = {"nota": "menos de 2 vozes restantes: o conselho não decide"}
            continue
        m = LB.metricas_marginais(retC, LB.retornos_de_equity(list(liq["equity"])), eqC, list(liq["equity"]), alv["completo_6_vozes"],
                                  alv[f"sem_departamento_{d}"], len(comp_liq["ops"]), len(liq["ops"]), b=b_boot, alfa=ALFA)
        grupos[d] = m
    return {"variantes": saida, "marginal_por_agente": marg, "marginal_por_grupo_departamento": grupos,
            "n_dias": int(n - 1), "familia_testes": len(marg) + len(grupos), "alfa_bonferroni": ALFA, "capital_usd": capital,
            "rotulo": "REAL (sinais determinísticos históricos, sem IA), exploratório, 1 janela; IC com Bonferroni sobre a família declarada de 8 comparações"}
