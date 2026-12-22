"""Missão 2 (PRE_REGISTRO_M8.md): M8-1 = TSMOM de 30 dias com limiar +0,5% (parâmetros únicos, sem varredura).
Reutiliza motor, comparadores e estatística de baixa_frequencia (importados, não copiados). Só dados até o fechamento de d (sem vazamento)."""
import math
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent / "baixa_frequencia"))
import bf_analise as AN  # noqa: E402
import bf_estatistica as ES  # noqa: E402
import bf_estrategias as E  # noqa: E402
import bf_motor as M  # noqa: E402

SEMENTE = 20261223
L_MOM = 30
LIMIAR = 0.005
N_TESTES = (164, 300)
ALFA = 0.05
CAPITAL = AN.CAPITAL
ATIVOS = ("BTCUSDT", "ETHUSDT")
FAMILIA = ("m81 vs caixa", "m81 vs bh_equiv", "m81 vs lf1")
CRITERIOS = ("1_retorno_liquido_oficial_positivo", "2_ic_inferior_dif_vs_bh_equiv_positivo_e_holm_vs_caixa", "3_drawdown_menor_ou_igual_ao_bh_50_50",
             "4_retorno_cenario_elevado_positivo", "5_regimes_e_folds", "6_percentil_controle_aleatorio_ge_95")


def alvo_m81(c, L=L_MOM, limiar=LIMIAR):
    """1 se close[d]/close[d-L]-1 > limiar (usa só fechamentos <= d), senão 0."""
    r = E.retorno_janela(c, L)
    return np.where(np.nan_to_num(r, nan=-1.0) > limiar, 1.0, 0.0)


def montar(dados, i0):
    t = dados["BTCUSDT"]["t"][i0:]
    O = np.stack([dados[a]["o"][i0:] for a in ATIVOS], 1)
    C = np.stack([dados[a]["c"][i0:] for a in ATIVOS], 1)
    return t, O, C


def alvos(dados, i0):
    cb, ce = dados["BTCUSDT"]["c"], dados["ETHUSDT"]["c"]
    return {"m81": np.stack([alvo_m81(cb), alvo_m81(ce)], 1)[i0:], "lf1": np.stack([E.alvo_lf1(cb), E.alvo_lf1(ce)], 1)[i0:]}


def custo_diario(res, lado, n):
    """US$ de custo por dia (lado x nocional negociado no dia), a partir da lista de trades do motor."""
    c = np.zeros(n)
    for x in res["trades"]:
        c[x["i"]] += lado * x["nocional"]
    return c


def entradas_diarias(res, n):
    e = np.zeros(n)
    for o in res["ops"]:
        e[o["i_ent"]] += 1
    return e


def holm_familia(ps: dict) -> dict:
    p = [float(ps.get(k, 1.0)) for k in FAMILIA]
    aj = ES.holm(p)
    return {k: {"p_bruto": a, "p_holm": b} for k, a, b in zip(FAMILIA, p, aj)}


def _ic(boot, obs, escala=1.0):
    return {"observado": float(obs * escala), "ic95": [float(np.percentile(boot, 2.5) * escala), float(np.percentile(boot, 97.5) * escala)]}


def computar(dados, i0=30, n_controle=1000, B=ES.B):
    t, O, C = montar(dados, i0)
    al = alvos(dados, i0)
    n = len(t)
    res_c, tab, bruto = {}, {}, {}
    for cen, lado in M.CENARIOS.items():
        r = {h: E.bolsos(O, C, al[h], CAPITAL, lado) for h in ("m81", "lf1")}
        r["bh_50_50"] = E.bh(O, C, CAPITAL, lado)
        r["caixa"] = E.caixa(n, CAPITAL)
        r["bh_equiv_m81"] = E.bh(O, C, CAPITAL, lado, pesos=(AN.exposicao_media(r["m81"]) / 2,) * 2)
        res_c[cen] = r
        tab[cen] = {k: AN.metricas(v, t, cen) for k, v in r.items()}
    for h in ("m81", "lf1"):
        g = E.bolsos(O, C, al[h], CAPITAL, 0.0)
        bruto[h] = {"retorno_bruto_pct": 100 * (g["equity"][-1] / CAPITAL - 1), "queda_maxima_bruta_pct": 100 * ES.max_drawdown(g["equity"]), "operacoes": len(g["ops"])}
        bruto[h]["_ret"] = AN.retornos(g)
    of = res_c["oficial"]
    lado_of = M.CENARIOS["oficial"]
    idx = ES.indices_bootstrap(n - 1, B, seed=SEMENTE)
    rm, rl, re_, rc = AN.retornos(of["m81"]), AN.retornos(of["lf1"]), AN.retornos(of["bh_equiv_m81"]), np.zeros(n - 1)
    a = ES.resumo_ic(ES.boot_media(rm - re_, idx), (rm - re_).mean())
    c = ES.resumo_ic(ES.boot_media(rm - rc, idx), (rm - rc).mean())
    p_lf1 = ES.resumo_ic(ES.boot_media(rm - rl, idx), (rm - rl).mean())
    sh = ES.resumo_ic(ES.boot_sharpe(rm, idx) - ES.boot_sharpe(re_, idx), ES.sharpe(rm) - ES.sharpe(re_))
    inf = {"dif_retorno_medio_diario_vs_bh_equiv": a, "dif_retorno_medio_diario_vs_caixa": c, "dif_retorno_liquido_diario_vs_lf1": p_lf1, "dif_sharpe_vs_bh_equiv": sh,
           "sharpe_deflacionado": {f"N={k}": ES.sharpe_deflacionado(rm, k) for k in N_TESTES}, "T_anos": (n - 1) / 365}
    ps = {"m81 vs caixa": c["p_unilateral"], "m81 vs bh_equiv": a["p_unilateral"], "m81 vs lf1": p_lf1["p_unilateral"]}
    holm = holm_familia(ps)
    # ---- teste direto do filtro (pareado m81 - lf1; diagnóstico descritivo, fora do Holm)
    cm, cl = custo_diario(of["m81"], lado_of, n)[1:], custo_diario(of["lf1"], lado_of, n)[1:]
    em, el = entradas_diarias(of["m81"], n)[1:], entradas_diarias(of["lf1"], n)[1:]
    gm, gl = bruto["m81"]["_ret"], bruto["lf1"]["_ret"]
    anos = (n - 1) / 365
    pare = {"custo_total_usd": {**_ic(ES.boot_media(cm - cl, idx), (cm - cl).mean(), n - 1), "m81": float(cm.sum()), "lf1": float(cl.sum())},
            "operacoes": {**_ic(ES.boot_media(em - el, idx), (em - el).mean(), n - 1), "m81": int(em.sum()), "lf1": int(el.sum())},
            "giro_nocional_sobre_capital_por_ano": {"m81": of["m81"]["notional"] / CAPITAL / anos, "lf1": of["lf1"]["notional"] / CAPITAL / anos},
            "dif_retorno_diario_bruto": ES.resumo_ic(ES.boot_media(gm - gl, idx), (gm - gl).mean()),
            "dif_retorno_diario_liquido": p_lf1}
    pare["filtro_reduz_custos"] = bool(pare["custo_total_usd"]["ic95"][1] < 0)
    pare["filtro_vale_a_pena"] = bool(p_lf1["ic95"][0] > 0 and holm["m81 vs lf1"]["p_holm"] < ALFA)
    dias_difer = int((np.abs(al["m81"] - al["lf1"]).sum(1) > 0).sum())
    pare["dias_com_alvo_diferente_de_lf1"] = dias_difer
    pare["pct_dias_com_alvo_diferente_de_lf1"] = 100 * dias_difer / n
    # acumulado expansivo (walk-forward sem reotimização): razão de patrimônios líquidos m81/lf1 ao fim de cada ano-calendário
    anos_cal = np.array([x.year for x in AN._datas(t)])
    expans = {}
    for y in sorted(set(anos_cal)):
        j = int(np.nonzero(anos_cal == y)[0][-1])
        expans[int(y)] = {"patrimonio_m81_usd": float(of["m81"]["equity"][j]), "patrimonio_lf1_usd": float(of["lf1"]["equity"][j]),
                          "razao_m81_sobre_lf1": float(of["m81"]["equity"][j] / of["lf1"]["equity"][j])}
    # ---- regimes, folds, controle
    r1, r2, ano = AN.regimes(dados, t)
    fo = AN.folds(t)
    estab = {}
    for h in ("m81", "lf1", "bh_50_50"):
        rs = AN.retornos(of[h])
        estab[h] = {"R1_acima_sma200": AN._grupo(rs, r1 == 1), "R1_abaixo_sma200": AN._grupo(rs, r1 == 0), "R2_vol_baixa": AN._grupo(rs, r2 == 0),
                    "R2_vol_media": AN._grupo(rs, r2 == 1), "R2_vol_alta": AN._grupo(rs, r2 == 2),
                    "R3_por_ano": {int(y): AN._grupo(rs, ano == y) for y in sorted(set(ano))}, "folds_12m": {int(k): AN._grupo(rs, fo == k) for k in sorted(set(fo))}}
    estab["m81"]["folds_12m_bh_equiv"] = {int(k): AN._grupo(AN.retornos(of["bh_equiv_m81"]), fo == k) for k in sorted(set(fo))}
    rng = np.random.default_rng(SEMENTE)
    ctl = AN.controle_giro("m81", of["m81"], al, O, C, lado_of, n_controle, rng)
    ret = tab["oficial"]["m81"]["retorno_liquido_pct"]
    ctrl = None if ctl is None else {"n": n_controle, "media_pct": float(ctl.mean()), "p5_pct": float(np.percentile(ctl, 5)), "p95_pct": float(np.percentile(ctl, 95)),
                                     "retorno_estrategia_pct": ret, "percentil_da_estrategia": float((ctl < ret).mean())}
    for h in bruto:
        bruto[h].pop("_ret")
    comp = {"janela": {"primeiro_dia_decisao": str(AN._datas(t[:1])[0].date()), "ultimo_dia": str(AN._datas(t[-1:])[0].date()), "n_dias": int(n), "anos": anos, "capital_inicial_usd": CAPITAL},
            "regra": {"L": L_MOM, "limiar_ret30": LIMIAR}, "tabela": tab, "bruto_custo_zero": bruto, "inferencia_oficial": inf, "holm": holm, "filtro_pareado_m81_menos_lf1": pare,
            "acumulado_expansivo_por_ano": expans, "estabilidade": estab, "controle_aleatorio": ctrl,
            "bootstrap": {"tipo": "estacionario", "bloco_medio": ES.BLOCO, "reamostragens": B, "semente": SEMENTE}}
    comp["veredito"] = julgar(comp)
    return comp


def julgar(comp):
    tab, inf, g, ctrl, holm = comp["tabela"], comp["inferencia_oficial"], comp["estabilidade"]["m81"], comp["controle_aleatorio"], comp["holm"]
    pos = lambda xs: sum(1 for x in xs if x is not None and x > 0)  # noqa: E731
    T, Ee = tab["oficial"]["m81"], tab["elevado"]["m81"]
    r2g = [g[k] for k in ("R2_vol_baixa", "R2_vol_media", "R2_vol_alta")]
    todos = [g[k] for k in ("R1_acima_sma200", "R1_abaixo_sma200", "R2_vol_baixa", "R2_vol_media", "R2_vol_alta")]
    fl = list(g["folds_12m"].values())
    c5a, c5b, c5c = pos(r2g) >= 2, pos(todos) >= 3, pos(fl) >= math.ceil(0.6 * len(fl))
    crit = {CRITERIOS[0]: T["retorno_liquido_pct"] > 0,
            CRITERIOS[1]: bool(inf["dif_retorno_medio_diario_vs_bh_equiv"]["ic95"][0] > 0 and holm["m81 vs caixa"]["p_holm"] < ALFA),
            CRITERIOS[2]: T["queda_maxima_pct"] >= tab["oficial"]["bh_50_50"]["queda_maxima_pct"],
            CRITERIOS[3]: Ee["retorno_liquido_pct"] > 0,
            CRITERIOS[4]: bool(c5a and c5b and c5c),
            CRITERIOS[5]: bool(ctrl is not None and ctrl["percentil_da_estrategia"] >= 0.95)}
    ok = all(bool(v) for v in crit.values())
    return {"criterios": crit, "detalhe_5": {"R2_tercis_positivos_ge_2_de_3": bool(c5a), "grupos_R1R2_positivos_ge_3_de_5": bool(c5b), "folds_positivas": f"{pos(fl)}/{len(fl)}", "folds_ge_60pct": bool(c5c)},
            "veredito": "CANDIDATA A TESTE PROSPECTIVO (exploratório)" if ok else "REPROVADA"}
