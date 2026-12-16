"""Fase 24-C — executor do Laboratório V2 (PRE_REGISTRO.md).

    python lab_v2.py dev  DADOS ESCOLHAS.json            # walk-forward 2019–2022; escolhe 1 configuração por família
    python lab_v2.py conf DADOS ESCOLHAS.json SAIDA.json # confirmação 2023–2026 com parâmetros congelados

ESCOLHAS.json é gravado no dev e precisa entrar em commit ANTES de rodar a confirmação.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parents[1] / "fase22"))
sys.path.insert(0, str(AQUI.parents[1] / "fase11"))
from motor_v2 import (CUSTO, EXAMINADOS, Painel, carteira, diario, donchian, metricas, momentum,  # noqa: E402
                      regime, reversao, rompimento_vol)
from avaliacao import sharpe_deflacionado  # noqa: E402
from estatistica import holm, indices_estacionarios  # noqa: E402

ms = lambda a, m, d=1: int(datetime(a, m, d, tzinfo=timezone.utc).timestamp() * 1000)
DEV, CONF, FIM = ms(2019, 1), ms(2023, 1), ms(2026, 12, 16)
SEMENTE, N_BOOT, BLOCO_DIAS, N_TENT = 24, 5000, 5.0, 60

GRADES = {
    "F1_tendencia": [("donchian", n) for n in (20, 55, 120)],
    "F2_reversao": [("reversao", k) for k in (1.5, 2.0, 2.5)],
    "F3_rompimento_vol": [("rompimento_vol", m) for m in (0.5, 1.0)],
    "F4_momentum": [("momentum", l) for l in (42, 168)],
}
BASE = {"donchian": donchian, "reversao": reversao, "rompimento_vol": rompimento_vol, "momentum": momentum}


def desejo(p, cfg):
    nome, par = cfg[0], cfg[1]
    d = BASE[nome](p, par)
    return regime(p, d, cfg[2]) if len(cfg) > 2 else d


def sharpe(d):
    d = np.asarray(d); sd = d.std(ddof=1) if len(d) > 1 else 0
    return float(d.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0


def comprar_manter(p, ini):
    o1 = np.vstack([p.o[1:], np.full((1, p.o.shape[1]), np.nan)]); o2 = np.vstack([p.o[2:], np.full((2, p.o.shape[1]), np.nan)])
    r = o2 / o1 - 1
    g = np.where(np.isnan(r).all(axis=1), 0.0, np.nanmean(np.where(np.isnan(r), np.nan, r), axis=1))[ini:]
    g[0] -= CUSTO; g[-1] -= CUSTO
    return g


def adaptativa(series: dict, t_ms, ini: int):
    """A cada 3 meses (~546 barras), usa a família de melhor Sharpe nos 12 meses anteriores (2190 barras)."""
    nomes = list(series); n = len(t_ms)
    g = np.zeros(n); atual = None; escolhas = []
    for t in range(ini, n):
        if (t - ini) % 546 == 0:
            ini_j = max(0, t - 2190)
            sh = {k: sharpe(diario(series[k][ini_j:t])) for k in nomes}
            novo = max(sorted(sh), key=lambda k: sh[k])
            if novo != atual and atual is not None:
                g[t] -= 2 * CUSTO
            atual = novo; escolhas.append((int(t_ms[t]), novo))
        g[t] += series[atual][t]
    return g[ini:], escolhas


def rodar(p, ini, cfgs: dict, custo=CUSTO):
    out = {}
    for nome, cfg in cfgs.items():
        g, w, ops = carteira(p, desejo(p, cfg), custo, ini)
        full = np.zeros(len(p.t)); full[ini:] = g
        out[nome] = (g, ops, full)
    return out


def dev(dados, saida):
    painel, excl = Painel.ler(Path(dados))
    p, ini = painel.recorte(DEV, CONF)
    trimestres = [ms(a, m) for a in (2020, 2021, 2022) for m in (1, 4, 7, 10)] + [CONF]
    idx_tri = [int(np.searchsorted(p.t, x)) for x in trimestres]
    def mediana(full):
        return float(np.median([sharpe(diario(full[a:b])) for a, b in zip(idx_tri, idx_tri[1:])]))
    res, escolhas = {}, {}
    for fam, grade in GRADES.items():
        cfgs = {f"{c[0]}_{c[1]}": c for c in grade}
        r = rodar(p, ini, cfgs)
        res[fam] = {k: {"sharpe_mediano_trimestral": round(mediana(v[2]), 3), **metricas(v[0], v[1])} for k, v in r.items()}
        melhor = max(sorted(cfgs), key=lambda k: res[fam][k]["sharpe_mediano_trimestral"])
        escolhas[fam] = list(cfgs[melhor])
    cfgs5 = {f"{escolhas[f][0]}_{escolhas[f][1]}_R{R}": (*escolhas[f], R) for f in GRADES for R in (300, 1200)}
    r5 = rodar(p, ini, cfgs5)
    res["F5_regime"] = {k: {"sharpe_mediano_trimestral": round(mediana(v[2]), 3), **metricas(v[0], v[1])} for k, v in r5.items()}
    m5 = max(sorted(cfgs5), key=lambda k: res["F5_regime"][k]["sharpe_mediano_trimestral"])
    escolhas["F5_regime"] = list(cfgs5[m5])
    json.dump({"gerado_em": datetime.now(timezone.utc).isoformat(), "ativos_no_dev": len(p.nomes),
               "excluidos_por_defeito": excl, "escolhas": escolhas, "desenvolvimento": res,
               "regra": "melhor Sharpe líquido mediano nas 12 janelas trimestrais de 2020–2022 (empate: ordem alfabética)"},
              open(saida, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(escolhas, indent=1))


def vizinhos(fam, cfg):
    if fam in GRADES:
        g = [c[1] for c in GRADES[fam]]; i = g.index(cfg[1])
        return [(cfg[0], g[j]) for j in (i - 1, i + 1) if 0 <= j < len(g)]
    if fam == "F5_regime":
        return [(*cfg[:2], 1200 if cfg[2] == 300 else 300)]
    return []


NA = "não se aplica"


def criterios(f, sh, sh_bh, mt, mbh, p_holm, dsr, por_ano, viz, ret_dobro):
    """Os 9 critérios do pré-registro. Cada valor é True, False ou NA (Emenda 1: critério 7 não se aplica
    à F6, que não tem livro próprio de operações; critério 8 não se aplica a F6 e F7, que não têm vizinhos)."""
    return {
        "1_sharpe_acima_do_comprar_e_manter": bool(sh > sh_bh),
        "2_retorno_acima_do_caixa": bool(mt["retorno_liquido_pct"] > 0),
        "3_bootstrap_holm_p<0,05": bool(p_holm < 0.05),
        "4_dsr>0,95": bool(dsr > 0.95),
        "5_positiva_em_3_de_4_anos": sum(1 for x in por_ano if x is not None and x > 0) >= 3,
        "6_queda_menor_que_referencia_e_ate_35%": bool(mt["queda_maxima_pct"] > mbh["queda_maxima_pct"] and mt["queda_maxima_pct"] >= -35),
        "7_pf>1,10_e_100_operacoes": NA if f == "F6_adaptativa" else bool((mt["profit_factor"] or 0) > 1.10 and mt["operacoes"] >= 100),
        "8_vizinhos_mantem_50%_do_sharpe": bool(all(v >= 0.5 * sh for v in viz)) if viz else NA,
        "9_positiva_com_custo_em_dobro": bool(ret_dobro > 0),
    }


def aprovada(crit) -> bool:
    """Aprovada só se nenhum critério falhou e ao menos os critérios aplicáveis passaram."""
    return all(v is True or v == NA for v in crit.values()) and any(v is True for v in crit.values())


def conf(dados, escolhas_arq, saida):
    esc = json.load(open(escolhas_arq))["escolhas"]
    painel, excl = Painel.ler(Path(dados), excluir=EXAMINADOS)
    p, ini = painel.recorte(CONF, FIM)
    pa, ini_a = painel.recorte(ms(2022, 1), FIM)          # histórico para a adaptativa olhar 12 meses para trás
    cfgs = {f: tuple(c) for f, c in esc.items()}
    base = rodar(p, ini, cfgs); dobro = rodar(p, ini, cfgs, 2 * CUSTO)
    ra = rodar(pa, 0, {f: cfgs[f] for f in GRADES})
    i23 = int(np.searchsorted(pa.t, CONF))
    ga, escolhas_a = adaptativa({f: ra[f][2] for f in GRADES}, pa.t, i23)
    ga2, _ = adaptativa({f: rodar(pa, 0, {f: cfgs[f]}, 2 * CUSTO)[f][2] for f in GRADES}, pa.t, i23)
    m = min(len(ga), len(base["F1_tendencia"][0]))
    series = {f: (base[f][0][:m], base[f][1], dobro[f][0][:m]) for f in cfgs}
    series["F6_adaptativa"] = (ga[:m], [], ga2[:m])
    comb = np.mean([base[f][0][:m] for f in GRADES], axis=0); comb2 = np.mean([dobro[f][0][:m] for f in GRADES], axis=0)
    series["F7_combinacao"] = (comb, [o for f in GRADES for o in base[f][1]], comb2)
    bh = comprar_manter(p, ini)[:m]; dbh = diario(bh); sh_bh = sharpe(dbh)
    mbh = metricas(bh, [])
    # T1 (como na Fase 22): bootstrap estacionário pareado da diferença de Sharpe contra o comprar-e-manter
    d = {f: diario(s[0]) for f, s in series.items()}
    obs = {f: sharpe(d[f]) - sh_bh for f in d}; exc = {f: 0 for f in d}
    for i in range(N_BOOT):
        idx = indices_estacionarios(len(dbh), BLOCO_DIAS, np.random.default_rng([SEMENTE, i]))
        sb = sharpe(dbh[idx])
        for f in d:
            if (sharpe(d[f][idx]) - sb) - obs[f] >= obs[f]:
                exc[f] += 1
    p1 = {f: (1 + exc[f]) / (N_BOOT + 1) for f in d}; ph = holm(p1)
    anos = [(ms(a, 1), ms(a + 1, 1)) for a in (2023, 2024, 2025, 2026)]
    t_series = p.t[ini:ini + m]
    out = {"gerado_em": datetime.now(timezone.utc).isoformat(), "ativos": len(p.nomes), "excluidos_por_defeito": excl,
           "periodo": [int(t_series[0]), int(t_series[-1])], "comprar_e_manter": {**mbh, "sharpe": round(sh_bh, 3)},
           "escolhas_a_adaptativa": escolhas_a, "familias": {}}
    for f, (g, ops, g2) in series.items():
        mt = metricas(g, ops)
        por_ano = []
        for a, b in anos:
            sel = (t_series >= a) & (t_series < b)
            por_ano.append(round(float(np.prod(1 + g[sel]) - 1) * 100, 2) if sel.any() else None)
        viz = []
        for vc in vizinhos(f, esc.get(f, [])):
            vg = rodar(p, ini, {"v": vc})["v"][0][:m]; viz.append(round(sharpe(diario(vg)), 3))
        dsr = sharpe_deflacionado(d[f], N_TENT)
        crit = criterios(f, sharpe(d[f]), sh_bh, mt, mbh, ph[f], dsr, por_ano, viz, float(np.prod(1 + g2) - 1))
        out["familias"][f] = {"configuracao": esc.get(f, "sem parâmetro livre"), **mt, "sharpe_diario": round(sharpe(d[f]), 3),
                              "p_t1": round(p1[f], 4), "p_holm": round(ph[f], 4), "dsr": round(dsr, 3),
                              "retorno_por_ano_pct": dict(zip(("2023", "2024", "2025", "2026"), por_ano)),
                              "sharpe_vizinhos": viz, "retorno_custo_em_dobro_pct": round(float(np.prod(1 + g2) - 1) * 100, 2),
                              "criterios": crit, "aprovada": aprovada(crit)}
    out["aprovadas"] = [f for f, v in out["familias"].items() if v["aprovada"]]
    out["decisao"] = "WAIT (nenhuma família aprovada)" if not out["aprovadas"] else "aprovadas seguem só para a Quant Arena (sombra)"
    json.dump(out, open(saida, "w"), indent=1, ensure_ascii=False, default=str)
    print(json.dumps({f: {k: v[k] for k in ("sharpe_diario", "retorno_liquido_pct", "queda_maxima_pct", "operacoes", "profit_factor", "p_holm", "dsr", "aprovada")} for f, v in out["familias"].items()}, indent=1, ensure_ascii=False))
    print("comprar_e_manter", out["comprar_e_manter"]); print("DECISÃO:", out["decisao"])


if __name__ == "__main__":
    if sys.argv[1] == "dev":
        dev(sys.argv[2], sys.argv[3])
    else:
        conf(sys.argv[2], sys.argv[3], sys.argv[4])
