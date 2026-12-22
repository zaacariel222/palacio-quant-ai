"""Autópsia financeira (Parte 1) conforme docs/homologacao/PRE_REGISTRO_AUTOPSIA.md. Executar: python -I op_autopsia.py PASTA_ZIPS [saida.json]"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent / "controladoria"))
from fc_constantes import CUSTO_IDA_VOLTA, TOTAL_SLIPPAGE_429, TOTAL_TAXAS_429  # noqa: E402  (definicao unica dos custos)
import op_dados as D  # noqa: E402
import op_stat as S  # noqa: E402

HORIZONTES = (1, 4, 12, 24, 72)
CHECKPOINTS = (1, 2, 3, 6, 12, 24)
N_RECOMPRA = 6
REPS = 5000
FEATS = ("atr14_norm", "v24", "vol_rel", "dist_sma50", "dist_sma200", "mom24", "mom168", "fim_de_semana", "madrugada", "adx", "spread_sma")
FEATS_POS = ("mae", "mfe", "ret_liq", "recuo", "vol_obs")


# ---------------------------------------------------------------- características (só velas <= e-1)
def _std_rolling(lr: np.ndarray, w: int) -> np.ndarray:
    c1 = np.concatenate(([0.0], np.cumsum(lr)))
    c2 = np.concatenate(([0.0], np.cumsum(lr ** 2)))
    n = len(lr) - w + 1
    s1 = c1[w:w + n] - c1[:n]
    s2 = c2[w:w + n] - c2[:n]
    return np.sqrt(np.maximum(s2 / w - (s1 / w) ** 2, 0.0))


def feats_entrada(v: dict, e: int) -> dict:
    """Usa estritamente v[k][:e] (índices <= e-1). Nada de e em diante é lido."""
    c, h, l, vol = v["c"][:e], v["h"][:e], v["l"][:e], v["v"][:e]
    ult = c[-1]
    tr = np.maximum(h[-14:] - l[-14:], np.maximum(np.abs(h[-14:] - c[-15:-1]), np.abs(l[-14:] - c[-15:-1])))
    lr = np.diff(np.log(c[-(720 + 25):]))
    v24s = _std_rolling(lr, 24)                      # v24 em cada hora j (termina em j)
    v24 = float(v24s[-1])
    med_v = float(np.median(v24s[-721:-1])) if len(v24s) > 721 else float(np.median(v24s[:-1]))   # 720 horas anteriores (sem a própria)
    med_c = float(np.median(c[-720:]))
    return {
        "atr14_norm": float(tr.mean() / ult), "v24": v24, "vol_rel": float(vol[-24:].mean() / vol[-720:].mean()),
        "dist_sma50": float(ult / c[-50:].mean() - 1), "dist_sma200": float(ult / c[-200:].mean() - 1),
        "mom24": float(ult / c[-25] - 1), "mom168": float(ult / c[-169] - 1),
        "regime_tend_abaixo": bool(ult <= med_c), "regime_vol_alta": bool(v24 > med_v),
    }


def feats_checkpoint(v: dict, e: int, k: int, ref_e: float) -> dict:
    """Só velas e..e+k-1."""
    h, l, c = v["h"][e:e + k], v["l"][e:e + k], v["c"][e:e + k]
    ret = c[-1] / ref_e - 1
    return {"mae": float(l.min() / ref_e - 1), "mfe": float(h.max() / ref_e - 1), "ret_liq": float(ret - CUSTO_IDA_VOLTA),
            "recuo": float(1 - c[-1] / c.max()), "vol_obs": float(((h - l) / c).mean()), "c_k": float(c[-1])}


# ---------------------------------------------------------------- utilidades
def total(x, idx):
    return float(np.sum(x[idx]))


def media(x, idx):
    return float(np.mean(x[idx]))


def resumo_boot(x, boot_idx, f, nulo=0.0):
    est = np.array([f(x, ix) for ix in boot_idx])
    lo, hi, p = S.ic_p(est, nulo)
    return {"valor": round(f(x, np.arange(len(x))), 4), "ic95": [round(lo, 4), round(hi, 4)], "p_boot": round(p, 4)}


def auc_boot(score, y, universo, boot_idx):
    ok = np.isfinite(score) & universo
    a = S.auc(score[ok], y[ok])
    est = []
    for ix in boot_idx:
        m = ix[ok[ix]]
        if len(m) < 5:
            continue
        yy = y[m]
        if yy.all() or (~yy).all():
            continue
        est.append(S.auc(score[m], yy))
    lo, hi, p = S.ic_p(est, 0.5)
    return a, lo, hi, p, int(ok.sum()), int(y[ok].sum())


def meia(e_idx, universo):
    med = np.median(e_idx[universo]) if universo.any() else 0
    return e_idx <= med


# ---------------------------------------------------------------- principal
def executar(pasta, saida=None):
    velas = D.ler_candles(pasta)
    assert velas["BTCUSDT"]["t0"] == velas["ETHUSDT"]["t0"]
    ops = D.indexar(D.carregar_ops(), velas)
    n = len(ops)
    res = {"n_operacoes": n, "rotulo": "EXPLORATORIO; associacao nao e causalidade",
           "ultima_vela_usada": int(max(v["t"][-1] for v in velas.values())), "semente_bootstrap": 20261223, "reps": REPS}
    t_ent = np.array([D.ts(o["entrada"]) for o in ops])
    rot = S.clusters(t_ent, D.INICIO_S)
    rot = rot - rot.min()
    boot = S.BlocoBoot(rot, REPS, 20261223)
    BI = list(boot.amostras())
    N = np.array([o["N"] for o in ops])
    r = np.array([o["r"] for o in ops])
    bruto = np.array([o["resultado_bruto"] for o in ops])
    liq = np.array([o["resultado_liquido"] for o in ops])
    custo = bruto - liq
    asset = np.array([o["ativo"] for o in ops])
    e_idx = np.array([o["e"] for o in ops])
    x_idx = np.array([o["x"] for o in ops])
    ref_e = np.array([o["preco_ref_entrada"] for o in ops])
    motivo = np.array(["tendencia" if o["motivo_saida"].startswith("TREND") else o["motivo_saida"] for o in ops])
    res["conferencia"] = {"bruto": round(float(bruto.sum()), 2), "custos": round(float(custo.sum()), 2), "liquido": round(float(liq.sum()), 2),
                          "ganhadoras": int((liq > 0).sum())}

    # retornos a horizonte fixo e baseline
    rh = {}
    for hz in HORIZONTES:
        a = np.full(n, np.nan)
        for i, o in enumerate(ops):
            v = velas[o["ativo"]]
            if o["e"] + hz < len(v["o"]):
                a[i] = v["o"][o["e"] + hz] / v["c"][o["e"] - 1] - 1
        rh[hz] = a
    lo_e, hi_e = int(e_idx.min()), int(e_idx.max())
    base = {hz: {} for hz in HORIZONTES}
    for hz in HORIZONTES:
        for at in D.ATIVOS:
            v = velas[at]
            j = np.arange(lo_e, hi_e - hz + 1)
            base[hz][at] = float(np.mean(v["o"][j + hz] / v["c"][j - 1] - 1))
    res["baseline_deriva_por_horizonte"] = {str(hz): {a: round(b, 6) for a, b in base[hz].items()} for hz in HORIZONTES}
    assert not np.isnan(rh[24]).any() and not np.isnan(rh[72]).any()

    # Q1 entradas
    q1 = {"excesso_medio_bps": {}}
    ps = []
    for hz in HORIZONTES:
        ex = rh[hz] - np.array([base[hz][a] for a in asset])
        m = np.isfinite(ex)
        rr = resumo_boot(np.where(m, ex, 0.0) * 1e4, BI, lambda x, ix, m=m: float(np.mean(x[ix][m[ix]])))
        q1["excesso_medio_bps"][str(hz)] = rr
        ps.append(rr["p_boot"])
    ph = S.holm(ps)
    for hz, p in zip(HORIZONTES, ph):
        q1["excesso_medio_bps"][str(hz)]["p_holm"] = round(float(p), 4)
    b24 = np.array([base[24][a] for a in asset])
    comp = {"deriva_acaso": N * b24, "selecao_de_entrada": N * (rh[24] - b24), "saida_vs_segurar_24h": N * (r - rh[24])}
    q1["decomposicao_bruto_usd_h24"] = {k: resumo_boot(v, BI, total) for k, v in comp.items()}
    q1["decomposicao_bruto_usd_h24"]["soma_confere_bruto"] = round(float(sum(v.sum() for v in comp.values())), 2)
    # M1 (revisao adversarial): o IC acima trata a media incondicional b24 como constante (so reamostra o nocional) e e, por isso, estreito demais.
    # Aqui a incerteza do proprio baseline entra: blocos de 7 dias (168 h) das medias horarias de r24, mesmo universo de horas e mesmo conjunto de operacoes.
    # Ponto central contabil inalterado; so o IC muda. Nao altera o pre-registro (correcao posterior declarada em AUTOPSIA_E_COMPARACAO.md, Desvios).
    j = np.arange(lo_e, hi_e - 24 + 1)
    nbl = int(np.ceil(len(j) / 168))
    r24h = {at: velas[at]["o"][j + 24] / velas[at]["c"][j - 1] - 1 for at in D.ATIVOS}
    bloco_h = (np.arange(len(j)) // 168)
    soma_b = {at: np.array([r24h[at][bloco_h == b].sum() for b in range(nbl)]) for at in D.ATIVOS}
    cont_b = np.array([(bloco_h == b).sum() for b in range(nbl)], float)
    rng_b = np.random.default_rng(20261226)
    sort_b = rng_b.integers(0, nbl, size=(REPS, nbl))
    deriva_rep = []
    n_ativo = {at: float(N[asset == at].sum()) for at in D.ATIVOS}          # nocional observado por ativo, fixo (a incerteza aqui e a do baseline)
    for sb in sort_b:
        deriva_rep.append(sum(n_ativo[at] * float(soma_b[at][sb].sum() / cont_b[sb].sum()) for at in D.ATIVOS))
    lo_d, hi_d, p_d = S.ic_p(np.array(deriva_rep), 0.0)
    q1["deriva_ic_com_incerteza_do_baseline"] = {
        "valor_contabil": q1["decomposicao_bruto_usd_h24"]["deriva_acaso"]["valor"], "ic95": [round(lo_d, 2), round(hi_d, 2)], "p_boot": round(p_d, 4),
        "dp_replicas": round(float(np.std(deriva_rep, ddof=1)), 2), "contem_zero": bool(lo_d <= 0 <= hi_d), "semente_blocos_baseline": 20261226,
        "metodo": "bootstrap das medias horarias de r24 (BTC e ETH reamostrados juntos) em blocos de 7 dias, com o nocional observado por ativo fixo; "
                  "componente 'mercado' so e distinguivel de zero se este IC excluir zero",
        "nota": "o IC estreito de decomposicao_bruto_usd_h24.deriva_acaso ignora a incerteza do baseline e NAO deve ser usado para afirmar que o componente de mercado e estabelecido"}
    q1["bruto_registrado_usd"] = round(float(bruto.sum()), 2)
    sig = q1["excesso_medio_bps"]["24"]
    allh = [q1["excesso_medio_bps"][str(h)] for h in HORIZONTES]
    if sig["ic95"][0] > 0 and all(x["p_holm"] < 0.05 for x in allh):
        q1["veredito"] = "adequada"
    elif sig["ic95"][1] < 0 and all(x["p_holm"] < 0.05 for x in allh):
        q1["veredito"] = "inadequada"
    else:
        q1["veredito"] = "NAO DEMONSTRADO"
    res["Q1_entradas"] = q1

    # Q2 saídas
    q2 = {}
    for hz in (24, 72):
        comp_x = N * (r - rh[hz])
        q2[f"h{hz}"] = {"total": resumo_boot(comp_x, BI, total)}
        for mt in ("tendencia", "alvo", "stop"):
            msk = motivo == mt
            q2[f"h{hz}"][mt] = {"n": int(msk.sum()), **resumo_boot(comp_x, BI, lambda x, ix, msk=msk: float(np.sum(x[ix][msk[ix]])))}
    q2["bruto_por_motivo"] = {mt: {"n": int((motivo == mt).sum()), "bruto": round(float(bruto[motivo == mt].sum()), 2), "liquido": round(float(liq[motivo == mt].sum()), 2)}
                              for mt in ("tendencia", "alvo", "stop")}
    t = q2["h24"]["total"]
    q2["veredito"] = "adequada" if t["ic95"][0] > 0 else ("inadequada" if t["ic95"][1] < 0 else "NAO DEMONSTRADO")
    res["Q2_saidas"] = q2

    # Q3 frequência
    q3 = {"liquido_medio_por_op": resumo_boot(liq, BI, media), "bruto_medio_por_op": resumo_boot(bruto, BI, media), "custo_medio_por_op": round(float(custo.mean()), 4)}
    rng = np.random.default_rng(20261224)
    ordem = np.argsort(t_ent, kind="stable")
    rar = {}
    for k in (2, 4, 8):
        det = float(liq[ordem][::k].sum())
        sorteios = [float(liq[rng.choice(n, size=int(round(n / k)), replace=False)].sum()) for _ in range(1000)]
        rar[str(k)] = {"deterministica_1_a_cada_k": round(det, 2), "aleatoria_media": round(float(np.mean(sorteios)), 2),
                       "aleatoria_p2_5_p97_5": [round(float(np.percentile(sorteios, 2.5)), 2), round(float(np.percentile(sorteios, 97.5)), 2)]}
    q3["rarefacao_liquido_usd"] = rar
    mes = np.array([o["entrada"][:7] for o in ops])
    ms = sorted(set(mes))
    nn = np.array([(mes == m).sum() for m in ms], float)
    ll = np.array([liq[mes == m].sum() for m in ms])
    rho = float(np.corrcoef(S.postos(nn), S.postos(ll))[0, 1])
    q3["spearman_n_ops_vs_liquido_mensal"] = {"rho": round(rho, 3), "meses": len(ms), "natureza": "descritiva (associacao)"}
    res["Q3_frequencia"] = q3

    # Q4 custos
    res["Q4_custos"] = {"taxas": TOTAL_TAXAS_429, "slippage": TOTAL_SLIPPAGE_429, "fonte": "controladoria/auditoria_429.json (reutilizado)",
                        "liquido_por_multiplicador": {str(m): round(float(bruto.sum() - m * custo.sum()), 2) for m in (0, 0.5, 1, 2, 3)},
                        "multiplicador_de_equilibrio": "inexistente (bruto < 0)" if bruto.sum() < 0 else round(float(bruto.sum() / custo.sum()), 3)}

    # Q5 recompras
    def recompra(Nh):
        flag = np.zeros(n, bool)
        prev_mot = [None] * n
        for at in D.ATIVOS:
            ix = np.flatnonzero(asset == at)
            ix = ix[np.argsort(e_idx[ix])]
            for a, b in zip(ix[:-1], ix[1:]):
                gap = e_idx[b] - x_idx[a]
                if 0 <= gap <= Nh:
                    flag[b] = True
                    prev_mot[b] = motivo[a]
        return flag, prev_mot
    q5 = {}
    for Nh in (N_RECOMPRA, 1, 24):
        flag, pm = recompra(Nh)
        if flag.sum() == 0:
            q5[f"N{Nh}"] = {"n_reentradas": 0}
            continue
        dif = resumo_boot(liq, BI, lambda x, ix, flag=flag: float(np.mean(x[ix][flag[ix]]) - np.mean(x[ix][~flag[ix]])) if flag[ix].any() else np.nan)
        out = {"n_reentradas": int(flag.sum()), "liquido_reentradas_usd": round(float(liq[flag].sum()), 2), "bruto_reentradas_usd": round(float(bruto[flag].sum()), 2),
               "liquido_medio_reentradas": round(float(liq[flag].mean()), 3), "liquido_medio_demais": round(float(liq[~flag].mean()), 3),
               "dif_liquido_medio_reentradas_menos_demais": dif,
               "contrafactual_perda_vs_media_demais_usd": round(float(liq[flag].sum() - flag.sum() * liq[~flag].mean()), 2)}
        out["por_saida_anterior"] = {m: {"n": int(sum(1 for i in np.flatnonzero(flag) if pm[i] == m)), "liquido": round(float(sum(liq[i] for i in np.flatnonzero(flag) if pm[i] == m)), 2)}
                                     for m in ("tendencia", "alvo", "stop")}
        q5[f"N{Nh}"] = out
    q5["primario"] = f"N{N_RECOMPRA}"
    res["Q5_recompras"] = q5

    # características causais (todas)
    F = {k: np.zeros(n) for k in ("atr14_norm", "v24", "vol_rel", "dist_sma50", "dist_sma200", "mom24", "mom168")}
    abaixo = np.zeros(n, bool)
    vol_alta = np.zeros(n, bool)
    for i, o in enumerate(ops):
        f = feats_entrada(velas[o["ativo"]], o["e"])
        for k in F:
            F[k][i] = f[k]
        abaixo[i], vol_alta[i] = f["regime_tend_abaixo"], f["regime_vol_alta"]
    dt = [__import__("datetime").datetime.fromtimestamp(x, __import__("datetime").timezone.utc) for x in t_ent]
    F["fim_de_semana"] = np.array([d.weekday() >= 5 for d in dt], float)
    F["madrugada"] = np.array([d.hour < 8 for d in dt], float)
    pm_ = [D.parse_motivo(o["motivo_entrada"]) for o in ops]
    F["adx"] = np.array([p["adx"] if p else np.nan for p in pm_])
    F["spread_sma"] = np.array([p["spread_sma"] if p else np.nan for p in pm_])
    res["motivo_parseado"] = int(sum(p is not None for p in pm_))

    # Q6 regime
    q6 = {"tabela_2x2": {}}
    for ta in (False, True):
        for va in (False, True):
            msk = (abaixo == ta) & (vol_alta == va)
            q6["tabela_2x2"][f"tend_{'abaixo' if ta else 'acima'}__vol_{'alta' if va else 'baixa'}"] = {
                "n": int(msk.sum()), "bruto": round(float(bruto[msk].sum()), 2), "liquido": round(float(liq[msk].sum()), 2), "ganhadoras": int((liq[msk] > 0).sum())}

    def dif_gb(flag):
        return lambda x, ix: float(np.mean(x[ix][flag[ix]]) - np.mean(x[ix][~flag[ix]])) if flag[ix].any() and (~flag[ix]).any() else np.nan
    c1 = resumo_boot(r * 1e4, BI, dif_gb(abaixo))
    c2 = resumo_boot(r * 1e4, BI, dif_gb(vol_alta))
    ph = S.holm([c1["p_boot"], c2["p_boot"]])
    c1["p_holm"], c2["p_holm"] = round(float(ph[0]), 4), round(float(ph[1]), 4)
    q6["contraste_bruto_bps_abaixo_menos_acima"] = c1
    q6["contraste_bruto_bps_volalta_menos_volbaixa"] = c2
    q6["perda_atribuivel_regime_abaixo_liquido_usd"] = round(float(liq[abaixo].sum()), 2)
    q6["n_regime_abaixo"] = int(abaixo.sum())
    res["Q6_regime"] = q6

    # Q7 entrada
    metade = meia(e_idx, np.ones(n, bool))
    univ = np.ones(n, bool)

    def familia(y, nome):
        linhas, ps = {}, []
        for f in FEATS:
            a, lo, hi, p, nv, npos = auc_boot(F[f], y, univ, BI)
            a1 = S.auc(F[f][metade & np.isfinite(F[f])], y[metade & np.isfinite(F[f])])
            a2 = S.auc(F[f][~metade & np.isfinite(F[f])], y[~metade & np.isfinite(F[f])])
            linhas[f] = {"auc": round(a, 4), "ic95": [round(lo, 4), round(hi, 4)], "p_boot": round(p, 4), "auc_1a_metade": round(a1, 4), "auc_2a_metade": round(a2, 4), "n": nv}
            ps.append(p)
        ph = S.holm(ps)
        for f, p in zip(FEATS, ph):
            L = linhas[f]
            L["p_holm"] = round(float(p), 4)
            L["discrimina"] = bool(p < 0.05 and (L["ic95"][0] > 0.5 or L["ic95"][1] < 0.5) and ((L["auc_1a_metade"] - 0.5) * (L["auc_2a_metade"] - 0.5) > 0))
        return linhas
    y_prim = liq > 0
    y_sec = (rh[24] - CUSTO_IDA_VOLTA) > 0
    q7 = {"taxa_base_vencedora_liquida": round(float(y_prim.mean()), 4), "taxa_base_vencedora_24h": round(float(y_sec.mean()), 4),
          "rotulo_primario_liquido_positivo": familia(y_prim, "p"), "rotulo_secundario_24h_liquido_positivo": familia(y_sec, "s")}
    # M3 (revisao adversarial): poder aproximado. EP do AUC ~ largura do IC95% / 3,92; limiar bilateral de Holm sobre as 11 caracteristicas.
    from statistics import NormalDist, median
    ep = median((L["ic95"][1] - L["ic95"][0]) / 3.92 for L in q7["rotulo_primario_liquido_positivo"].values())
    z_h = NormalDist().inv_cdf(1 - 0.05 / (2 * len(FEATS)))
    q7["poder_aproximado"] = {"ep_auc_mediano": round(ep, 4), "n": n, "positivas": int(y_prim.sum()),
                              "menor_auc_significativo_holm": round(0.5 + z_h * ep, 3), "menor_auc_com_80pct_de_poder": round(0.5 + (z_h + 0.8416) * ep, 3),
                              "leitura": "sem poder para AUC < ~0,60 com n=429; ausencia de significancia e NAO DEMONSTRADO, nao prova de ausencia de poder preditivo"}
    res["Q7_pre_entrada"] = q7

    # Q8 durante a posição
    q8 = {"universo_por_checkpoint": {}, "primario_liquido_final_positivo": {}, "secundario_continuacao_bruta_positiva": {}}
    CK = {}
    for k in CHECKPOINTS:
        aberta = (x_idx - e_idx) > k
        q8["universo_por_checkpoint"][str(k)] = int(aberta.sum())
        cols = {f: np.full(n, np.nan) for f in FEATS_POS}
        cont = np.full(n, np.nan)
        for i in np.flatnonzero(aberta):
            o = ops[i]
            fc = feats_checkpoint(velas[o["ativo"]], o["e"], k, o["preco_ref_entrada"])
            for f in FEATS_POS:
                cols[f][i] = fc[f]
            cont[i] = o["preco_ref_saida"] / fc["c_k"] - 1
        CK[k] = (aberta, cols, cont)
    for rotulo, chave in (("primario_liquido_final_positivo", "p"), ("secundario_continuacao_bruta_positiva", "s")):
        linhas, ps, ids = {}, [], []
        for k in CHECKPOINTS:
            aberta, cols, cont = CK[k]
            y = (liq > 0) if chave == "p" else (cont > 0)
            y = np.where(aberta, y, False)
            for f in FEATS_POS:
                a, lo, hi, p, nv, npos = auc_boot(cols[f], y, aberta, BI)
                ok1 = aberta & metade & np.isfinite(cols[f])
                ok2 = aberta & ~metade & np.isfinite(cols[f])
                a1 = S.auc(cols[f][ok1], y[ok1]) if ok1.sum() > 5 else float("nan")
                a2 = S.auc(cols[f][ok2], y[ok2]) if ok2.sum() > 5 else float("nan")
                linhas[f"k{k}_{f}"] = {"auc": round(a, 4), "ic95": [round(lo, 4), round(hi, 4)], "p_boot": round(p, 4), "auc_1a": round(a1, 4), "auc_2a": round(a2, 4), "n": nv, "positivos": npos}
                ps.append(p)
                ids.append(f"k{k}_{f}")
        ph = S.holm(ps)
        for i_, p in zip(ids, ph):
            L = linhas[i_]
            L["p_holm"] = round(float(p), 4)
            L["discrimina"] = bool(p < 0.05 and (L["ic95"][0] > 0.5 or L["ic95"][1] < 0.5) and ((L["auc_1a"] - 0.5) * (L["auc_2a"] - 0.5) > 0))
        q8[rotulo] = linhas
    res["Q8_durante_posicao"] = q8

    # Q9
    disc_entrada = [f for f, L in q7["rotulo_primario_liquido_positivo"].items() if L["discrimina"]]
    q9 = {"caracteristicas_de_entrada_que_discriminam": disc_entrada,
          "durante_posicao_que_discriminam_primario": [f for f, L in q8["primario_liquido_final_positivo"].items() if L["discrimina"]],
          "durante_posicao_que_discriminam_continuacao": [f for f, L in q8["secundario_continuacao_bruta_positiva"].items() if L["discrimina"]]}
    if not disc_entrada:
        q9["resposta"] = "NAO DEMONSTRADO: nenhuma caracteristica de entrada satisfaz o criterio (a) (sem poder para AUC < ~0,60 com n=429); selecao (b) nao calculada, conforme pre-registro"
    else:
        q9["walk_forward"] = {}
        for f in disc_entrada:
            ok = np.isfinite(F[f])
            a1 = S.auc(F[f][metade & ok], y_prim[metade & ok])
            med = np.median(F[f][metade & ok])
            bom = (F[f] > med) if a1 > 0.5 else (F[f] < med)
            sel = (~metade) & bom & ok
            est = np.array([float(np.mean(liq[ix][sel[ix]])) if sel[ix].any() else np.nan for ix in BI])
            lo, hi, p = S.ic_p(est, 0.0)
            q9["walk_forward"][f] = {"n_selecionadas_2a_metade": int(sel.sum()), "liquido_medio": round(float(liq[sel].mean()), 3), "ic95": [round(lo, 3), round(hi, 3)]}
        q9["resposta"] = "SIM" if any(v["ic95"][0] > 0 for v in q9["walk_forward"].values()) else "NAO DEMONSTRADO: discrimina em amostra, mas a selecao na 2a metade nao tem IC inteiramente > 0"
    # Q8: regra de saida antecipada so para (k, caracteristica) que discriminam no rotulo primario (pre-registro Q9)
    regras = {}
    for ident in q9["durante_posicao_que_discriminam_primario"]:
        k = int(ident.split("_")[0][1:])
        f = ident.split("_", 1)[1]
        aberta, cols, cont = CK[k]
        ok = aberta & np.isfinite(cols[f])
        y = liq > 0
        a1 = S.auc(cols[f][ok & metade], y[ok & metade])
        med = np.median(cols[f][ok & metade])
        ruim = (cols[f] < med) if a1 > 0.5 else (cols[f] > med)
        alvo = ok & ~metade & ruim
        alt = np.array([N[i] * (velas[ops[i]["ativo"]]["o"][ops[i]["e"] + k] / ref_e[i] - 1) - N[i] * CUSTO_IDA_VOLTA if alvo[i] else 0.0 for i in range(n)])
        dif = np.where(alvo, alt - liq, 0.0)
        est = np.array([float(np.sum(dif[ix])) for ix in BI])
        lo, hi, p = S.ic_p(est, 0.0)
        regras[ident] = {"n_sairiam_2a_metade": int(alvo.sum()), "efeito_liquido_total_usd": round(float(dif.sum()), 2), "ic95": [round(lo, 2), round(hi, 2)], "p_boot": round(p, 4),
                         "nota": "alt = saida na abertura da vela e+k com custo ida-e-volta de 0,30%; lado ruim definido na 1a metade"}
    if regras:
        ph_r = S.holm([v["p_boot"] for v in regras.values()])
        for (i_, v), pa in zip(regras.items(), ph_r):
            v["p_holm_sobre_as_regras"] = round(float(pa), 4)
    q9["q8_regra_saida_antecipada_2a_metade"] = regras
    q9["q8_regra_ic_inteiramente_positivo"] = [i for i, v in regras.items() if v["ic95"][0] > 0]
    q9["q8_regra_positiva_apos_holm"] = [i for i, v in regras.items() if v["p_holm_sobre_as_regras"] < 0.05 and v["efeito_liquido_total_usd"] > 0]
    q9["piso_economico"] = {"bruto_medio_por_op_usd": round(float(bruto.mean()), 3), "custo_medio_por_op_usd": round(float(custo.mean()), 3),
                            "excesso_24h_medio_de_entrada_bps": q1["excesso_medio_bps"]["24"]["valor"], "custo_ida_volta_bps": 30}
    res["Q9_informacao_suficiente"] = q9
    if saida:
        Path(saida).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", "utf-8")
    return res


if __name__ == "__main__":
    r = executar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(json.dumps({k: r[k] for k in ("conferencia", "Q1_entradas", "Q9_informacao_suficiente")}, ensure_ascii=False, indent=1)[:6000])
