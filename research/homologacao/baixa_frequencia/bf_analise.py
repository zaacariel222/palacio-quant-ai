"""Pipeline de análise das hipóteses de baixa frequência (pré-registro congelado). Tudo determinístico (semente 20261221)."""
import math
from datetime import datetime, timezone

import numpy as np

import bf_estatistica as ES
import bf_estrategias as E
import bf_motor as M

CAPITAL = 10_000.0
D0 = 30                                       # primeiro dia de decisão com 30 retornos disponíveis
HIPOTESES = ("lf1", "lf2", "lf3")
N_TESTES = (145, 300)
ALFA = 0.05


def _datas(t_ms):
    return [datetime.fromtimestamp(int(x) / 1000, timezone.utc) for x in t_ms]


def montar(dados):
    t = dados["BTCUSDT"]["t"][D0:]
    O = np.stack([dados[a]["o"][D0:] for a in ("BTCUSDT", "ETHUSDT")], 1)
    C = np.stack([dados[a]["c"][D0:] for a in ("BTCUSDT", "ETHUSDT")], 1)
    return t, O, C


def alvos_completos(dados, L=E.JANELA_MOM):
    """Sinais calculados sobre TODA a série causal (cada valor usa só dados até d) e recortados na janela."""
    cb, ce = dados["BTCUSDT"]["c"], dados["ETHUSDT"]["c"]
    t = dados["BTCUSDT"]["t"]
    return {"lf1": np.stack([E.alvo_lf1(cb, L), E.alvo_lf1(ce, L)], 1)[D0:],
            "lf2": np.stack([E.alvo_lf2(cb), E.alvo_lf2(ce)], 1)[D0:],
            "sma": np.stack([E.alvo_sma(cb), E.alvo_sma(ce)], 1)[D0:],
            "lf3": E.alvo_lf3(E.escolha_lf3(t, cb, ce, L))[D0:]}


def rodar(nome, alvos, O, C, lado, capital=CAPITAL):
    if nome == "lf3":
        return M.simular(O, C, alvos["lf3"], capital, lado)
    return E.bolsos(O, C, alvos[nome], capital, lado, banda=E.BANDA_LF2 if nome == "lf2" else None)


def exposicao_media(res):
    return float(res["exposicao_dia"][1:].mean())


def retornos(res):
    eq = res["equity"]
    return eq[1:] / eq[:-1] - 1


def metricas(res, t, cenario, capital=CAPITAL):
    eq = res["equity"]
    r = retornos(res)
    d = _datas(t)
    meses, ult = {}, None
    for i, x in enumerate(d):
        meses[(x.year, x.month)] = i
    idx = sorted(meses.values())
    ref = [0] + idx[:-1]
    mr = [eq[b] / eq[a] - 1 for a, b in zip(ref, idx)]
    ops = res["ops"]
    taxa = M.TAXA[cenario]
    return {"retorno_liquido_pct": 100 * (eq[-1] / capital - 1), "retorno_anualizado_pct": 100 * ((eq[-1] / capital) ** (365 / (len(eq) - 1)) - 1),
            "queda_maxima_pct": 100 * ES.max_drawdown(eq), "sharpe": ES.sharpe(r), "sortino": ES.sortino(r),
            "profit_factor": None if not ops else (None if math.isinf(ES.profit_factor(ops)) else ES.profit_factor(ops)),
            "operacoes": len(ops), "meses_positivos": int(sum(x > 0 for x in mr)), "meses_negativos": int(sum(x < 0 for x in mr)),
            "retorno_medio_mensal_pct": 100 * float(np.mean(mr)),
            "pior_sequencia_de_perdas_ops": ES.pior_sequencia_perdas(ops),
            "custos_totais_usd": res["custo_total"], "custos_pct_capital_inicial": 100 * res["custo_total"] / capital,
            "custo_observado_taxa_usd": taxa * res["notional"], "custo_estimado_slippage_usd": (M.CENARIOS[cenario] - taxa) * res["notional"],
            "nocional_negociado_usd": res["notional"], "exposicao_media_pct": 100 * exposicao_media(res),
            "resultado_usd": float(eq[-1] - capital)}


def _grupo(r, mascara):
    return float(np.prod(1 + r[mascara]) - 1) if mascara.any() else None


def regimes(dados, t):
    """R1/R2/R3 por dia de RETORNO (k = 1..n-1 da janela), usando só o fechamento anterior (causal)."""
    cb = dados["BTCUSDT"]["c"]
    n_all = len(cb)
    cs = np.concatenate([[0.0], np.cumsum(cb)])
    sma200 = np.full(n_all, np.nan)
    sma200[199:] = (cs[200:] - cs[:-200]) / 200
    v20 = E.vol20(cb)
    n = len(t)
    r1 = np.full(n - 1, -1)          # 1 acima, 0 abaixo, -1 sem dados
    r2 = np.full(n - 1, -1)          # 0 baixo, 1 médio, 2 alto, -1 sem dados
    for k in range(1, n):
        g = D0 + k - 1               # dia anterior (fechamento conhecido)
        if not np.isnan(sma200[g]):
            r1[k - 1] = 1 if cb[g] > sma200[g] else 0
        hist = v20[20:g + 1]
        if len(hist) >= 60:
            q1, q2 = np.percentile(hist, [100 / 3, 200 / 3])
            r2[k - 1] = 0 if v20[g] <= q1 else (1 if v20[g] <= q2 else 2)
    ano = np.array([x.year for x in _datas(t[1:])])
    return r1, r2, ano


def folds(t):
    """Janelas consecutivas de 12 meses a partir do 1º dia da janela (aniversário de 31/jan); a última é parcial e é reportada."""
    d = _datas(t[1:])
    d0 = _datas(t[:1])[0]
    f = np.array([(x.year - d0.year) - (1 if (x.month, x.day) < (d0.month, d0.day) else 0) for x in d])
    return f


def controle_giro(nome, res, alvos, O, C, lado, n_controle, rng, capital=CAPITAL):
    n = len(O)
    if nome == "lf3":
        kk = len(res["ops"])
        m = int((res["exposicao_dia"][1:] > 1e-9).sum())
        dias_btc = int((alvos["lf3"][:-1, 0] > 0).sum())
        dias_tot = int((alvos["lf3"][:-1].sum(1) > 0).sum())
        if not E.viavel(n, kk, m):
            return None
        pb = dias_btc / max(1, dias_tot)
        out = np.zeros(n_controle)
        for i in range(n_controle):
            iv = [(a + 1, b + 1) for a, b in E.intervalos_aleatorios(n - 1, kk, m, rng)]
            at = (rng.random(len(iv)) >= pb).astype(int)
            out[i] = 100 * (E.valor_intervalos(O, C, iv, 1.0, capital, lado, ativos=at) / capital - 1)
        return out
    par = []
    for b in res["bolsos"]:
        mk = b["exposicao_dia"][1:] > 1e-9
        par.append((len(b["ops"]), int(mk.sum()), float(b["exposicao_dia"][1:][mk].mean()) if mk.any() else 0.0))
    if not all(E.viavel(n, kk, m) for kk, m, _ in par):
        return None
    out = np.zeros(n_controle)
    for i in range(n_controle):
        tot = sum(E.valor_controle_bolso(O[:, j], C[:, j], kk, m, w, capital / 2, lado, rng) for j, (kk, m, w) in enumerate(par))
        out[i] = 100 * (tot / capital - 1)
    return out


def analisar(dados, n_controle=1000, B=ES.B):
    t, O, C = montar(dados)
    alvos = alvos_completos(dados)
    n = len(t)
    res_c, tabela = {}, {}
    for cen, lado in M.CENARIOS.items():
        r = {h: rodar(h, alvos, O, C, lado) for h in HIPOTESES}
        r["sma"] = rodar("sma", alvos, O, C, lado)
        r["bh_50_50"] = E.bh(O, C, CAPITAL, lado)
        r["caixa"] = E.caixa(n, CAPITAL)
        for h in HIPOTESES:
            r[f"bh_equiv_{h}"] = E.bh(O, C, CAPITAL, lado, pesos=(exposicao_media(r[h]) / 2,) * 2)
        res_c[cen] = r
        tabela[cen] = {k: metricas(v, t, cen) for k, v in r.items()}
    of = res_c["oficial"]
    # ---- inferência (cenário oficial)
    idx = ES.indices_bootstrap(n - 1, B)
    inf, ps = {}, []
    for h in HIPOTESES:
        rs, re_, rc = retornos(of[h]), retornos(of[f"bh_equiv_{h}"]), np.zeros(n - 1)
        a = ES.resumo_ic(ES.boot_media(rs - re_, idx), (rs - re_).mean())
        c = ES.resumo_ic(ES.boot_media(rs - rc, idx), (rs - rc).mean())
        sh = ES.resumo_ic(ES.boot_sharpe(rs, idx) - ES.boot_sharpe(re_, idx), ES.sharpe(rs) - ES.sharpe(re_))
        inf[h] = {"dif_retorno_medio_diario_vs_bh_equiv": a, "dif_retorno_medio_diario_vs_caixa": c, "dif_sharpe_vs_bh_equiv": sh,
                  "sharpe_deflacionado": {f"N={k}": ES.sharpe_deflacionado(rs, k) for k in N_TESTES}, "T_anos": (n - 1) / 365}
        ps += [("%s vs caixa" % h, c["p_unilateral"]), ("%s vs bh_equiv" % h, a["p_unilateral"])]
    aj = ES.holm([p for _, p in ps])
    holm = {nome: {"p_bruto": p, "p_holm": q} for (nome, p), q in zip(ps, aj)}
    # ---- regimes e folds (cenário oficial)
    r1, r2, ano = regimes(dados, t)
    fo = folds(t)
    estab = {}
    for h in HIPOTESES + ("sma", "bh_50_50"):
        rs = retornos(of[h])
        g = {"R1_acima_sma200": _grupo(rs, r1 == 1), "R1_abaixo_sma200": _grupo(rs, r1 == 0),
             "R2_vol_baixa": _grupo(rs, r2 == 0), "R2_vol_media": _grupo(rs, r2 == 1), "R2_vol_alta": _grupo(rs, r2 == 2)}
        g["R3_por_ano"] = {int(y): _grupo(rs, ano == y) for y in sorted(set(ano))}
        g["folds_12m"] = {int(k): _grupo(rs, fo == k) for k in sorted(set(fo))}
        g["dias_sem_regime_R1"] = int((r1 == -1).sum()); g["dias_sem_regime_R2"] = int((r2 == -1).sum())
        estab[h] = g
    for h in HIPOTESES:
        rb = retornos(of[f"bh_equiv_{h}"])
        estab[h]["folds_12m_bh_equiv"] = {int(k): _grupo(rb, fo == k) for k in sorted(set(fo))}
    # ---- controle aleatório de giro equivalente (oficial)
    rng = np.random.default_rng(ES.SEMENTE)
    ctrl = {}
    for h in HIPOTESES:
        c = controle_giro(h, of[h], alvos, O, C, M.CENARIOS["oficial"], n_controle, rng)
        ret = tabela["oficial"][h]["retorno_liquido_pct"]
        ctrl[h] = None if c is None else {"n": n_controle, "media_pct": float(c.mean()), "p5_pct": float(np.percentile(c, 5)), "p95_pct": float(np.percentile(c, 95)),
                                           "retorno_estrategia_pct": ret, "percentil_da_estrategia": float((c < ret).mean())}
    # ---- veredito pelos 6 critérios
    ver = {}
    for h in HIPOTESES:
        T, E_, E3 = tabela["oficial"][h], tabela["elevado"][h], tabela["oficial"][f"bh_equiv_{h}"]
        grupos = estab[h]
        r2g = [grupos[k] for k in ("R2_vol_baixa", "R2_vol_media", "R2_vol_alta")]
        todos = [grupos[k] for k in ("R1_acima_sma200", "R1_abaixo_sma200", "R2_vol_baixa", "R2_vol_media", "R2_vol_alta")]
        pos = lambda xs: sum(1 for x in xs if x is not None and x > 0)
        fl = list(grupos["folds_12m"].values())
        c5a, c5b, c5c = pos(r2g) >= 2, pos(todos) >= 3, pos(fl) >= math.ceil(0.6 * len(fl))
        crit = {"1_retorno_liquido_oficial_positivo": T["retorno_liquido_pct"] > 0,
                "2_ic_inferior_dif_vs_bh_equiv_positivo_e_holm_vs_caixa": bool(inf[h]["dif_retorno_medio_diario_vs_bh_equiv"]["ic95"][0] > 0 and holm[f"{h} vs caixa"]["p_holm"] < ALFA),
                "3_drawdown_menor_ou_igual_ao_bh_50_50": T["queda_maxima_pct"] >= tabela["oficial"]["bh_50_50"]["queda_maxima_pct"],
                "4_retorno_cenario_elevado_positivo": E_["retorno_liquido_pct"] > 0,
                "5_regimes_e_folds": bool(c5a and c5b and c5c),
                "6_percentil_controle_aleatorio_ge_95": bool(ctrl[h] is not None and ctrl[h]["percentil_da_estrategia"] >= 0.95)}
        crit["detalhe_5"] = {"R2_tercis_positivos_ge_2_de_3": bool(c5a), "grupos_R1R2_positivos_ge_3_de_5": bool(c5b),
                             "folds_positivas": f"{pos(fl)}/{len(fl)}", "folds_ge_60pct": bool(c5c)}
        ok = all(v for k, v in crit.items() if k != "detalhe_5")
        ver[h] = {"criterios": crit, "veredito": "CANDIDATA A TESTE PROSPECTIVO (exploratório)" if ok else "REPROVADA"}
    # ---- sensibilidade descritiva de L (fora do Holm)
    sens = {}
    for L in (20, 60):
        a = alvos_completos(dados, L)
        r = rodar("lf1", a, O, C, M.CENARIOS["oficial"])
        sens[f"lf1_L{L}"] = {"retorno_liquido_pct": 100 * (r["equity"][-1] / CAPITAL - 1), "queda_maxima_pct": 100 * ES.max_drawdown(r["equity"]), "operacoes": len(r["ops"]),
                             "rotulo": "descritiva; já testada na Fase 06; fora do Holm"}
    saida = {"janela": {"primeiro_dia_decisao": str(_datas(t[:1])[0].date()), "ultimo_dia": str(_datas(t[-1:])[0].date()), "n_dias": int(n),
                        "anos": (n - 1) / 365, "capital_inicial_usd": CAPITAL},
             "cenarios_custo": {k: {"por_lado": v, "taxa_tabela_observada": M.TAXA[k], "slippage_premissa": v - M.TAXA[k]} for k, v in M.CENARIOS.items()},
             "tabela": tabela, "inferencia_oficial": inf, "holm": holm, "estabilidade": estab, "controle_aleatorio": ctrl,
             "veredito": ver, "sensibilidade_L_descritiva": sens,
             "bootstrap": {"tipo": "estacionario", "bloco_medio": ES.BLOCO, "reamostragens": B, "semente": ES.SEMENTE}}
    return saida, {"t": t, "O": O, "C": C, "res": res_c, "alvos": alvos}


def janela_original(ops_json, t, res_oficial):
    """Estratégia original (429 operações, 2025-2026) só na janela comum; rotulada de curta."""
    ops = ops_json["operacoes"]
    ini = min(o["entrada"][:10] for o in ops)
    fim = max(o["saida"][:10] for o in ops)
    d = [str(x.date()) for x in _datas(t)]
    i0, i1 = d.index(ini), d.index(fim)
    out = {"rotulo": "JANELA CURTA (~21 meses); não generaliza", "janela": [ini, fim], "operacoes_originais": len(ops),
           "resultado_liquido_original_usd": ops_json["totais"]["resultado_liquido"],
           "custos_original_usd": round(ops_json["totais"]["taxas_total"] + ops_json["totais"]["deslizamento_total"], 2),
           "nota": "Capital do sistema original não está no arquivo; o % abaixo ASSUME US$ 10.000 (premissa, igual ao capital desta simulação)"}
    out["resultado_original_pct_se_10000"] = round(100 * ops_json["totais"]["resultado_liquido"] / 10_000, 2)
    for nome, r in res_oficial.items():
        eq = r["equity"]
        out[nome] = round(100 * (eq[i1] / eq[i0] - 1), 2)
    return out
