"""Quant Lab V4 — Etapa 4: validação sobre DADOS DE PESQUISA (já examinados) e congelamento das escolhas.

    python validar_v4.py PASTA_1D SAIDA_DIR

Gera SAIDA_DIR/RESULTADO_V4.json e SAIDA_DIR/ESCOLHAS_V4.json. Regras: PRE_REGISTRO_V4.md + Emenda 1.
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path
from statistics import NormalDist

import numpy as np

import motor_v4 as V
from motor_v4 import M
from auditoria_economica import bootstrap_blocos, retorno_execucao, universo

INICIO = "2019-01-01"
DOBRAS = [2021, 2022, 2023, 2024, 2025, 2026]
GRADE = {
    "A": [{"L": 30, "K": 3}, {"L": 30, "K": 5}, {"L": 90, "K": 3}, {"L": 90, "K": 5}],
    "B": [{"M": 50}, {"M": 100}],
    "C": [{"z": -1.5}, {"z": -2.0}],
    "D": [{"N": 20}, {"N": 55}],
}
N_TENTATIVAS = 130
REPS = 5000


def nome(h, cfg):
    return h + "_" + "_".join(f"{k}{v}" for k, v in cfg.items())


def sinal(cx, h, cfg):
    return {"A": lambda: V.sinal_A(cx, cfg["L"], cfg["K"]), "B": lambda: V.sinal_B(cx, cfg["M"]),
            "C": lambda: V.sinal_C(cx, cfg["z"]), "D": lambda: V.sinal_D(cx, cfg["N"])}[h]()


def sharpe(r):
    r = np.asarray(r, float); sd = r.std(ddof=1) if len(r) > 1 else 0.0
    return float(r.mean() / sd * math.sqrt(365)) if sd > 0 else 0.0


def queda(r):
    x = np.cumprod(1 + np.asarray(r)); return float((x / np.maximum.accumulate(x) - 1).min()) if len(x) else 0.0


def sharpe_por_ano(r, anos):
    return {int(a): sharpe(r[anos == a]) for a in np.unique(anos)}


def escolher(res, h, anos_treino):
    """Melhor Sharpe líquido MEDIANO por ano no treino; desempate pelo menor giro no treino. Nunca pelo retorno total."""
    melhor = None
    for cfg in GRADE[h]:
        n = nome(h, cfg); x = res[n]
        med = float(np.median([x["sharpe_ano"][a] for a in anos_treino]))
        giro = float(x["giro"][np.isin(x["anos"], anos_treino)].sum())
        chave = (-med, giro)
        if melhor is None or chave < melhor[0]:
            melhor = (chave, cfg)
    return melhor[1]


def metricas_ops(ops):
    pnl = np.array([o[2] for o in ops]); cus = np.array([o[3] for o in ops])
    if not len(pnl):
        return {"operacoes": 0, "profit_factor": None, "expectativa_por_operacao_pct": None, "acerto_pct": None}
    g, l = pnl[pnl > 0].sum(), -pnl[pnl < 0].sum()
    return {"operacoes": int(len(pnl)), "profit_factor": round(float(g / l), 3) if l > 0 else None,
            "expectativa_por_operacao_pct": round(float(np.mean(pnl)) * 100, 4),          # % do capital inicial (Emenda 2)
            "retorno_medio_sobre_custo_pct": round(float(pnl.sum() / cus.sum()) * 100, 3),
            "media_simples_das_razoes_pct": round(float(np.mean(pnl / np.maximum(cus, 1e-12))) * 100, 3),
            "acerto_pct": round(float((pnl > 0).mean()) * 100, 1)}


def holm(ps):
    ordem = sorted(ps, key=ps.get); m = len(ps); out = {}; mx = 0.0
    for k, h in enumerate(ordem):
        mx = max(mx, min(1.0, (m - k) * ps[h])); out[h] = mx
    return out


def dsr(r, var_sr, n=N_TENTATIVAS):
    """Sharpe deflacionado (Bailey & López de Prado) em base diária."""
    r = np.asarray(r); T = len(r); sd = r.std(ddof=1)
    if sd == 0 or T < 30:
        return 0.0
    sr = r.mean() / sd; g = 0.5772156649; Z = NormalDist().inv_cdf
    sr0 = math.sqrt(max(var_sr, 1e-12)) * ((1 - g) * Z(1 - 1 / n) + g * Z(1 - 1 / (n * math.e)))
    sk = float(((r - r.mean()) ** 3).mean() / sd ** 3); ku = float(((r - r.mean()) ** 4).mean() / sd ** 4)
    den = math.sqrt(max(1 - sk * sr + (ku - 1) / 4 * sr * sr, 1e-12))
    return float(NormalDist().cdf((sr - sr0) * math.sqrt(T - 1) / den))


def main(d1, saida):
    t0 = time.time(); saida = Path(saida); saida.mkdir(parents=True, exist_ok=True)
    p = M.Painel.ler(Path(d1), "_1d.csv"); cx = V.Contexto(p)
    ini = int(np.searchsorted(p.t, int(np.datetime64(INICIO, "ms").astype(np.int64))))
    anos = cx.anos[ini:]
    # índice de regime adverso (o mesmo da auditoria): cesta dos 30 líquidos, abaixo da média de 100 dias
    rex = retorno_execucao(p); U = universo(cx.ok, cx.liq)
    rU = np.array([np.nanmean(rex[i, U[i]]) if np.isfinite(rex[i, U[i]]).any() else 0.0 for i in range(len(p.t))])
    idx = np.ones(len(p.t)); idx[2:] = np.cumprod(1 + rU[:-2])
    adverso = (idx < np.nan_to_num(M.media(idx[:, None], 100)[:, 0], nan=-np.inf))[ini:]

    sinais, res = {}, {}

    def rodar(n, S, **kw):
        x = V.simular(cx, S, ini, **kw)
        r = V.retornos_diarios(x["patrimonio"], ini)
        return {"r": r, "giro": x["giro"][ini:], "anos": anos, "ops": x["operacoes"], "eventos": x["eventos_risco"],
                "expo": x["exposicao"][ini:], "sharpe_ano": sharpe_por_ano(r, anos)}

    for h, cfgs in GRADE.items():
        for cfg in cfgs:
            n = nome(h, cfg); sinais[n] = sinal(cx, h, cfg)
            res[n] = rodar(n, sinais[n])
            res[n + "|sem_risco"] = rodar(n, sinais[n], usar_risco=False)
            print(n, round(time.time() - t0), flush=True)

    def F_de(escolha):
        n = "F[" + ",".join(nome(h, escolha[h]) for h in "ABCD") + "]"
        if n not in res:
            sinais[n] = V.sinal_F(*(sinais[nome(h, escolha[h])] for h in "ABCD"))
            res[n] = rodar(n, sinais[n])
        return n

    # ---------------- walk-forward ancorado
    wf = {h: {"dobras": {}, "r": [], "ops": [], "anos": []} for h in "ABCDF"}
    for y in DOBRAS:
        treino = list(range(2019, y)); esc = {h: escolher(res, h, treino) for h in "ABCD"}
        for h in "ABCDF":
            n = F_de(esc) if h == "F" else nome(h, esc[h])
            mk = anos == y; x = res[n]
            wf[h]["dobras"][y] = {"escolhida": n, "retorno_pct": round((float(np.prod(1 + x["r"][mk])) - 1) * 100, 2),
                                  "sharpe": round(sharpe(x["r"][mk]), 3)}
            wf[h]["r"].append(x["r"][mk]); wf[h]["anos"].append(anos[mk])
            wf[h]["ops"] += [o for o in x["ops"] if cx.anos[o[0]] == y]
    final = {h: escolher(res, h, list(range(2019, 2027))) for h in "ABCD"}
    nF = F_de(final)

    # ---------------- benchmarks no período fora da amostra (2021 → fim)
    oos = anos >= DOBRAS[0]; i_oos = ini + int(np.argmax(oos))
    jb = cx.jb
    W_btc = np.zeros(p.c.shape); W_btc[:, jb] = 1.0
    W20 = np.zeros(p.c.shape); W20[:, cx.top[i_oos]] = 1.0 / V.N_TOP
    rb = V.retornos_diarios(V.simular(cx, W_btc, i_oos, usar_risco=False, banda=1e12, teto_fixo=1.0)["patrimonio"], i_oos)
    r20 = V.retornos_diarios(V.simular(cx, W20, i_oos, usar_risco=False, banda=1e12, teto_fixo=1.0)["patrimonio"], i_oos)
    bench = {"caixa": {"sharpe": 0.0, "retorno_pct": 0.0, "queda_max_pct": 0.0},
             "btc_comprar_e_manter": {"sharpe": round(sharpe(rb), 3), "retorno_pct": round((np.prod(1 + rb) - 1) * 100, 2), "queda_max_pct": round(queda(rb) * 100, 2)},
             "cesta_20_sem_rebalancear": {"sharpe": round(sharpe(r20), 3), "retorno_pct": round((np.prod(1 + r20) - 1) * 100, 2), "queda_max_pct": round(queda(r20) * 100, 2)}}

    # ---------------- variância dos Sharpes das tentativas do V4 (para o DSR)
    srs = [res[nome(h, c)]["r"].mean() / max(res[nome(h, c)]["r"].std(ddof=1), 1e-12) for h in GRADE for c in GRADE[h]]
    var_sr = float(np.var(srs, ddof=1))

    # ---------------- custo dobrado e atraso para as escolhas de cada dobra (todas as hipóteses)
    def wf_variante(h, **kw):
        partes = []
        for y in DOBRAS:
            n = wf[h]["dobras"][y]["escolhida"]; chave = n + "|" + json.dumps(kw, sort_keys=True)
            if chave not in res:
                res[chave] = rodar(chave, sinais[n], **kw)
            partes.append(res[chave]["r"][anos == y])
        return np.concatenate(partes)

    def robustez(h):
        """Sensibilidade (±50% nos parâmetros, ±25% em cada limite de risco) e perturbação (retirar 10% dos ativos ×100,
        ruído de ±0,2% nas aberturas). Base: escolha final, 2019–2026 (dados de pesquisa)."""
        nb = nF if h == "F" else nome(h, final[h]); sb = sharpe(res[nb]["r"]); Sb = sinais[nb]
        sens = {}
        if h != "F":
            for k, v in final[h].items():
                for f in (0.5, 1.5):
                    nv = round(v * f, 4) if k == "z" else max(1, int(round(v * f)))
                    cfg = {**final[h], k: nv}
                    sens[f"{k}={nv}"] = sharpe(rodar("s", sinal(cx, h, cfg))["r"])
        for k, v in V.RV.LIMITES.items():
            for f in (0.75, 1.25):
                nv = max(1, int(round(v * f))) if k == "dias_disjuntor" else round(v * f, 4)
                sens[f"{k}={nv}"] = sharpe(rodar("s", Sb, limites={k: nv})["r"])
        ok_sens = all(x > 0 and x >= 0.5 * sb for x in sens.values())
        rng = np.random.default_rng(11); K = len(p.nomes); drops = []
        for _ in range(int(os.environ.get("V4_SO_TESTE_SORTEIOS", 100))):
            fora = set(rng.choice([j for j in range(K) if j != jb], size=K // 10, replace=False).tolist())
            cols = [j for j in range(K) if j not in fora]
            c2 = cx.subconjunto(cols)
            if h == "F":
                S2 = V.sinal_F(*(sinal(c2, g, final[g]) for g in "ABCD"))
            else:
                S2 = sinal(c2, h, final[h])
            drops.append(sharpe(V.retornos_diarios(V.simular(c2, S2, ini)["patrimonio"], ini)))
        ruido = p.o * (1 + np.random.default_rng(12).uniform(-0.002, 0.002, p.o.shape))
        s_ruido = sharpe(V.retornos_diarios(V.simular(cx, Sb, ini, aberturas=ruido)["patrimonio"], ini))
        p5 = float(np.percentile(drops, 5))
        return {"sharpe_base_2019_2026": round(sb, 3), "sensibilidade": {k: round(x, 3) for k, x in sens.items()},
                "sensibilidade_ok": ok_sens, "retirar_10pct_ativos_p5_sharpe": round(p5, 3),
                "ruido_aberturas_sharpe": round(s_ruido, 3), "perturbacao_ok": p5 > 0 and s_ruido > 0}

    resumo, ps = {}, {}
    for h in "ABCDF":
        r = np.concatenate(wf[h]["r"]); a = np.concatenate(wf[h]["anos"])
        ad = adverso[oos]
        mo = metricas_ops(wf[h]["ops"])
        c_rm = min(1.0, r.std(ddof=1) / rb.std(ddof=1)) if rb.std() > 0 else 0.0
        r_rm = c_rm * rb
        ps[h] = bootstrap_blocos(r, reps=REPS)
        p_vs = bootstrap_blocos(r - r_rm, reps=REPS)
        r2 = wf_variante(h, custo=2.0); r_at = wf_variante(h, atraso=1)
        resumo[h] = {
            "fora_da_amostra_2021_2026": {
                "retorno_pct": round((float(np.prod(1 + r)) - 1) * 100, 2), "sharpe": round(sharpe(r), 3),
                "queda_max_pct": round(queda(r) * 100, 2), **mo,
                "dobras_positivas": int(sum(v["retorno_pct"] > 0 for v in wf[h]["dobras"].values())),
                "retorno_anualizado_regime_adverso_pct": round(float(np.mean(r[ad])) * 365 * 100, 2) if ad.any() else None,
                "exposicao_media": round(float(np.mean(np.concatenate([res[wf[h]["dobras"][y]["escolhida"]]["expo"][anos == y] for y in DOBRAS]))), 3),
                "p_bootstrap_media_maior_que_zero": round(ps[h], 4),
                "btc_ajustado_ao_risco": {"escala": round(c_rm, 3), "sharpe": round(sharpe(r_rm), 3), "p_diferenca": round(p_vs, 4)},
                "custo_dobrado_retorno_pct": round((float(np.prod(1 + r2)) - 1) * 100, 2),
                "atraso_1_dia_retorno_pct": round((float(np.prod(1 + r_at)) - 1) * 100, 2), "atraso_1_dia_sharpe": round(sharpe(r_at), 3),
                "dsr": round(dsr(r, var_sr), 4)},
            "dobras": wf[h]["dobras"]}
    ph = holm(ps)

    # ---------------- critérios
    for h in "ABCDF":
        x = resumo[h]["fora_da_amostra_2021_2026"]
        crit = {
            "1_sharpe_maior_que_1": x["sharpe"] > 1,
            "2_queda_max_ate_25": x["queda_max_pct"] >= -25,
            "3_profit_factor_maior_que_1_3": x["profit_factor"] is not None and x["profit_factor"] > 1.3,
            "4_expectativa_positiva_p_holm": (x["expectativa_por_operacao_pct"] or 0) > 0 and ph[h] < 0.05,
            "5_robustez_dobras_e_regime": x["dobras_positivas"] >= 4 and (x["retorno_anualizado_regime_adverso_pct"] or 0) >= -5,
            "6_supera_benchmarks_em_risco": (x["sharpe"] > bench["btc_comprar_e_manter"]["sharpe"] and x["sharpe"] > x["btc_ajustado_ao_risco"]["sharpe"]
                                             and x["sharpe"] > bench["cesta_20_sem_rebalancear"]["sharpe"] and x["btc_ajustado_ao_risco"]["p_diferenca"] < 0.05),
            "7_dsr_maior_que_0_95": x["dsr"] > 0.95,
            "8_positiva_com_custo_dobrado": x["custo_dobrado_retorno_pct"] > 0,
        }
        resumo[h]["p_holm"] = round(ph[h], 4)
        passa13 = crit["1_sharpe_maior_que_1"] and crit["2_queda_max_ate_25"] and crit["3_profit_factor_maior_que_1_3"]
        if passa13 or os.environ.get("V4_SO_TESTE_FORCAR_ROBUSTEZ"):   # variável usada só no teste sintético
            rob = robustez(h)
            rob_ok = rob["sensibilidade_ok"] and rob["perturbacao_ok"] and x["atraso_1_dia_sharpe"] > 0
        else:
            rob, rob_ok = "não executado: reprovada nos critérios 1–3 (Emenda 1, item 6)", False
        crit["5_robustez_dobras_e_regime"] = crit["5_robustez_dobras_e_regime"] and rob_ok
        resumo[h]["robustez"] = rob
        resumo[h]["criterios"] = {k: bool(v) for k, v in crit.items()}
        resumo[h]["candidata_a_confirmacao"] = bool(all(bool(v) for v in crit.values()))

    # ---------------- tabela da grade inteira (2019–2026, pesquisa) — todas as configurações, nenhuma omitida
    grade = {}
    for n, x in res.items():
        if "|{" in n:
            continue
        r = x["r"]
        grade[n] = {"retorno_pct": round((float(np.prod(1 + r)) - 1) * 100, 2), "sharpe": round(sharpe(r), 3),
                    "sharpe_mediano_anual": round(float(np.median(list(x["sharpe_ano"].values()))), 3),
                    "queda_max_pct": round(queda(r) * 100, 2), "exposicao_media": round(float(x["expo"].mean()), 3),
                    "giro_anual_x": round(float(x["giro"].sum()) / (len(r) / 365), 1), **metricas_ops(x["ops"]),
                    "eventos_disjuntor": sum(1 for e in x["eventos"] if e[1] == "disjuntor")}

    escolhas = {"congelado_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "regra": "Sharpe líquido mediano anual 2019–2026, desempate pelo menor giro (PRE_REGISTRO_V4 §4.2)",
                "escolhas": {**{h: final[h] for h in "ABCD"}, "F": {h: final[h] for h in "ABCD"}},
                "configuracoes_avaliadas": len(GRADE["A"]) + len(GRADE["B"]) + len(GRADE["C"]) + len(GRADE["D"]) + 1}
    out = {"aviso": "dados de pesquisa já examinados (2019-01-01 a 2026-12-16): nada aqui é confirmação",
           "ativos": len(p.nomes), "segundos": round(time.time() - t0), "benchmarks_2021_2026": bench,
           "variancia_sharpe_diario_tentativas": var_sr, "n_tentativas_dsr": N_TENTATIVAS,
           "hipoteses": resumo, "grade_2019_2026": grade, "escolhas_finais": escolhas["escolhas"], "F_final": nF}
    (saida / "RESULTADO_V4.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    (saida / "ESCOLHAS_V4.json").write_text(json.dumps(escolhas, ensure_ascii=False, indent=1), encoding="utf-8")
    for h in "ABCDF":
        x = resumo[h]["fora_da_amostra_2021_2026"]
        print(h, x["retorno_pct"], x["sharpe"], x["queda_max_pct"], x["profit_factor"], x["operacoes"], resumo[h]["p_holm"],
              x["dsr"], sum(resumo[h]["criterios"].values()), "/8")
    print("benchmarks", bench, "segundos", round(time.time() - t0))


if __name__ == "__main__":
    main(*sys.argv[1:3])
