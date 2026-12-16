"""Fase 24-H — EXPLORAÇÃO do Lab V3 em dados JÁ EXAMINADOS (2019-01-01 → 2026-12-16). Só escolhe parâmetros.

    python explorar_v3.py PASTA_1D PASTA_4H ESCOLHAS_V3.json

Regra pré-registrada: maior Sharpe líquido MEDIANO entre os 8 anos civis 2019–2026; desempate pelo menor giro.
Total de configurações avaliadas: 24 (H1 9 + H2 9 + H3 3 + H6 3; H4 e H5 sem parâmetro livre).
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

import motor_v3 as M

ms = lambda a, m=1, d=1: int(datetime(a, m, d, tzinfo=timezone.utc).timestamp() * 1000)
INI, FIM = ms(2019), ms(2026, 12, 16)
ANOS = list(range(2019, 2027))


def avaliar(p, W, ini, escala=None):
    r = M.simular(p, W, ini, escala=escala)
    ret = M.retornos(r["patrimonio"], ini)
    t = p.t[ini:]
    por_ano = []
    for a in ANOS:
        sel = (t >= ms(a)) & (t < ms(a + 1))
        por_ano.append(M.sharpe(ret[sel]) if sel.sum() > 30 else np.nan)
    eq = r["patrimonio"][ini:]
    return {"sharpe_mediano_anual": round(float(np.nanmedian(por_ano)), 3),
            "sharpe_por_ano": [round(float(x), 3) for x in por_ano],
            "retorno_total_pct": round(float(eq[-1] - 1) * 100, 2), "sharpe_total": round(M.sharpe(ret), 3),
            "queda_maxima_pct": round(M.queda_max(eq) * 100, 2), "entradas": r["entradas"], "saidas": r["saidas"],
            "giro_em_patrimonios_iniciais": round(r["giro"], 2), "taxas": round(r["taxas"], 4),
            "exposicao_media_pct": None}, ret


def melhor(res):
    return max(sorted(res), key=lambda k: (res[k]["sharpe_mediano_anual"], -res[k]["giro_em_patrimonios_iniciais"]))


def main(d1, h4, saida):
    p = M.Painel.ler(Path(d1), "_1d.csv")
    b = int(np.searchsorted(p.t, FIM)); p = p.recorte(0, b)
    ini = int(np.searchsorted(p.t, INI))
    ok, liq = M.elegiveis(p)
    out = {"tipo": "EXPLORAÇÃO em dados já examinados — não é evidência", "gerado_em": datetime.now(timezone.utc).isoformat(),
           "ativos_no_painel": len(p.nomes), "elegiveis_medios_por_dia": round(float(ok[ini:].sum(axis=1).mean()), 1),
           "resultados": {}, "escolhas": {}}
    R = out["resultados"]; rets = {}
    R["H1"] = {}
    for N in (10, 20, 30):
        for A in (20, 50, 100):
            R["H1"][f"N{N}_A{A}"], rets[("H1", N, A)] = avaliar(p, M.h1(p, ok, liq, N, A), ini)
    k1 = melhor(R["H1"]); N1, A1 = (int(x[1:]) for x in k1.split("_"))
    out["escolhas"]["H1"] = {"N": N1, "A": A1}
    R["H2"] = {}
    for K in (3, 5, 10):
        for L in (14, 28, 56):
            R["H2"][f"K{K}_L{L}"], _ = avaliar(p, M.h2(p, ok, liq, K, L), ini)
    k2 = melhor(R["H2"]); K2, L2 = (int(x[1:]) for x in k2.split("_"))
    out["escolhas"]["H2"] = {"K": K2, "L": L2}
    R["H3"] = {}
    for Mm in (50, 100, 200):
        R["H3"][f"M{Mm}"], _ = avaliar(p, M.h3(p, ok, liq, Mm), ini)
    M3 = int(melhor(R["H3"])[1:]); out["escolhas"]["H3"] = {"M": M3}
    if h4 != "-" and any(Path(h4).glob("*_4h.csv")):
        p4 = M.Painel.ler(Path(h4), "_4h.csv")
        R["H4"] = {f"M{M3}": avaliar(p, M.h3(p, ok, liq, M3, M.filtro_4h(p, p4)), ini)[0]}
    else:   # H4 não tem parâmetro livre: a escolha não depende dele; avaliação descritiva fica para depois
        R["H4"] = {}
    out["escolhas"]["H4"] = {"M": M3, "filtro_4h_barras": 120}
    W5 = M.h5(M.h1(p, ok, liq, N1, A1), M.h2(p, ok, liq, K2, L2), M.h3(p, ok, liq, M3))
    R["H5"], ret5 = {"combinacao": None}, None
    R["H5"]["combinacao"], ret5 = avaliar(p, W5, ini)
    base = np.full(len(p.t), np.nan); base[ini:] = ret5
    R["H6"] = {}
    for V in (0.20, 0.30, 0.40):
        R["H6"][f"V{int(V * 100)}"], _ = avaliar(p, W5, ini, escala=M.escala_h6(V, base))
    out["escolhas"]["H6"] = {"V": int(melhor(R["H6"])[1:]) / 100}
    out["configuracoes_avaliadas"] = sum(len(v) for k, v in R.items() if k in ("H1", "H2", "H3", "H6"))
    Path(saida).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out["escolhas"]), out["configuracoes_avaliadas"])
    for h, v in R.items():
        for k, x in v.items():
            print(h, k, x["sharpe_mediano_anual"], x["retorno_total_pct"], x["queda_maxima_pct"], x["entradas"], flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
