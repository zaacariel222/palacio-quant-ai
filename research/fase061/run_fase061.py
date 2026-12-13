"""Fase 06.1 — experimento exploratório (emenda 2 do PRE_REGISTRO.md): regimes, estratégias por regime e ML.

Walk-forward dentro do desenvolvimento (treino de 24 meses, teste de 6), diário, BTC e ETH, custo normal.
Nada aqui é confirmatório: todo o histórico já foi consultado. Saída: research/fase061/results/fase061.json
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "fase06"))
import lab  # noqa: E402
import models as M  # noqa: E402
import regime as RG  # noqa: E402
import arena  # noqa: E402
import validate as v  # noqa: E402

DEV = (v.ms("2022-01-01"), v.ms("2026-12-12"))
WINDOWS = v.walk_forward_windows("2022-01-01", "2026-12-12")
SYMBOLS = ("BTCUSDT", "ETHUSDT")


def features(b: lab.Bars) -> np.ndarray:
    c = b.c
    lr = np.r_[np.nan, np.diff(np.log(c))]
    ret = lambda n: np.r_[np.full(n, np.nan), c[n:] / c[:-n] - 1]
    vol = lambda n: RG._rolling(lr, n, lambda w: w.std(ddof=1))
    f = [ret(1), ret(5), ret(20), ret(60), ret(90), vol(20), vol(60),
         c / lab.sma(c, 50) - 1, c / lab.sma(c, 200) - 1, b.qv / np.r_[np.nan, lab.sma(b.qv, 20)[:-1]], lab.rsi(c) / 100]
    return np.column_stack(f)


def target_y(b: lab.Bars) -> np.ndarray:
    """1 se o retorno abertura(t+1)→abertura(t+2) for positivo — exatamente o retorno que a decisão de t captura."""
    nxt = np.r_[b.o[2:] / b.o[1:-1] - 1, np.nan, np.nan]
    return (nxt > 0).astype(float), nxt


def net_daily(b, target, start, end, scenario="normal"):
    res = lab.simulate(b, target, scenario)
    return lab.daily(res.t, res.net, start, end)[1], res


def all_configs(b):
    return {f"{fam}:{p}": lab.signal(fam, b, p) for fam, grid in lab.GRIDS.items() for p in grid}


def run_symbol(sym: str) -> dict:
    raw = lab.load(sym)
    b = lab.resample(raw, "1d")
    X = features(b)
    y, nxt = target_y(b)
    reg = RG.classify(b.c, b.qv)
    cfgs = all_configs(b)
    sims = {k: lab.simulate(b, t) for k, t in cfgs.items()}
    pos = {name: np.zeros(len(b)) for name in
           ("logistica", "floresta", "boosting", "hmm", "ensemble", "ensemble_anomalia", "por_regime", "melhor_unica", "regra_simples")}
    pos["regra_simples"] = lab.signal("tendencia", b, (20, 50))
    chosen, times = [], {k: 0.0 for k in ("logistica", "floresta", "boosting", "hmm")}
    lr = np.r_[np.nan, np.diff(np.log(b.c))]
    for tr0, tr1, te0, te1 in WINDOWS:
        # treino só com rótulos cujo retorno termina antes do início do teste (sem vazamento)
        tr = (b.t >= tr0) & (b.t < tr1 - 2 * v.DAY) & ~np.isnan(X).any(1) & ~np.isnan(nxt)
        te = (b.t >= te0) & (b.t < te1)
        ok = te & ~np.isnan(X).any(1)
        probs = {}
        for name, model in (("logistica", M.Logistic()), ("floresta", M.RandomForest()), ("boosting", M.GradientBoosting())):
            t0 = time.time()
            model.fit(X[tr], y[tr])
            probs[name] = np.full(len(b), 0.5)
            probs[name][ok] = model.predict(X[ok])
            times[name] += time.time() - t0
            pos[name][ok] = (probs[name][ok] > 0.5).astype(float)
        t0 = time.time()
        hp = RG.hmm_fit(lr[tr])
        filt = RG.hmm_filter(lr, hp)  # filtro progressivo: estado em t só usa retornos até t
        pos["hmm"][te] = np.nan_to_num(filt[te] > 0.5).astype(float)
        times["hmm"] += time.time() - t0
        ens = np.mean([probs[k] for k in ("logistica", "floresta", "boosting")], axis=0)
        pos["ensemble"][ok] = (ens[ok] > 0.5).astype(float)
        an = M.anomaly_score(X[tr], X[ok])
        limit = np.quantile(M.anomaly_score(X[tr], X[tr]), 0.99)
        pos["ensemble_anomalia"][ok] = pos["ensemble"][ok] * (an <= limit)
        # melhor estratégia única no treino (referência de H-R1)
        sh = {k: v.sharpe(lab.daily(s.t, s.net, tr0, tr1)[1]) or -9 for k, s in sims.items()}
        best = max(sh, key=sh.get)
        pos["melhor_unica"][te] = cfgs[best][te]
        # estratégia por regime: melhor configuração em cada rótulo no treino; caixa se nenhuma tiver Sharpe > 0
        choice = {}
        trm = (b.t >= tr0) & (b.t < tr1)
        for lab_ in np.unique(reg["rotulo"][trm]):
            days = trm & (reg["rotulo"] == lab_)
            if days.sum() < 30:
                choice[lab_] = None
                continue
            # retorno líquido que cada configuração obteve no dia seguinte a cada dia com esse rótulo
            scores = {}
            for k, s in sims.items():
                rr = s.net[np.r_[False, days[:-1]]]
                scores[k] = rr.mean() / (rr.std() + 1e-12) * np.sqrt(365)
            kbest = max(scores, key=scores.get)
            choice[lab_] = kbest if scores[kbest] > 0 else None
        for i in np.flatnonzero(te):
            k = choice.get(reg["rotulo"][i])
            danger = reg["choque"][i] or reg["liquidez_reduzida"][i]
            pos["por_regime"][i] = 0.0 if (k is None or danger) else cfgs[k][i]
        chosen.append({"teste_de": time.strftime("%Y-%m-%d", time.gmtime(te0 / 1000)), "melhor_unica": best,
                       "por_regime": {k: (c or "caixa") for k, c in choice.items()}})
    start, end = WINDOWS[0][2], WINDOWS[-1][3]
    rows = {}
    base = {}
    for name, p in pos.items():
        d, res = net_daily(b, p, start, end)
        base[name] = d
        rows[name] = lab.metrics(res, start, end)
    bh = lab.simulate(b, (b.t >= start - v.DAY).astype(float))
    rows["comprar_e_manter"] = lab.metrics(bh, start, end)
    rows["caixa"] = {"retorno_liquido_pct": 0.0, "sharpe": None, "drawdown_max_pct": 0.0, "operacoes": 0}
    # referência: tendência 10/30 em 1 h (aproxima o modo de regras do backend)
    h1 = lab.resample(raw, "1h")
    ref_res = lab.simulate(h1, lab.signal("tendencia", h1, (10, 30)))
    rows["referencia_tendencia_10_30_1h"] = lab.metrics(ref_res, start, end)
    series = dict(base)
    series["referencia_tendencia_10_30_1h"] = lab.daily(ref_res.t, ref_res.net, start, end)[1]
    series["comprar_e_manter"] = lab.daily(bh.t, bh.net, start, end)[1]
    series["caixa"] = np.zeros(len(series["comprar_e_manter"]))
    # controle aleatório com a mesma exposição e rotatividade do candidato
    def rnd_control(p):
        m = (b.t >= start) & (b.t < end)
        expo = p[m].mean()
        switches = np.abs(np.diff(p[m])).sum()
        out = []
        for s in range(20):
            rng = np.random.default_rng(v.SEED + s)
            q = min(1.0, switches / max(1, m.sum()))
            seq = np.zeros(len(b))
            state = rng.random() < expo
            for i in np.flatnonzero(m):
                if rng.random() < q:
                    state = rng.random() < expo  # reamostra o estado com a exposição alvo
                seq[i] = float(state)
            out.append(lab.metrics(lab.simulate(b, seq), start, end)["retorno_liquido_pct"])
        return float(np.mean(out))
    for name in ("por_regime", "ensemble", "ensemble_anomalia"):
        rows[name]["controle_aleatorio_mesma_exposicao_pct"] = rnd_control(pos[name])
    rng = np.random.default_rng(v.SEED)
    rnd_pos = (rng.random(len(b)) < pos["regra_simples"][(b.t >= start) & (b.t < end)].mean()).astype(float)
    series["controle_aleatorio"] = lab.daily(*(lambda r_: (r_.t, r_.net))(lab.simulate(b, rnd_pos)), start, end)[1]
    tests = []
    for name in ("logistica", "floresta", "boosting", "hmm", "ensemble", "ensemble_anomalia"):
        tests.append({"hipotese": "H-M1", "candidato": name, "contra": "regra_simples", **v.mean_test(base[name] - base["regra_simples"])})
    tests.append({"hipotese": "H-R1", "candidato": "por_regime", "contra": "melhor_unica", **v.mean_test(base["por_regime"] - base["melhor_unica"])})
    # desempenho descritivo das famílias por regime (dia seguinte ao rótulo), no desenvolvimento inteiro
    dm = (b.t >= DEV[0]) & (b.t < DEV[1])
    by_regime = {}
    for lab_ in np.unique(reg["rotulo"][dm]):
        days = np.r_[False, (dm & (reg["rotulo"] == lab_))[:-1]]
        by_regime[lab_] = {"dias": int(days.sum()), **{fam: float(np.mean([sims[f"{fam}:{p}"].net[days].mean() for p in grid]) * 100)
                                                         for fam, grid in lab.GRIDS.items()}}
    regime_stats = {k: int(reg[k][dm].sum()) for k in ("liquidez_reduzida", "choque", "mudanca_de_regime")}
    champion_challenger = arena.compete(series, "referencia_tendencia_10_30_1h")
    return {"metricas": rows, "testes": tests, "champion_vs_challenger": champion_challenger, "escolhas": chosen, "tempo_treino_s": times,
            "familias_por_regime_retorno_diario_medio_pct": by_regime, "eventos_de_regime_no_desenvolvimento": regime_stats}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    out = {"protocolo": "research/fase06/PRE_REGISTRO.md (emenda 2)", "natureza": "exploratória (dados já consultados)",
           "janelas_teste": [time.strftime("%Y-%m-%d", time.gmtime(w[2] / 1000)) for w in WINDOWS], "ativos": {}}
    for sym in SYMBOLS:
        out["ativos"][sym] = run_symbol(sym)
        print(sym, "ok", flush=True)
    tests = [(s, t) for s, a in out["ativos"].items() for t in a["testes"]]
    for (s, t), p in zip(tests, v.holm([t["p_unilateral"] for _, t in tests])):
        t["p_holm"] = p
    for hyp, cand in {(t["hipotese"], t["candidato"]) for _, t in tests}:
        ts = [t for _, t in tests if t["candidato"] == cand]
        ok = all(t["p_holm"] < 0.05 and t["media"] > 0 for t in ts)
        out.setdefault("vereditos", {})[cand] = "aprovado_para_observacao_prospectiva" if ok else "rejeitado"
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "fase061.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=float) + "\n", "utf-8")
    print(json.dumps(out["vereditos"], ensure_ascii=False))


if __name__ == "__main__":
    main()
