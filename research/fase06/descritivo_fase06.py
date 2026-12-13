"""Fase 06 — métricas descritivas complementares das configurações JÁ CONGELADAS (nenhuma seleção ou ajuste).

Lê os parâmetros congelados de results/resultados.json e recalcula, com o mesmo código determinístico:
- decomposição de custos: taxa, deslizamento + meio spread, impacto por liquidez (funding não se aplica: à vista);
- Calmar (retorno anual composto / drawdown máximo);
- probabilidade de ruína: P(drawdown ≥ 50% em 1 ano) em 10.000 cenários de bootstrap em blocos de 7 dias
  dos retornos diários líquidos — premissa explícita: o futuro se parece com reamostragens do período medido;
- estresse: execução atrasada em 1 candle (latência) e custo extremo.
Feito para desenvolvimento (walk-forward fora da amostra não se aplica aqui: período inteiro de 2022-01 a 2026-12)
e holdout. Os vereditos C1–C7 NÃO são recalculados nem alterados.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab  # noqa: E402
import run_fase06 as r  # noqa: E402
import validate as v  # noqa: E402

RUIN_DD = 0.5


def param_of(s: str):
    return tuple(int(x) for x in s.strip("()").split(",")) if s.startswith("(") else (float(s) if "." in s else int(s))


def ruin(x: np.ndarray, scenarios=10_000, horizon=365, block=7) -> float | None:
    if len(x) < 2 * block:
        return None
    rng = np.random.default_rng(v.SEED + 2)
    hits = 0
    for done in range(0, scenarios, 1000):
        idx = v.block_indices(len(x), 1000, block, rng)
        idx = idx[:, :horizon] if len(x) >= horizon else np.tile(idx, math.ceil(horizon / len(x)))[:, :horizon]
        p = np.cumprod(1 + x[idx], axis=1)
        hits += int((np.max(1 - p / np.maximum.accumulate(p, axis=1), axis=1) >= RUIN_DD).sum())
    return hits / scenarios


def describe(b: lab.Bars, target: np.ndarray, start: int, end: int) -> dict:
    res = lab.simulate(b, target)
    m = lab.metrics(res, start, end)
    mask = (res.t >= start) & (res.t < end)
    turnover = np.abs(np.diff(np.r_[0.0, res.pos]))[mask]
    fee, slip, _ = lab.COSTS["normal"]
    total = res.cost[mask].sum()
    years = m["dias"] / 365 if m["dias"] else 0
    cagr = (1 + m["retorno_liquido_pct"] / 100) ** (1 / years) - 1 if years > 0 and m["retorno_liquido_pct"] > -100 else None
    net = r.daily_net(res, start, end)
    late = lab.simulate(b, np.r_[0.0, target[:-1]])
    return {
        "custos_pct_do_capital": {"taxas": float(fee * turnover.sum() * 100), "spread_e_deslizamento": float(slip * turnover.sum() * 100),
                                  "impacto_liquidez": float((total - (fee + slip) * turnover.sum()) * 100), "funding": "não se aplica (à vista)"},
        "calmar": (cagr / (m["drawdown_max_pct"] / 100)) if cagr is not None and m["drawdown_max_pct"] > 0 else None,
        "retorno_anual_composto_pct": cagr * 100 if cagr is not None else None,
        "prob_ruina_dd50_1ano": ruin(net),
        "estresse_latencia_1_candle_pct": lab.metrics(late, start, end)["retorno_liquido_pct"],
        "estresse_custo_extremo_pct": lab.metrics(lab.simulate(b, target, "extremo"), start, end)["retorno_liquido_pct"],
        "base_pct": m["retorno_liquido_pct"],
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    R = json.loads((HERE / "results" / "resultados.json").read_text("utf-8"))
    out, raws = {}, {}
    for e in R["avaliacoes"]:
        if e["familia"] == "forca_relativa":
            continue
        sym, tf = e["ativo"], e["tf"]
        raws.setdefault(sym, lab.load(sym))
        b = lab.resample(raws[sym], tf)
        target = lab.signal(e["familia"], b, param_of(e["parametro_congelado"]))
        row = {"desenvolvimento": describe(b, target, *r.DEV)}
        if e["holdout"]:
            row["holdout"] = describe(b, target, max(r.HOLD[0], int(b.t[0]) + r.MIN_HISTORY), r.HOLD[1])
        bh = r.entry_at(b, r.DEV[0])
        row["comprar_e_manter_desenvolvimento"] = describe(b, bh, *r.DEV)
        out[e["nome"]] = row
        print(e["nome"], flush=True)
    (HERE / "results" / "descritivo.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")


if __name__ == "__main__":
    main()
