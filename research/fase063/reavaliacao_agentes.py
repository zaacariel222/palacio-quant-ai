"""Fase 06.3 — reavaliação de MULTIVERSE, VOLUME e EINSTEIN (exploratório: períodos já consultados).

Entrada: agentes_amostras_<rótulo>.json do site (research/agentes-amostras.ts), uma amostra a cada 24 h.
Uso: python research/fase063/reavaliacao_agentes.py <pasta research/results do site>
Saída: research/fase063/results/reavaliacao_agentes.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fase06"))
import validate as v  # noqa: E402

B = 5000


def block_p(x: np.ndarray, rng, two_sided=True) -> tuple[float, list[float]]:
    """p da média ≠ 0 (ou > 0) por bootstrap em blocos de 7 amostras, série centrada."""
    x = x[~np.isnan(x)]
    n = len(x)
    if n < 30:
        return 1.0, [float("nan"), float("nan")]
    nb = math.ceil(n / 7)
    idx = (rng.integers(0, n - 6, size=(B, nb))[:, :, None] + np.arange(7)).reshape(B, -1)[:, :n]
    means = x[idx].mean(1)
    c = means - x.mean()
    p = float((np.abs(c) >= abs(x.mean())).mean()) if two_sided else float((c >= x.mean()).mean())
    return p, [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def rank(a):
    r = np.empty(len(a))
    r[np.argsort(a)] = np.arange(len(a))
    return r


def resid(y, X):
    X1 = np.column_stack([np.ones(len(y)), X])
    beta, *_ = np.linalg.lstsq(X1, y, rcond=None)
    return y - X1 @ beta


def kupiec(exceed: int, n: int, p: float) -> float:
    """Teste de Kupiec (proporção de violações); p-valor com 1 grau de liberdade."""
    if n == 0:
        return float("nan")
    x = exceed / n
    if x in (0, 1):
        lr = -2 * (n * math.log(1 - p) if x == 0 else n * math.log(p))
    else:
        lr = -2 * ((n - exceed) * math.log(1 - p) + exceed * math.log(p) - (n - exceed) * math.log(1 - x) - exceed * math.log(x))
    return math.erfc(math.sqrt(max(lr, 0) / 2))


def analyse(rows, rng):
    f = np.array([r["fwd24"] for r in rows])
    mom = np.column_stack([[r[k] for r in rows] for k in ("ret_janela", "ret_24h", "ret_7d", "ret_90d")])
    ok = np.array([r["mc"] is not None for r in rows])
    pl = np.array([r["mc"]["prob_perda"] if r["mc"] else np.nan for r in rows])
    p5 = np.array([r["mc"]["p5"] if r["mc"] else np.nan for r in rows])
    p95 = np.array([r["mc"]["p95"] if r["mc"] else np.nan for r in rows])
    f_, pl_, mom_ = f[ok], pl[ok], mom[ok]
    # --- MULTIVERSE: informação além do momento
    spear = float(np.corrcoef(rank(pl_), rank(mom_[:, 0]))[0, 1])
    r_pl = resid(pl_, mom_)
    r_f = resid(f_, mom_)
    z = (r_pl - r_pl.mean()) / (r_pl.std() + 1e-12) * (r_f - r_f.mean()) / (r_f.std() + 1e-12)
    p_inc, ci_inc = block_p(z, rng)
    r2_mom = 1 - resid(f_, mom_).var() / f_.var()
    r2_all = 1 - resid(f_, np.column_stack([mom_, pl_])).var() / f_.var()
    # --- MULTIVERSE como intervalo de risco (função alternativa)
    inside = (f_ >= p5[ok]) & (f_ <= p95[ok])
    below = int((f_ < p5[ok]).sum())
    # comparação ingênua: desvio-padrão exponencial (λ=0,94) dos retornos diários passados, normal ±1,645σ
    daily = np.array([r["ret_24h"] for r in rows])[ok]
    sig = np.full(len(daily), np.nan)
    var = None
    for i, d in enumerate(daily):
        if var is not None:
            sig[i] = math.sqrt(var)
        var = d * d if var is None else 0.94 * var + 0.06 * d * d
    m = ~np.isnan(sig)
    naive_in = (np.abs(f_[m]) <= 1.645 * sig[m])
    naive_below = int((f_[m] < -1.645 * sig[m]).sum())
    width_mc = float(np.nanmedian(p95[ok] - p5[ok]) * 100)
    width_naive = float(np.median(2 * 1.645 * sig[m]) * 100)
    multiverse = {
        "correlacao_de_postos_prob_perda_vs_retorno_da_janela": spear,
        "informacao_alem_do_momento": {"correlacao_residual": float(z.mean()), "ic95": ci_inc, "p_bilateral": p_inc,
                                       "r2_so_momento": float(r2_mom), "r2_momento_mais_multiverse": float(r2_all)},
        "intervalo_de_risco_5_95": {
            "cobertura_pct": float(inside.mean() * 100), "alvo_pct": 90.0, "violacoes_abaixo_p5_pct": below / ok.sum() * 100,
            "p_kupiec_p5": kupiec(below, int(ok.sum()), 0.05), "largura_mediana_pct": width_mc,
            "ingenuo_volatilidade_exponencial": {"cobertura_pct": float(naive_in.mean() * 100), "violacoes_abaixo_pct": naive_below / m.sum() * 100,
                                                 "p_kupiec": kupiec(naive_below, int(m.sum()), 0.05), "largura_mediana_pct": width_naive}},
    }
    # --- VOLUME: concorda × discorda da TREND
    vol = np.array([np.nan if r["volume"] is None else r["volume"] for r in rows], float)
    tr = np.array([np.nan if r["trend"] is None else r["trend"] for r in rows], float)
    def cell(mask, sign):
        x = sign[mask] * f[mask]
        return {"amostras": int(mask.sum()), "retorno_24h_seguindo_pct": float(x.mean() * 100) if mask.any() else None,
                "acerto_pct": float((x > 0).mean() * 100) if mask.any() else None}
    volume = {
        "frequencia_de_sinal_pct": float((vol != 0).mean() * 100),
        "concorda_com_trend": cell((vol != 0) & (vol == tr), vol),
        "discorda_da_trend": cell((vol != 0) & (tr != 0) & (vol != tr), vol),
        "sozinho_trend_neutra": cell((vol != 0) & (tr == 0), vol),
        "trend_sem_confirmacao_do_volume": cell((tr != 0) & (vol == 0), tr),
        "trend_com_confirmacao_do_volume": cell((tr != 0) & (vol == tr), tr),
    }
    d = np.where((tr != 0) & (vol == tr), tr * f, np.nan)
    volume["p_confirmacao_melhora_trend"] = block_p(np.where((tr != 0), tr * f, np.nan)[(tr != 0) & (vol == tr)]
                                                    - np.nanmean(np.where(tr != 0, tr * f, np.nan)), rng)[0] if np.isfinite(d).any() else None
    # --- EINSTEIN: o rótulo de regime separa retornos?
    reg = np.array([r["regime"] or "—" for r in rows])
    einstein = {lab: {"amostras": int((reg == lab).sum()), "retorno_24h_medio_pct": float(f[reg == lab].mean() * 100),
                      "volatilidade_24h_pct": float(f[reg == lab].std() * 100)} for lab in sorted(set(reg))}
    lat = reg == "lateral"
    einstein["p_lateral_vs_resto_retorno"] = block_p(np.where(lat, f, np.nan) - f.mean(), rng)[0]
    return {"multiverse": multiverse, "volume": volume, "einstein": einstein}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    fe = Path(sys.argv[1])
    rng = np.random.default_rng(v.SEED)
    out = {"natureza": "exploratória (períodos já consultados)"}
    ps, keys = [], []
    for label in ("holdout", "desenvolvimento"):
        J = json.loads((fe / f"agentes_amostras_{label}.json").read_text("utf-8"))
        out[label] = {"periodo": J["periodo"]}
        for sym, rows in J["ativos"].items():
            out[label][sym] = analyse(rows, rng)
            keys.append((label, sym))
            ps.append(out[label][sym]["multiverse"]["informacao_alem_do_momento"]["p_bilateral"])
    for (label, sym), p in zip(keys, v.holm(ps)):
        out[label][sym]["multiverse"]["informacao_alem_do_momento"]["p_holm"] = p
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "reavaliacao_agentes.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for label, sym in keys:
        r = out[label][sym]
        mv = r["multiverse"]
        print(f"\n== {label} {sym}")
        print(" MV posto(prob_perda, ret_janela)", round(mv["correlacao_de_postos_prob_perda_vs_retorno_da_janela"], 3),
              "| além do momento:", {k: (round(x, 4) if isinstance(x, float) else x) for k, x in mv["informacao_alem_do_momento"].items()})
        print(" MV intervalo:", json.dumps(mv["intervalo_de_risco_5_95"], ensure_ascii=False))
        print(" VOLUME:", json.dumps(r["volume"], ensure_ascii=False))
        print(" EINSTEIN:", json.dumps(r["einstein"], ensure_ascii=False))


if __name__ == "__main__":
    main()
