"""Fase 06.2 — forense do prejuízo do sistema de agentes do site no período 2018-07 → 2021-12 (exploratório, F62-F).

Lê o replay já executado (holdout_fase06.json do site) e os candles de 1 h do backend. Não roda o sistema de novo.
Uso: python research/fase062/forense.py <holdout_fase06.json>
Saída: research/fase062/results/forense.json
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fase06"))
import lab  # noqa: E402

HOUR = 3_600_000
WINDOW = 499            # research/engine.ts: candles vistos pelo sistema a cada decisão
CAPITAL = 10_000.0
SEED = 20261213


def ts(s: str) -> int:
    return int(datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp() * 1000)


def analyse(sym: str, a: dict, de: int, ate: int) -> dict:
    b = lab.load(sym)
    t, o, c = b.t, b.o, b.c
    full = a["variantes"]["completo"]
    trades = a["operacoes_completo"]
    period = (t >= de) & (t < ate)
    idx = np.flatnonzero(period)
    hours = len(idx)
    # --- tempo investido e exposição de capital
    inpos = np.zeros(len(t), bool)
    expo_value_hours = 0.0
    dur = []
    for tr in trades:
        e, x = ts(tr["entrada"]), ts(tr["saida"])
        m = (t >= e - e % HOUR) & (t < x)
        inpos |= m
        h = max((x - e) / HOUR, 1e-9)
        dur.append(h)
        expo_value_hours += tr["valor"] * h
    time_in = float(inpos[period].mean())
    avg_capital_fraction = expo_value_hours / (CAPITAL * hours)
    # --- retorno do mercado dentro e fora de posição (log, hora a hora)
    lr = np.zeros(len(t))
    lr[1:] = np.log(c[1:] / c[:-1])
    mk_in = float(np.expm1(lr[period & inpos].sum()))
    mk_out = float(np.expm1(lr[period & ~inpos].sum()))
    # --- HALT por lacunas: horas cuja janela de 499 candles contém uma lacuna
    gap = np.zeros(len(t), bool)
    gap[1:] = np.diff(t) != HOUR
    cg = np.cumsum(gap)
    halt_gap = np.zeros(len(t), bool)
    halt_gap[WINDOW:] = (cg[WINDOW:] - cg[:-WINDOW]) > 0
    halt_hours = int(halt_gap[period].sum())
    mk_halt = float(np.expm1(lr[period & halt_gap].sum()))
    # --- comprar e manter com a MESMA exposição média de capital (peso constante rebalanceado por hora)
    w = avg_capital_fraction
    bh_equal = float(np.prod(1 + w * np.expm1(lr[period])) - 1)
    bh_full = float(c[idx[-1]] / o[idx[0]] - 1)
    # --- qualidade das entradas e saídas: retorno das 24 h seguintes vs. média incondicional
    fwd = np.full(len(t), np.nan)
    fwd[:-24] = c[24:] / c[:-24] - 1
    pos_of = {int(v): i for i, v in enumerate(t)}

    def f24(s):
        k = pos_of.get(ts(s) - ts(s) % HOUR)
        return None if k is None else fwd[k]
    base = float(np.nanmean(fwd[period]))
    ent = np.array([f24(tr["entrada"]) for tr in trades], float)
    ex = np.array([f24(tr["saida"]) for tr in trades], float)
    by_exit = {}
    for tr, xf in zip(trades, ex):
        r = by_exit.setdefault(tr["motivo_saida"], {"operacoes": 0, "liquido_usdt": 0.0, "bruto_usdt": 0.0, "f24": []})
        r["operacoes"] += 1
        r["liquido_usdt"] += tr["liquido"]
        r["bruto_usdt"] += tr["bruto"]
        if not np.isnan(xf):
            r["f24"].append(xf)
    for r in by_exit.values():
        f = np.array(r.pop("f24"))
        r["retorno_24h_apos_saida_pct"] = float(f.mean() * 100) if len(f) else None
        r["fracao_em_que_o_preco_subiu_depois_pct"] = float((f > 0).mean() * 100) if len(f) else None
    # --- controle aleatório: mesmas durações, mesmo valor, mesmo custo por operação, entradas sorteadas fora de lacunas
    rng = np.random.default_rng(SEED)
    cost_frac = (full["taxas"] + full["deslizamento"]) / sum(tr["valor"] for tr in trades)
    valor = np.array([tr["valor"] for tr in trades])
    dur_h = np.maximum(np.round(dur).astype(int), 1)
    starts_ok = idx[:-max(dur_h) - 1]
    sims = np.empty(2000)
    for s in range(2000):
        st = rng.choice(starts_ok, len(trades))
        g = c[st + dur_h] / o[st] - 1
        sims[s] = float((valor * (g - cost_frac)).sum())
    gross = full["resultado_bruto"]
    return {
        "periodo_horas": hours,
        "operacoes": full["operacoes"],
        "operacoes_por_ano": full["operacoes"] / (hours / 8766),
        "duracao_mediana_h": float(np.median(dur)),
        "retorno_bruto_usdt": gross,
        "custos_usdt": {"taxas": full["taxas"], "deslizamento": full["deslizamento"], "total": full["taxas"] + full["deslizamento"],
                         "percentual_do_bruto": (full["taxas"] + full["deslizamento"]) / gross * 100 if gross > 0 else None,
                         "por_operacao_pct_do_valor": cost_frac * 100},
        "resultado_liquido_usdt": full["resultado_liquido"],
        "tempo_investido_pct": time_in * 100,
        "exposicao_media_de_capital_pct": avg_capital_fraction * 100,
        "decisoes": full["decisoes"],
        "horas_em_halt": full["horas_em_halt"],
        "horas_com_lacuna_na_janela_de_499": halt_hours,
        "mercado_durante_halt_por_lacuna_pct": mk_halt * 100,
        "mercado_enquanto_posicionado_pct": mk_in * 100,
        "mercado_enquanto_em_caixa_pct": mk_out * 100,
        "comprar_e_manter_100pct": bh_full * 100,
        "comprar_e_manter_mesma_exposicao_media_usdt": bh_equal * CAPITAL,
        "qualidade_entradas": {"retorno_24h_medio_apos_entrada_pct": float(np.nanmean(ent) * 100),
                                "retorno_24h_incondicional_pct": base * 100},
        "qualidade_saidas_por_motivo": by_exit,
        "controle_aleatorio_mesmas_duracoes_e_custos": {
            "resultado_mediano_usdt": float(np.median(sims)), "p5_usdt": float(np.percentile(sims, 5)),
            "p95_usdt": float(np.percentile(sims, 95)),
            "fracao_aleatorio_melhor_que_sistema_pct": float((sims >= full["resultado_liquido"]).mean() * 100)},
        "ablacao": {k: v["resultado_liquido"] for k, v in a["variantes"].items()},
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    H = json.loads(Path(sys.argv[1]).read_text("utf-8"))
    de, ate = ts(H["de"][:16].replace("T", " ")), ts(H["ate"][:16].replace("T", " "))
    out = {"natureza": "exploratória (período já consultado)", "de": H["de"], "ate": H["ate"],
           "ativos": {s: analyse(s, a, de, ate) for s, a in H["ativos"].items()}}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "forense.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for s, r in out["ativos"].items():
        print(s, json.dumps({k: r[k] for k in r if k not in ("ablacao", "decisoes")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
