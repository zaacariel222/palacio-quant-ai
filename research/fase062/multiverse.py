"""Fase 06.2 — investigação do MULTIVERSE (F62-MV, exploratório).

Entrada: multiverse_<rótulo>.json do site (research/multiverse.ts), uma amostra a cada 24 h.
Uso: python research/fase062/multiverse.py <pasta research/results do site>
Saída: research/fase062/results/multiverse.json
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

COST_RT = 0.0030   # custo de ida e volta medido no replay do site (0,30% do valor)
B = 10_000
SEED = 20261213


def binom_sf(k: int, n: int, p: float = 0.5) -> float:
    """P(X >= k), X ~ Binomial(n, p), exato em log."""
    lp = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p) + (n - i) * math.log(1 - p) for i in range(k, n + 1)]
    m = max(lp)
    return float(math.exp(m) * sum(math.exp(x - m) for x in lp))


def block_diff_p(x: np.ndarray, rng) -> tuple[float, list[float]]:
    """p unilateral de média(x) > 0 por bootstrap em blocos de 7 amostras (7 dias), centrado."""
    n = len(x)
    nb = math.ceil(n / 7)
    starts = rng.integers(0, n - 6, size=(B, nb))
    idx = (starts[:, :, None] + np.arange(7)).reshape(B, -1)[:, :n]
    means = x[idx].mean(1)
    centred = means - x.mean()
    return float((centred >= x.mean()).mean()), [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def run_length(s: np.ndarray) -> float:
    ch = np.flatnonzero(np.diff(s) != 0)
    return float(len(s) / (len(ch) + 1))


def analyse(rows: list[dict], rng) -> dict:
    s = np.array([r["sinal"] if r["sinal"] is not None else 0 for r in rows], float)
    f = np.array([r["fwd24"] for r in rows])
    rw = np.array([r["ret_janela"] for r in rows])
    r90 = np.array([r["ret_90d"] for r in rows])
    act = s != 0
    n_act = int(act.sum())
    hit = (np.sign(f[act]) == s[act])
    up_rate_all = float((f > 0).mean())
    always_long_hit_same = float((f[act] > 0).mean())
    mom = np.sign(rw)
    agree_mom = float((s[act] == mom[act]).mean())
    mom_hit = float((np.sign(f) == mom).mean())
    # diferença amostra a amostra: acerto do MULTIVERSE − acerto de "sempre alta" nas mesmas amostras
    d = hit.astype(float) - (f[act] > 0).astype(float)
    p_vs_long, ci_vs_long = block_diff_p(d, rng)
    # economia: comprado quando +1, caixa caso contrário, 24 h por amostra, custo a cada mudança de posição
    pos = (s > 0).astype(float)
    turns = np.abs(np.diff(np.r_[0.0, pos]))
    net_mv = pos * f - turns * COST_RT / 2
    net_long = f.copy()
    net_long[0] -= COST_RT / 2
    diff = net_mv - net_long
    p_econ, _ = block_diff_p(diff, rng)
    reg = {}
    for name, m in (("alta", r90 > 0.1), ("baixa", r90 < -0.1), ("lateral", (r90 >= -0.1) & (r90 <= 0.1))):
        mm = m & act
        reg[name] = {"sinais": int(mm.sum()), "acerto_pct": float((np.sign(f[mm]) == s[mm]).mean() * 100) if mm.any() else None,
                     "sempre_alta_mesmas_amostras_pct": float((f[mm] > 0).mean() * 100) if mm.any() else None}
    hits_series = np.where(act, (np.sign(f) == s).astype(float), np.nan)
    hs = hits_series[~np.isnan(hits_series)]
    return {
        "amostras": len(rows), "sinais_emitidos": n_act, "sinais_alta": int((s > 0).sum()), "sinais_baixa": int((s < 0).sum()),
        "distribuicao_das_classes": {"fracao_24h_positivas_pct": up_rate_all * 100},
        "acerto_pct": float(hit.mean() * 100),
        "ingenuo_sempre_alta_mesmas_amostras_pct": always_long_hit_same * 100,
        "ingenuo_momento_sinal_da_janela_pct": mom_hit * 100,
        "concordancia_com_sinal_do_retorno_da_janela_pct": agree_mom * 100,
        "p_binomial_vs_50pct": binom_sf(int(hit.sum()), n_act),
        "diferenca_vs_sempre_alta_pp": float(d.mean() * 100), "ic95_diferenca_pp": [x * 100 for x in ci_vs_long],
        "p_bootstrap_vs_sempre_alta": p_vs_long,
        "independencia": {"duracao_media_do_mesmo_sinal_amostras": run_length(s),
                           "autocorrelacao_lag1_dos_acertos": float(np.corrcoef(hs[:-1], hs[1:])[0, 1]),
                           "n_efetivo_aproximado": int(n_act / max(run_length(s), 1))},
        "vazamento_temporal": "nenhum: a janela termina no candle t e o alvo é close(t+24)/close(t); semente fixa (42) no Monte Carlo",
        "por_regime_90d": reg,
        "economico_seguindo_so_o_sinal": {"retorno_total_pct": float(np.expm1(np.log1p(net_mv).sum()) * 100),
                                          "sempre_comprado_pct": float(np.expm1(np.log1p(net_long).sum()) * 100),
                                          "mudancas_de_posicao": int(turns.sum()), "p_bootstrap_melhor_que_sempre_comprado": p_econ},
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    fe = Path(sys.argv[1])
    rng = np.random.default_rng(SEED)
    out, keys, ps = {"natureza": "exploratória (períodos já consultados)"}, [], []
    for label in ("holdout", "desenvolvimento"):
        J = json.loads((fe / f"multiverse_{label}.json").read_text("utf-8"))
        out[label] = {"periodo": J["periodo"]}
        for sym, rows in J["ativos"].items():
            out[label][sym] = analyse(rows, rng)
            keys.append((label, sym))
            ps.append(out[label][sym]["p_bootstrap_vs_sempre_alta"])
    for (label, sym), p in zip(keys, v.holm(ps)):
        out[label][sym]["p_holm_vs_sempre_alta"] = p
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "multiverse.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for label, sym in keys:
        r = out[label][sym]
        print(label, sym, {k: r[k] for k in ("sinais_emitidos", "acerto_pct", "ingenuo_sempre_alta_mesmas_amostras_pct", "ingenuo_momento_sinal_da_janela_pct",
                                             "concordancia_com_sinal_do_retorno_da_janela_pct", "p_binomial_vs_50pct", "diferenca_vs_sempre_alta_pp",
                                             "p_holm_vs_sempre_alta")}, r["independencia"], r["economico_seguindo_so_o_sinal"])


if __name__ == "__main__":
    main()
