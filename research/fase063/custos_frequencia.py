"""Fase 06.3 — estudo de custos e frequência de operação (somente simulação, exploratório).

Padronização (igual para todas as linhas):
- capital: posição 0 ou 100% do capital, sem alavancagem, só compra;
- execução: sinal no fechamento, execução na abertura seguinte (lab.simulate);
- custos: cenário "normal" do laboratório (taxa 0,10% + deslizamento 0,05% por lado + impacto) e "elevado";
- datas: mesmo segmento para todas as estratégias; períodos já consultados → exploratório;
- risco: Sharpe, Calmar, drawdown e retorno por unidade de exposição; nada é ordenado por retorno absoluto.

Decomposição: retorno bruto = exposição média × comprar-e-manter (valorização natural do ativo) + timing
(qualidade da decisão). Controle aleatório: mesmas durações de posição e de caixa, embaralhadas (mesma exposição,
mesmo número de operações) — mede se o MOMENTO das entradas importa.

Uso: python research/fase063/custos_frequencia.py
Saída: research/fase063/results/custos_frequencia.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fase06"))
import lab  # noqa: E402
import validate as v  # noqa: E402

PERIODOS = {"holdout_ja_consultado": ("2018-07-01", "2022-01-01"), "desenvolvimento": ("2022-01-01", "2026-12-12")}
ALEATORIOS = 300

# nome -> (timeframe, família, parâmetro, tempo mínimo em candles, descrição)
ESTRATEGIAS = {
    "atual_aprox_1h_10_30": ("1h", "tendencia", (10, 30), 0, "aproximação da regra do site: cruzamento rápido em 1 h"),
    "1h_10_30_min24h": ("1h", "tendencia", (10, 30), 24, "mesma regra, permanência mínima de 24 h"),
    "1h_10_30_min72h": ("1h", "tendencia", (10, 30), 72, "mesma regra, permanência mínima de 72 h"),
    "1h_10_30_min7d": ("1h", "tendencia", (10, 30), 168, "mesma regra, permanência mínima de 7 dias"),
    "4h_20_50": ("4h", "tendencia", (20, 50), 0, "cruzamento 20/50 em 4 h"),
    "1d_20_50": ("1d", "tendencia", (20, 50), 0, "regra de tendência diária 20/50 (referência da Fase 06.2)"),
    "1d_20_50_min7d": ("1d", "tendencia", (20, 50), 7, "20/50 diária com permanência mínima de 7 dias"),
    "1d_50_200": ("1d", "tendencia", (50, 200), 0, "50/200 diária (baixa rotatividade)"),
}


def ms(d):
    return v.ms(d)


def shuffled(pos: np.ndarray, rng) -> np.ndarray:
    """Mesmas sequências de posição e de caixa, em ordem aleatória (exposição e nº de operações preservados)."""
    change = np.flatnonzero(np.diff(pos) != 0) + 1
    runs = np.split(pos, change)
    on = [len(r) for r in runs if r[0] > 0]
    off = [len(r) for r in runs if r[0] == 0]
    rng.shuffle(on)
    rng.shuffle(off)
    first_on = rng.random() < len(on) / max(1, len(on) + len(off))
    out, i, j = [], 0, 0
    turn = first_on
    while i < len(on) or j < len(off):
        if (turn and i < len(on)) or j >= len(off):
            out.append(np.ones(on[i])); i += 1
        else:
            out.append(np.zeros(off[j])); j += 1
        turn = not turn
    return np.concatenate(out) if out else pos.copy()


def daily_net(res, a, b):
    return lab.daily(res.t, res.net, a, b)[1]


def stats(dn: np.ndarray) -> dict:
    eq = np.cumprod(1 + dn)
    dd = float(np.max(1 - eq / np.maximum.accumulate(eq))) if len(dn) else 0.0
    years = len(dn) / 365
    total = float(eq[-1] - 1) if len(dn) else 0.0
    cagr = (1 + total) ** (1 / years) - 1 if years > 0 and total > -1 else None
    sd = dn.std(ddof=1)
    return {"retorno_liquido_pct": total * 100, "cagr_pct": cagr * 100 if cagr is not None else None,
            "sharpe": float(dn.mean() / sd * math.sqrt(365)) if sd > 0 else None, "drawdown_max_pct": dd * 100,
            "calmar": (cagr / dd) if cagr is not None and dd > 0 else None}


def run(sym: str, base: lab.Bars, rng) -> dict:
    out = {}
    bars = {tf: lab.resample(base, tf) for tf in ("1h", "4h", "1d")}
    for per, (de, ate) in PERIODOS.items():
        a, b = ms(de), ms(ate)
        d1 = bars["1d"]
        bh = lab.simulate(d1, np.ones(len(d1)), "normal")
        bh_day = daily_net(bh, a, b)
        rows = {"caixa": {"descricao": "sem posição", **stats(np.zeros(len(bh_day))), "exposicao_pct": 0.0,
                          "operacoes": 0, "custos_pct_do_capital": 0.0},
                "comprar_e_manter": {"descricao": "100% do capital do início ao fim", **stats(bh_day), "exposicao_pct": 100.0,
                                     "operacoes": 1, "custos_pct_do_capital": float(bh.cost[(bh.t >= a) & (bh.t < b)].sum() * 100)}}
        timing_ps = []
        for name, (tf, fam, p, hold, desc) in ESTRATEGIAS.items():
            bb = bars[tf]
            target = lab.signal(fam, bb, p)
            if hold:
                target = lab.apply_min_hold(target, hold)
            res = {sc: lab.simulate(bb, target, sc) for sc in ("normal", "elevado")}
            m = lab.metrics(res["normal"], a, b)
            dn = daily_net(res["normal"], a, b)
            dg = lab.daily(res["normal"].t, res["normal"].gross, a, b)[1]
            seg = (bb.t >= a) & (bb.t < b)
            expo = float(res["normal"].pos[seg].mean())
            # decomposição diária: beta (exposição média × B&H bruto) + timing
            bh_g = lab.daily(bh.t, bh.gross, a, b)[1][: len(dg)]
            timing = dg - expo * bh_g
            tt = v.mean_test(timing)
            timing_ps.append(tt["p_unilateral"])
            # controle aleatório com as mesmas durações
            held = res["normal"].pos[seg]
            target_seg = np.r_[held[1:], held[-1]]
            rand_net = []
            for _ in range(ALEATORIOS):
                tr = target.copy()
                tr[seg] = shuffled(target_seg, rng)
                rr = lab.simulate(bb, tr, "normal")
                rand_net.append(float(np.prod(1 + daily_net(rr, a, b)) - 1))
            rand_net = np.array(rand_net)
            s = stats(dn)
            beta_pct = float((np.prod(1 + expo * bh_g) - 1) * 100)
            rows[name] = {
                "descricao": desc, "timeframe": tf, "permanencia_minima_candles": hold, **s,
                "retorno_bruto_pct": m["retorno_bruto_pct"], "custos_pct_do_capital": m["custos_pct_do_capital"],
                "custos_pct_do_bruto": (m["custos_pct_do_capital"] / m["retorno_bruto_pct"] * 100) if m["retorno_bruto_pct"] > 0 else None,
                "retorno_liquido_custo_elevado_pct": lab.metrics(res["elevado"], a, b)["retorno_liquido_pct"],
                "operacoes": m["operacoes"], "operacoes_por_ano": m["operacoes"] / (len(dn) / 365),
                "rotatividade": m["rotatividade"], "exposicao_pct": expo * 100,
                "retorno_liquido_por_unidade_de_exposicao_pct": s["retorno_liquido_pct"] / expo if expo > 0 else None,
                "decomposicao": {"valorizacao_do_ativo_pct": beta_pct,
                                 "timing_medio_diario_pct": tt["media"] * 100, "timing_ic95_pct": [x * 100 for x in tt["ic95"]] if tt["ic95"] else None,
                                 "timing_p_unilateral": tt["p_unilateral"]},
                "controle_aleatorio": {"execucoes": ALEATORIOS, "mediana_liquido_pct": float(np.median(rand_net) * 100),
                                       "p5_p95_pct": [float(np.percentile(rand_net, 5) * 100), float(np.percentile(rand_net, 95) * 100)],
                                       "fracao_aleatoria_melhor_pct": float((rand_net >= s["retorno_liquido_pct"] / 100).mean() * 100)},
            }
        for name, p in zip(ESTRATEGIAS, v.holm(timing_ps)):
            rows[name]["decomposicao"]["timing_p_holm"] = p
        order = sorted((k for k in rows if rows[k]["sharpe"] is not None), key=lambda k: -rows[k]["sharpe"])
        out[per] = {"de": de, "ate": ate, "linhas": rows, "ordem_por_sharpe": order}
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rng = np.random.default_rng(v.SEED)
    out = {"natureza": "exploratória (todos os períodos já foram consultados)", "cenario_de_custo": lab.COSTS,
           "padronizacao": __doc__.split("Padronização (igual para todas as linhas):")[1].split("Decomposição")[0].strip(),
           "ativos": {}}
    for sym in ("BTCUSDT", "ETHUSDT"):
        out["ativos"][sym] = run(sym, lab.load(sym), rng)
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "custos_frequencia.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for sym, per in out["ativos"].items():
        for pname, P in per.items():
            print(f"\n== {sym} {pname}")
            print(f"{'estratégia':24s} {'líq%':>8s} {'Sharpe':>6s} {'DD%':>6s} {'Calmar':>6s} {'exp%':>5s} {'op/ano':>6s} {'custo%':>7s} {'ativo%':>8s} {'timing/d%':>9s} {'pHolm':>6s} {'aleat≥%':>7s}")
            for k in P["ordem_por_sharpe"] + [k for k in P["linhas"] if k not in P["ordem_por_sharpe"]]:
                r = P["linhas"][k]
                d = r.get("decomposicao", {})
                f = lambda x, n=1: "—" if x is None else f"{x:.{n}f}"
                print(f"{k:24s} {f(r['retorno_liquido_pct']):>8s} {f(r['sharpe'],2):>6s} {f(r['drawdown_max_pct']):>6s} {f(r['calmar'],2):>6s} "
                      f"{f(r['exposicao_pct'],0):>5s} {f(r.get('operacoes_por_ano'),0):>6s} {f(r['custos_pct_do_capital']):>7s} "
                      f"{f(d.get('valorizacao_do_ativo_pct')):>8s} {f(d.get('timing_medio_diario_pct'),3):>9s} {f(d.get('timing_p_holm'),3):>6s} "
                      f"{f(r.get('controle_aleatorio', {}).get('fracao_aleatoria_melhor_pct'),0):>7s}")


if __name__ == "__main__":
    main()
