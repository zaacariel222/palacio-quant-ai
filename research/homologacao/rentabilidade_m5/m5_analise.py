"""Pipeline M5 (PRE_REGISTRO_M5.md): reutiliza motor, comparadores e estatística de baixa_frequencia (importados, não copiados).
Janela: do índice `i0` da série diária até o último dia; sinais calculados na série inteira (causais) e recortados em i0."""
import json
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
import m5_estrategias as S  # noqa: E402

SEMENTE = 20261222
N_TESTES = (154, 300)
FAMILIA = ("m52", "m53", "m54")
FAMILIA_TESTES = 6
ALFA = 0.05
CAPITAL = AN.CAPITAL
CRITERIOS = ("1_retorno_liquido_oficial_positivo", "2_ic_inferior_dif_vs_bh_equiv_positivo_e_holm_vs_caixa", "3_drawdown_menor_ou_igual_ao_bh_50_50",
             "4_retorno_cenario_elevado_positivo", "5_regimes_e_folds", "6_percentil_controle_aleatorio_ge_95")
ATIVOS = ("BTCUSDT", "ETHUSDT")


def montar(dados, i0):
    t = dados["BTCUSDT"]["t"][i0:]
    O = np.stack([dados[a]["o"][i0:] for a in ATIVOS], 1)
    C = np.stack([dados[a]["c"][i0:] for a in ATIVOS], 1)
    return t, O, C


def alvos_completos(dados, i0, hipoteses, funding=None):
    cb, ce = dados["BTCUSDT"]["c"], dados["ETHUSDT"]["c"]
    vb, ve = dados["BTCUSDT"]["v"], dados["ETHUSDT"]["v"]
    a = {"lf1": np.stack([E.alvo_lf1(cb), E.alvo_lf1(ce)], 1)[i0:], "sma": np.stack([E.alvo_sma(cb), E.alvo_sma(ce)], 1)[i0:]}
    if "m52" in hipoteses:
        a["m52"] = np.stack([S.alvo_m52(cb, vb), S.alvo_m52(ce, ve)], 1)[i0:]
    if "m53" in hipoteses:
        a["m53"] = np.stack([S.alvo_m53(cb), S.alvo_m53(ce)], 1)[i0:]
    if "m54" in hipoteses:
        a["m54"] = np.stack([S.alvo_m54(cb, funding["BTCUSDT"]), S.alvo_m54(ce, funding["ETHUSDT"])], 1)[i0:]
    return a


def holm_familia(ps: dict) -> dict:
    """Holm sobre a família FIXA de 6 testes {m52,m53,m54} x {caixa, bh_equiv}; testes não executados entram com p = 1."""
    nomes = [f"{h} vs {c}" for h in FAMILIA for c in ("caixa", "bh_equiv")]
    p = [float(ps.get(n, 1.0)) for n in nomes]
    aj = ES.holm(p)
    return {n: {"p_bruto": a, "p_holm": b} for n, a, b in zip(nomes, p, aj)}


def veredito_de(criterios: dict) -> str:
    ok = all(bool(criterios.get(k, False)) for k in CRITERIOS)
    return "CANDIDATA A TESTE PROSPECTIVO (exploratório)" if ok else "REPROVADA"


def _com_d0(i0, f, *a):
    antigo = AN.D0
    AN.D0 = i0
    try:
        return f(*a)
    finally:
        AN.D0 = antigo


def computar(dados, hipoteses, i0=30, funding=None, n_controle=1000, B=ES.B):
    t, O, C = montar(dados, i0)
    alvos = alvos_completos(dados, i0, hipoteses, funding)
    n = len(t)
    res_c, tabela = {}, {}
    for cen, lado in M.CENARIOS.items():
        r = {h: E.bolsos(O, C, alvos[h], CAPITAL, lado) for h in tuple(hipoteses) + ("lf1", "sma")}
        r["bh_50_50"] = E.bh(O, C, CAPITAL, lado)
        r["caixa"] = E.caixa(n, CAPITAL)
        for h in hipoteses:
            r[f"bh_equiv_{h}"] = E.bh(O, C, CAPITAL, lado, pesos=(AN.exposicao_media(r[h]) / 2,) * 2)
        res_c[cen] = r
        tabela[cen] = {k: AN.metricas(v, t, cen) for k, v in r.items()}
    of = res_c["oficial"]
    idx = ES.indices_bootstrap(n - 1, B, seed=SEMENTE)
    inf, ps = {}, {}
    for h in hipoteses:
        rs, re_, rc = AN.retornos(of[h]), AN.retornos(of[f"bh_equiv_{h}"]), np.zeros(n - 1)
        a = ES.resumo_ic(ES.boot_media(rs - re_, idx), (rs - re_).mean())
        c = ES.resumo_ic(ES.boot_media(rs - rc, idx), (rs - rc).mean())
        sh = ES.resumo_ic(ES.boot_sharpe(rs, idx) - ES.boot_sharpe(re_, idx), ES.sharpe(rs) - ES.sharpe(re_))
        inf[h] = {"dif_retorno_medio_diario_vs_bh_equiv": a, "dif_retorno_medio_diario_vs_caixa": c, "dif_sharpe_vs_bh_equiv": sh,
                  "sharpe_deflacionado": {f"N={k}": ES.sharpe_deflacionado(rs, k) for k in N_TESTES}, "T_anos": (n - 1) / 365}
        ps[f"{h} vs caixa"] = c["p_unilateral"]
        ps[f"{h} vs bh_equiv"] = a["p_unilateral"]
    r1, r2, ano = _com_d0(i0, AN.regimes, dados, t)
    fo = AN.folds(t)
    estab = {}
    for h in tuple(hipoteses) + ("lf1", "sma", "bh_50_50"):
        rs = AN.retornos(of[h])
        g = {"R1_acima_sma200": AN._grupo(rs, r1 == 1), "R1_abaixo_sma200": AN._grupo(rs, r1 == 0), "R2_vol_baixa": AN._grupo(rs, r2 == 0),
             "R2_vol_media": AN._grupo(rs, r2 == 1), "R2_vol_alta": AN._grupo(rs, r2 == 2),
             "R3_por_ano": {int(y): AN._grupo(rs, ano == y) for y in sorted(set(ano))}, "folds_12m": {int(k): AN._grupo(rs, fo == k) for k in sorted(set(fo))}}
        estab[h] = g
    for h in hipoteses:
        rb = AN.retornos(of[f"bh_equiv_{h}"])
        estab[h]["folds_12m_bh_equiv"] = {int(k): AN._grupo(rb, fo == k) for k in sorted(set(fo))}
    rng = np.random.default_rng(SEMENTE)
    ctrl = {}
    for h in hipoteses:
        c = AN.controle_giro(h, of[h], alvos, O, C, M.CENARIOS["oficial"], n_controle, rng)
        ret = tabela["oficial"][h]["retorno_liquido_pct"]
        ctrl[h] = None if c is None else {"n": n_controle, "media_pct": float(c.mean()), "p5_pct": float(np.percentile(c, 5)), "p95_pct": float(np.percentile(c, 95)),
                                           "retorno_estrategia_pct": ret, "percentil_da_estrategia": float((c < ret).mean())}
    diag = {}
    for h in hipoteses:
        a = alvos[h]
        diag[h] = {"dias_com_posicao_pct": float(100 * (a[:-1].sum(1) > 0).mean())}
    if "m54" in hipoteses:
        diag["m54"]["dias_bloqueados_pelo_funding_pct"] = float(100 * (((alvos["lf1"] > 0) & (alvos["m54"] == 0)).any(axis=1)).mean())
    if "m53" in hipoteses:
        diag["m53"]["correlacao_s_mom_s_rev"] = {a: S.correlacao_sinais(dados[a]["c"]) for a in ATIVOS}
    janela = {"primeiro_dia_decisao": str(AN._datas(t[:1])[0].date()), "ultimo_dia": str(AN._datas(t[-1:])[0].date()), "n_dias": int(n), "anos": (n - 1) / 365,
              "capital_inicial_usd": CAPITAL}
    return {"janela": janela, "hipoteses": list(hipoteses), "tabela": tabela, "inferencia_oficial": inf, "estabilidade": estab, "controle_aleatorio": ctrl,
            "diagnostico": diag, "p_brutos": ps,
            "bootstrap": {"tipo": "estacionario", "bloco_medio": ES.BLOCO, "reamostragens": B, "semente": SEMENTE}}


def julgar(comp, holm):
    ver = {}
    tab, inf, estab, ctrl = comp["tabela"], comp["inferencia_oficial"], comp["estabilidade"], comp["controle_aleatorio"]
    pos = lambda xs: sum(1 for x in xs if x is not None and x > 0)  # noqa: E731
    for h in comp["hipoteses"]:
        T, Ee = tab["oficial"][h], tab["elevado"][h]
        g = estab[h]
        r2g = [g[k] for k in ("R2_vol_baixa", "R2_vol_media", "R2_vol_alta")]
        todos = [g[k] for k in ("R1_acima_sma200", "R1_abaixo_sma200", "R2_vol_baixa", "R2_vol_media", "R2_vol_alta")]
        fl = list(g["folds_12m"].values())
        c5a, c5b, c5c = pos(r2g) >= 2, pos(todos) >= 3, pos(fl) >= math.ceil(0.6 * len(fl))
        crit = {CRITERIOS[0]: T["retorno_liquido_pct"] > 0,
                CRITERIOS[1]: bool(inf[h]["dif_retorno_medio_diario_vs_bh_equiv"]["ic95"][0] > 0 and holm[f"{h} vs caixa"]["p_holm"] < ALFA),
                CRITERIOS[2]: T["queda_maxima_pct"] >= tab["oficial"]["bh_50_50"]["queda_maxima_pct"],
                CRITERIOS[3]: Ee["retorno_liquido_pct"] > 0,
                CRITERIOS[4]: bool(c5a and c5b and c5c),
                CRITERIOS[5]: bool(ctrl[h] is not None and ctrl[h]["percentil_da_estrategia"] >= 0.95)}
        det = {"R2_tercis_positivos_ge_2_de_3": bool(c5a), "grupos_R1R2_positivos_ge_3_de_5": bool(c5b), "folds_positivas": f"{pos(fl)}/{len(fl)}", "folds_ge_60pct": bool(c5c)}
        ver[h] = {"criterios": crit, "detalhe_5": det, "veredito": veredito_de(crit)}
    return ver


def analisar(dados, hipoteses, i0=30, funding=None, n_controle=1000, B=ES.B):
    comp = computar(dados, hipoteses, i0, funding, n_controle, B)
    holm = holm_familia(comp["p_brutos"])
    comp["holm"] = holm
    comp["veredito"] = julgar(comp, holm)
    return comp


def limpo(x):
    if isinstance(x, dict):
        return {str(k): limpo(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [limpo(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else round(float(x), 6)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def serializar(obj) -> str:
    return json.dumps(limpo(obj), ensure_ascii=False, indent=1, sort_keys=True)
