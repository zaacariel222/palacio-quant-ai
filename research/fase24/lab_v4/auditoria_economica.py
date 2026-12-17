"""Quant Lab V4 — Etapa 1: auditoria econômica de POR QUE as estratégias do V3 perderam/ganharam (dados já examinados).

    python auditoria_economica.py PASTA_1D PASTA_4H ESCOLHAS_V3.json SAIDA.json

Diagnóstico apenas. Nada aqui é confirmação. Para cada estratégia escolhida do V3 decompõe o retorno diário em:
  mercado   = exposição média × retorno médio do universo (top-30 líquidos elegíveis no dia)
  momento   = (exposição do dia − exposição média) × retorno do universo          (timing de exposição)
  seleção   = Σ w_j (r_j − retorno do universo)                                    (escolha de ativos)
  custos    = patrimônio simulado líquido − bruto (taxa + deslizamento, com a banda de 20%)
e mede giro, correlação entre ativos mantidos, número efetivo de posições, faixa de liquidez e dependência de
condições de mercado. O teste de vantagem é um bootstrap em blocos (circular, bloco de 20 dias) da média diária.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lab_v3"))
import motor_v3 as M  # noqa: E402

INICIO = "2019-01-01"
U_N = 30


def retorno_execucao(p) -> np.ndarray:
    """r[i, j]: retorno de quem decidiu no fechamento de i (compra na abertura de i+1, avalia na abertura de i+2).
    Se não há abertura em i+2 (deslistado), usa o fechamento de i+1, como o motor faz."""
    T = len(p.t); r = np.full(p.c.shape, np.nan)
    if T < 3:
        return r
    o1, o2, c1 = p.o[1:-1], p.o[2:], p.c[1:-1]
    fim = np.where(np.isfinite(o2), o2, c1)
    r[:-2] = fim / o1 - 1
    return r


def universo(ok, liq, n=U_N):
    U = np.zeros(ok.shape, bool)
    for i in range(len(ok)):
        U[i, M.top_liquidos(ok[i], liq[i], n)] = True
    return U


def decompor(W, r, U, ini):
    """Devolve séries diárias (a partir de ini) de mercado, momento, seleção e total ideal; identidade exata."""
    rr = np.where(np.isfinite(r), r, 0.0)
    m = np.array([np.nanmean(r[i, U[i]]) if np.isfinite(r[i, U[i]]).any() else 0.0 for i in range(len(r))])
    E = W.sum(axis=1)
    Eb = float(E[ini:].mean())
    total = (W * rr).sum(axis=1)
    mercado, momento = Eb * m, (E - Eb) * m
    selecao = total - E * m
    s = slice(ini, len(r) - 2)
    return {"mercado": mercado[s], "momento": momento[s], "selecao": selecao[s], "total": total[s],
            "universo": m[s], "exposicao": E[s], "exposicao_media": Eb}


def bootstrap_blocos(x, b=20, reps=2000, seed=7):
    """p unilateral de média > 0 (bootstrap circular em blocos da série centrada)."""
    x = np.asarray(x, float); n = len(x)
    if n < 2 * b:
        return float("nan")
    rng = np.random.default_rng(seed); xc = x - x.mean(); obs = x.mean()
    k = math.ceil(n / b); cont = 0
    for _ in range(reps):
        st = rng.integers(0, n, k)
        idx = (st[:, None] + np.arange(b)).ravel()[:n] % n
        cont += xc[idx].mean() >= obs
    return (cont + 1) / (reps + 1)


def n_efetivo(w):
    w = w[w > 0]
    return float(w.sum() ** 2 / (w * w).sum()) if len(w) else 0.0


def correlacao_media(p, W, ini, janela=60, passo=5):
    r = np.vstack([np.full((1, p.c.shape[1]), np.nan), p.c[1:] / p.c[:-1] - 1])
    vals, neff = [], []
    for i in range(max(ini, janela), len(p.t), passo):
        h = np.where(W[i] > 0)[0]
        if len(h) >= 1:
            neff.append(n_efetivo(W[i]))
        if len(h) < 2:
            continue
        x = r[i - janela + 1:i + 1][:, h]
        okc = np.isfinite(x).all(axis=0)
        if okc.sum() < 2:
            continue
        c = np.corrcoef(x[:, okc].T)
        vals.append(float(c[np.triu_indices_from(c, 1)].mean()))
    return (float(np.mean(vals)) if vals else float("nan"), float(np.mean(neff)) if neff else 0.0)


def anual(x):
    return round(float(np.mean(x)) * 365 * 100, 2)


def auditar(nome, p, W, r, U, ok, liq, amp, tend, ini, anos):
    d = decompor(W, r, U, ini)
    liquido = M.simular(p, W, ini); bruto = M.simular(p, W, ini, taxa=0.0, desliz=0.0)
    pl, pb = liquido["patrimonio"][ini:], bruto["patrimonio"][ini:]
    nanos = len(pl) / 365
    cagr = lambda x: (float(x[-1]) ** (1 / nanos) - 1) * 100
    corr, neff = correlacao_media(p, W, ini)
    # liquidez: seleção por faixa de posição no ranking de liquidez do dia
    faixas = {"1-10": (0, 10), "11-20": (10, 20), "21-30": (20, 30), ">30": (30, 10 ** 6)}
    sel_faixa = {k: 0.0 for k in faixas}; peso_faixa = {k: 0.0 for k in faixas}
    for i in range(ini, len(p.t) - 2):
        h = np.where(W[i] > 0)[0]
        if not len(h):
            continue
        ordem = M.top_liquidos(ok[i], liq[i], 10 ** 6); pos = {j: k for k, j in enumerate(ordem)}
        for j in h:
            k = pos.get(j, 10 ** 6)
            f = next(n for n, (a, b) in faixas.items() if a <= k < b)
            rj = r[i, j] if np.isfinite(r[i, j]) else 0.0
            sel_faixa[f] += W[i, j] * (rj - d["universo"][i - ini]); peso_faixa[f] += W[i, j]
    dias = len(p.t) - 2 - ini
    cond = {}
    for rot, masc in (("amplitude>=0,5", amp[ini:len(p.t) - 2] >= 0.5), ("amplitude<0,5", ~(amp[ini:len(p.t) - 2] >= 0.5)),
                      ("indice_acima_media100", tend[ini:len(p.t) - 2]), ("indice_abaixo_media100", ~tend[ini:len(p.t) - 2])):
        cond[rot] = {"dias": int(masc.sum()), **{k: anual(d[k][masc]) if masc.any() else None for k in ("mercado", "momento", "selecao", "total")}}
    por_ano = {}
    for a in sorted(set(anos[ini:len(p.t) - 2])):
        mk = anos[ini:len(p.t) - 2] == a
        por_ano[str(a)] = {k: anual(d[k][mk]) for k in ("mercado", "momento", "selecao", "total")}
    giro_anual = liquido["giro"] / float(np.mean(pl)) / nanos
    return {
        "estrategia": nome,
        "retorno_liquido_pct": round((float(pl[-1]) - 1) * 100, 2), "retorno_bruto_pct": round((float(pb[-1]) - 1) * 100, 2),
        "cagr_liquido_pct": round(cagr(pl), 2), "cagr_bruto_pct": round(cagr(pb), 2),
        "custo_cagr_pp": round(cagr(pb) - cagr(pl), 2),
        "taxas_e_deslizamento_sobre_capital_inicial_pct": round(liquido["taxas"] * 100, 2),
        "giro_anual_x": round(giro_anual, 1), "entradas": liquido["entradas"],
        "sharpe_liquido": round(M.sharpe(M.retornos(liquido["patrimonio"], ini)), 3),
        "queda_max_liquida_pct": round(M.queda_max(pl) * 100, 2),
        "exposicao_media": round(d["exposicao_media"], 3),
        "componentes_anualizados_pct": {k: anual(d[k]) for k in ("mercado", "momento", "selecao", "total")},
        "p_bootstrap": {k: round(bootstrap_blocos(d[k]), 4) for k in ("momento", "selecao", "total")},
        "correlacao_media_60d_entre_mantidos": round(corr, 3), "n_efetivo_medio": round(neff, 2),
        "selecao_por_faixa_de_liquidez_pct_ao_ano": {k: round(v / dias * 365 * 100, 2) for k, v in sel_faixa.items()},
        "peso_medio_por_faixa": {k: round(v / dias, 3) for k, v in peso_faixa.items()},
        "condicoes": cond, "por_ano": por_ano,
    }


def main(d1, h4, escolhas, saida):
    p = M.Painel.ler(Path(d1), "_1d.csv")
    ini = int(np.searchsorted(p.t, int(np.datetime64(INICIO, "ms").astype(np.int64))))
    ok, liq = M.elegiveis(p)
    e = json.loads(Path(escolhas).read_text(encoding="utf-8"))["escolhas"]
    r = retorno_execucao(p); U = universo(ok, liq)
    amp = M.amplitude(p, ok, 50)
    idx = np.ones(len(p.t))
    rU = np.array([np.nanmean(r[i, U[i]]) if np.isfinite(r[i, U[i]]).any() else 0.0 for i in range(len(p.t))])
    idx[2:] = np.cumprod(1 + rU[:-2])
    tend = idx > np.nan_to_num(M.media(idx[:, None], 100)[:, 0], nan=np.inf)
    anos = np.array([int(str(np.datetime64(int(t), "ms"))[:4]) for t in p.t])
    W = {"H1": M.h1(p, ok, liq, e["H1"]["N"], e["H1"]["A"]), "H2": M.h2(p, ok, liq, e["H2"]["K"], e["H2"]["L"]),
         "H3": M.h3(p, ok, liq, e["H3"]["M"])}
    if h4 != "-":
        p4 = M.Painel.ler(Path(h4), "_4h.csv")
        W["H4"] = M.h3(p, ok, liq, e["H3"]["M"], M.filtro_4h(p, p4)); del p4
    W["H5"] = M.h5(W["H1"], W["H2"], W["H3"])
    base = M.simular(p, W["H5"], ini)["patrimonio"]
    rb = np.full(len(p.t), np.nan); rb[ini:] = M.retornos(base, ini)
    f = M.escala_h6(e["H6"]["V"], rb); escala = np.ones(len(p.t))

    def grava(i, pl):
        escala[i] = f(i, pl); return escala[i]
    M.simular(p, W["H5"], ini, escala=grava)
    W["H6"] = W["H5"] * escala[:, None]
    Wu = np.where(U, 1.0 / U_N, 0.0)
    W["referencia_universo_top30"] = Wu
    out = {"aviso": "diagnóstico em dados já examinados (2019-01-01 a 2026-12-16); não é confirmação",
           "inicio": INICIO, "ativos": len(p.nomes), "dias": int(len(p.t) - ini),
           "estrategias": [auditar(k, p, w, r, U, ok, liq, amp, tend, ini, anos) for k, w in W.items()]}
    Path(saida).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in out["estrategias"]:
        c = s["componentes_anualizados_pct"]
        print(s["estrategia"], s["retorno_liquido_pct"], s["retorno_bruto_pct"], s["custo_cagr_pp"], s["giro_anual_x"],
              s["exposicao_media"], c, s["p_bootstrap"], s["correlacao_media_60d_entre_mantidos"], s["n_efetivo_medio"])


if __name__ == "__main__":
    main(*sys.argv[1:5])
