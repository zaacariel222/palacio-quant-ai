"""Fase 06.2 — laboratório de aprendizado de máquina com bibliotecas reais (F62-M) e fontes novas (F62-D). Exploratório.

Protocolo da emenda 3: walk-forward no desenvolvimento 2022-01 → 2026-12 (treino 24 meses, teste 6), diário,
BTC e ETH, custo normal, decisão no fechamento de t, execução na abertura de t+1. Posição = 1 se P(alta) > 0,5.
Hiperparâmetros fixos (abaixo); a variante Optuna ajusta só na validação interna (últimos 6 meses do treino).
Roda no ambiente isolado venv-pesquisa. Uso: python research/fase062/ml_lab.py
Saída: research/fase062/results/ml_lab.json
"""
from __future__ import annotations

import csv
import json
import math
import sys
import time
import warnings
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fase061"))
sys.path.insert(0, str(HERE.parent / "fase06"))
import lab  # noqa: E402
import validate as v  # noqa: E402
from run_fase061 import WINDOWS, features, target_y  # noqa: E402

warnings.filterwarnings("ignore")
import catboost  # noqa: E402
import lightgbm  # noqa: E402
import optuna  # noqa: E402
import shap  # noqa: E402
import xgboost  # noqa: E402
from hmmlearn.hmm import GaussianHMM  # noqa: E402
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import brier_score_loss, log_loss  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

optuna.logging.set_verbosity(optuna.logging.WARNING)
DAY = v.DAY
SEED = v.SEED
CAPITAL = 10_000.0
DATA = HERE / "data"
BASE_NAMES = ["ret1", "ret5", "ret20", "ret60", "ret90", "vol20", "vol60", "dist_sma50", "dist_sma200", "volume_rel20", "rsi14"]


def factories():
    return {
        "logistica": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000)),
        "floresta_aleatoria": lambda: RandomForestClassifier(n_estimators=300, min_samples_leaf=5, n_jobs=-1, random_state=SEED),
        "extra_trees": lambda: ExtraTreesClassifier(n_estimators=300, min_samples_leaf=5, n_jobs=-1, random_state=SEED),
        "xgboost": lambda: xgboost.XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                                                 random_state=SEED, n_jobs=4, verbosity=0),
        "lightgbm": lambda: lightgbm.LGBMClassifier(n_estimators=200, num_leaves=15, learning_rate=0.05, min_child_samples=20,
                                                    subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=SEED, verbose=-1),
        "catboost": lambda: catboost.CatBoostClassifier(iterations=300, depth=4, learning_rate=0.05, random_seed=SEED, verbose=0,
                                                        thread_count=4),
    }


# ---------------------------------------------------------------- fontes novas, alinhadas ao instante da decisão
def _series_by_day(t_days: np.ndarray, pairs: list[tuple[int, float]], lag_days: int) -> np.ndarray:
    """Valor mais recente com data <= dia da decisão − lag (em dias). pairs: (início do dia em ms, valor)."""
    pairs = sorted(pairs)
    ks = np.array([p[0] for p in pairs])
    vs = np.array([p[1] for p in pairs])
    out = np.full(len(t_days), np.nan)
    j = np.searchsorted(ks, t_days - lag_days * DAY, side="right") - 1
    ok = j >= 0
    out[ok] = vs[j[ok]]
    return out


def family_features(b: lab.Bars, sym: str, other: lab.Bars) -> dict[str, tuple[list[str], np.ndarray]]:
    t = b.t
    fam = {}
    # microestrutura: fração de compra agressora (klines diários, dia t já fechado)
    k = json.loads((DATA / f"klines_1d_{sym}.json").read_text())
    kd = {int(r[0]): r for r in k}
    tb = np.array([float(kd[x][3]) / float(kd[x][1]) if x in kd and float(kd[x][1]) > 0 else np.nan for x in t])
    nt = np.array([float(kd[x][5]) if x in kd else np.nan for x in t])
    fam["microestrutura"] = (["compra_agressora", "compra_agressora_5d", "negocios_rel20"],
                             np.column_stack([tb, _roll_mean(tb, 5), nt / _roll_mean_prev(nt, 20)]))
    # liquidez e volatilidade
    amp = (b.h - b.l) / b.c
    lr = np.r_[np.nan, np.diff(np.log(b.c))]
    fam["liquidez_volatilidade"] = (["amplitude", "amplitude_5d", "volume_usdt_z30", "vol10_sobre_vol60"],
                                    np.column_stack([amp, _roll_mean(amp, 5), _z(b.qv, 30), _roll_std(lr, 10) / _roll_std(lr, 60)]))
    # correlação entre ativos (o outro ativo, mesmo dia fechado)
    oc = np.interp(t, other.t, other.c, left=np.nan, right=np.nan)
    olr = np.r_[np.nan, np.diff(np.log(oc))]
    corr = np.full(len(t), np.nan)
    for i in range(30, len(t)):
        a, c_ = lr[i - 29:i + 1], olr[i - 29:i + 1]
        if not (np.isnan(a).any() or np.isnan(c_).any()):
            corr[i] = np.corrcoef(a, c_)[0, 1]
    fam["correlacao_entre_ativos"] = (["outro_ret1", "outro_ret5", "corr30"], np.column_stack([olr, _ret(oc, 5), corr]))
    # derivativos: financiamento liquidado durante o dia t (eventos com horário < fechamento de t)
    f = json.loads((DATA / f"funding_{sym}.json").read_text())
    ft = np.array([x[0] for x in f])
    fr = np.array([x[1] for x in f])
    day_sum = np.array([fr[(ft >= x) & (ft < x + DAY)].sum() if ((ft >= x) & (ft < x + DAY)).any() else np.nan for x in t])
    fam["derivativos"] = (["financiamento_dia", "financiamento_7d"], np.column_stack([day_sum, _roll_mean(day_sum, 7)]))
    # macro: juros de 10 anos, defasagem de 1 dia (data de observação anterior ao dia da decisão)
    rows = [r for r in csv.reader((DATA / "fred_DGS10.csv").open()) if r and r[0][:1].isdigit() and r[1] not in ("", ".")]
    pairs = [(v.ms(r[0]), float(r[1])) for r in rows]
    y10 = _series_by_day(t, pairs, 1)
    fam["macro"] = (["juros10a", "juros10a_var20"], np.column_stack([y10, y10 - np.r_[np.full(20, np.nan), y10[:-20]]]))
    # on-chain: transações por dia, defasagem de 1 dia
    j = json.loads((DATA / "onchain_n_transactions.json").read_text())
    pairs = [(int(p["x"]) * 1000, float(p["y"])) for p in j["values"]]
    ntx = _series_by_day(t, pairs, 1)
    fam["on_chain"] = (["transacoes_rel30"], np.column_stack([ntx / _roll_mean_prev(ntx, 30)]))
    return fam


def _ret(x, n):
    return np.r_[np.full(n, np.nan), x[n:] / x[:-n] - 1]


def _roll(x, n, f):
    out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        w = x[i - n + 1:i + 1]
        if not np.isnan(w).any():
            out[i] = f(w)
    return out


def _roll_mean(x, n):
    return _roll(x, n, np.mean)


def _roll_std(x, n):
    return _roll(x, n, lambda w: w.std(ddof=1))


def _roll_mean_prev(x, n):
    return np.r_[np.nan, _roll_mean(x, n)[:-1]]


def _z(x, n):
    m, s = np.r_[np.nan, _roll_mean(x, n)[:-1]], np.r_[np.nan, _roll_std(x, n)[:-1]]
    return (x - m) / s


# ---------------------------------------------------------------- modelos
def hmm_probs(X2, y, tr_idx, te_idx):
    """HMM gaussiano de 2 estados em [ret1, vol20]; filtragem causal: P(estado | dados até t) pela última linha do forward."""
    m = GaussianHMM(n_components=2, covariance_type="diag", n_iter=200, random_state=SEED)
    m.fit(X2[tr_idx])
    post_tr = m.predict_proba(X2[tr_idx])
    up = np.array([(post_tr[:, k] * y[tr_idx]).sum() / post_tr[:, k].sum() for k in range(2)])
    s0 = tr_idx[0]
    out = []
    for i in te_idx:
        seq = X2[s0:i + 1]
        seq = seq[~np.isnan(seq).any(1)]
        out.append(float(m.predict_proba(seq)[-1] @ up))
    return np.array(out)


def optuna_lgbm(Xi, yi, Xv, yv):
    def obj(trial):
        mdl = lightgbm.LGBMClassifier(n_estimators=trial.suggest_int("n_estimators", 50, 400), num_leaves=trial.suggest_int("num_leaves", 4, 31),
                                      learning_rate=trial.suggest_float("learning_rate", 0.01, 0.2, log=True),
                                      min_child_samples=trial.suggest_int("min_child_samples", 10, 80),
                                      reg_lambda=trial.suggest_float("reg_lambda", 1e-3, 10, log=True),
                                      subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=SEED, verbose=-1)
        mdl.fit(Xi, yi)
        return log_loss(yv, np.clip(mdl.predict_proba(Xv)[:, 1], 1e-6, 1 - 1e-6), labels=[0, 1])
    st = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=SEED))
    st.optimize(obj, n_trials=25)
    p = st.best_params
    return lightgbm.LGBMClassifier(**p, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=SEED, verbose=-1)


def calibration(p, y, base_rate):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    bins = np.linspace(0, 1, 6)
    rel = []
    for lo, hi in zip(bins[:-1], bins[1:]):
        m = (p >= lo) & (p < hi)
        if m.sum():
            rel.append({"faixa": f"{lo:.1f}-{hi:.1f}", "n": int(m.sum()), "prob_media": float(p[m].mean()), "frequencia_real": float(y[m].mean())})
    return {"brier": float(brier_score_loss(y, p)), "brier_constante_taxa_base": float(brier_score_loss(y, np.full(len(y), base_rate))),
            "log_loss": float(log_loss(y, p, labels=[0, 1])), "confiabilidade": rel,
            "acerto_pct": float(((p > 0.5) == (y > 0.5)).mean() * 100)}


def full_metrics(res, start, end, bh_net_pct):
    m = lab.metrics(res, start, end)
    years = m["dias"] / 365
    final = CAPITAL * (1 + m["retorno_liquido_pct"] / 100)
    cagr = (final / CAPITAL) ** (1 / years) - 1 if years > 0 and final > 0 else None
    m.update({"capital_inicial": CAPITAL, "capital_final": final, "calmar": (cagr / (m["drawdown_max_pct"] / 100)) if cagr is not None and m["drawdown_max_pct"] > 0 else None,
              "contra_comprar_e_manter_pp": m["retorno_liquido_pct"] - bh_net_pct})
    return m


def run_symbol(sym: str, other_sym: str) -> dict:
    b = lab.resample(lab.load(sym), "1d")
    ob = lab.resample(lab.load(other_sym), "1d")
    X = features(b)
    y, nxt = target_y(b)
    fams = family_features(b, sym, ob)
    lr = np.r_[np.nan, np.diff(np.log(b.c))]
    X2 = np.column_stack([lr, X[:, 5]])  # ret1, vol20 para o HMM
    names = list(factories()) + ["hmm", "ensemble_media", "empilhamento", "lightgbm_optuna"]
    pos = {n: np.zeros(len(b)) for n in names}
    fam_pos = {f: np.zeros(len(b)) for f in ["base"] + list(fams)}
    probs = {n: [] for n in names}
    ys = []
    times = {n: 0.0 for n in names}
    shap_imp = None
    base_rate_tr = []
    for wi, (tr0, tr1, te0, te1) in enumerate(WINDOWS):
        valid = ~np.isnan(X).any(1)
        tr = np.flatnonzero((b.t >= tr0) & (b.t < tr1 - 2 * DAY) & valid & ~np.isnan(nxt))
        te = np.flatnonzero((b.t >= te0) & (b.t < te1) & valid)
        inner_cut = tr1 - 2 * DAY - 182 * DAY
        tri = tr[b.t[tr] < inner_cut]
        trv = tr[b.t[tr] >= inner_cut]
        base_rate = float(y[tr].mean())
        base_rate_tr.append(base_rate)
        P = {}
        for n, mk in factories().items():
            t0 = time.time()
            mdl = mk().fit(X[tr], y[tr])
            P[n] = mdl.predict_proba(X[te])[:, 1]
            times[n] += time.time() - t0
        t0 = time.time()
        P["hmm"] = hmm_probs(X2, y, tr, te)
        times["hmm"] += time.time() - t0
        P["ensemble_media"] = np.mean([P[n] for n in factories()], axis=0)
        t0 = time.time()
        inner = np.column_stack([mk().fit(X[tri], y[tri]).predict_proba(X[trv])[:, 1] for mk in factories().values()])
        meta = LogisticRegression(C=1.0, max_iter=2000).fit(inner, y[trv])
        P["empilhamento"] = meta.predict_proba(np.column_stack([P[n] for n in factories()]))[:, 1]
        times["empilhamento"] += time.time() - t0
        t0 = time.time()
        P["lightgbm_optuna"] = optuna_lgbm(X[tri], y[tri], X[trv], y[trv]).fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
        times["lightgbm_optuna"] += time.time() - t0
        for n in names:
            pos[n][te] = (P[n] > 0.5).astype(float)
            probs[n].append(P[n])
        ys.append(y[te])
        # F62-D: LightGBM base + cada família (linhas sem NaN em todas as colunas usadas)
        for f in fam_pos:
            Xf = X if f == "base" else np.column_stack([X, fams[f][1]])
            okf = ~np.isnan(Xf).any(1)
            trf, tef = tr[okf[tr]], te[okf[te]]
            if len(trf) < 200 or len(tef) == 0:
                continue
            mdl = factories()["lightgbm"]().fit(Xf[trf], y[trf])
            fam_pos[f][tef] = (mdl.predict_proba(Xf[tef])[:, 1] > 0.5).astype(float)
        if wi == len(WINDOWS) - 1:
            Xa = np.column_stack([X] + [fams[f][1] for f in fams])
            cols = BASE_NAMES + [c for f in fams for c in fams[f][0]]
            oka = ~np.isnan(Xa).any(1)
            tra, tea = tr[oka[tr]], te[oka[te]]
            mdl = factories()["lightgbm"]().fit(Xa[tra], y[tra])
            sv = shap.TreeExplainer(mdl).shap_values(Xa[tea])
            sv = sv[1] if isinstance(sv, list) else sv
            imp = np.abs(sv).mean(0)
            shap_imp = sorted(({"atributo": c, "shap_medio_abs": float(x)} for c, x in zip(cols, imp)), key=lambda r: -r["shap_medio_abs"])
    start, end = WINDOWS[0][2], WINDOWS[-1][3]
    yall = np.concatenate(ys)
    calib = {n: calibration(np.concatenate(probs[n]), yall, float(np.mean(base_rate_tr))) for n in names}
    bh = lab.simulate(b, (b.t >= start - DAY).astype(float))
    bh_m = lab.metrics(bh, start, end)
    series, rows = {}, {}
    controls = {"regra_simples_20_50": lab.signal("tendencia", b, (20, 50)), "sempre_comprado": (b.t >= start - DAY).astype(float)}
    for n, p in {**pos, **controls}.items():
        res = lab.simulate(b, p)
        series[n] = lab.daily(res.t, res.net, start, end)[1]
        rows[n] = full_metrics(res, start, end, bh_m["retorno_liquido_pct"])
    rows["caixa"] = {"capital_inicial": CAPITAL, "capital_final": CAPITAL, "retorno_liquido_pct": 0.0, "retorno_bruto_pct": 0.0, "operacoes": 0,
                     "exposicao_pct": 0.0, "contra_comprar_e_manter_pp": -bh_m["retorno_liquido_pct"]}
    # controle aleatório: mesma exposição média dos modelos de ML, mesma frequência de mudanças; 200 sementes
    te_mask = (b.t >= start) & (b.t < end)
    expo = float(np.mean([pos[n][te_mask].mean() for n in names]))
    sw = float(np.mean([np.abs(np.diff(pos[n][te_mask])).mean() for n in names]))
    rnd = []
    for s in range(200):
        rng = np.random.default_rng(SEED + s)
        seq = np.zeros(len(b))
        state = rng.random() < expo
        for i in np.flatnonzero(te_mask):
            if rng.random() < sw:
                state = rng.random() < expo
            seq[i] = float(state)
        rnd.append(lab.metrics(lab.simulate(b, seq), start, end)["retorno_liquido_pct"])
    rows["controle_aleatorio"] = {"exposicao_alvo_pct": expo * 100, "retorno_liquido_mediano_pct": float(np.median(rnd)),
                                  "p5_pct": float(np.percentile(rnd, 5)), "p95_pct": float(np.percentile(rnd, 95))}
    for n in names:
        rows[n]["percentil_no_controle_aleatorio"] = float((np.array(rnd) < rows[n]["retorno_liquido_pct"]).mean() * 100)
    tests = [{"hipotese": "F62-M", "ativo": sym, "candidato": n, "contra": "regra_simples_20_50",
              **v.mean_test(series[n] - series["regra_simples_20_50"])} for n in names]
    fam_series, fam_rows = {}, {}
    for f, p in fam_pos.items():
        res = lab.simulate(b, p)
        fam_series[f] = lab.daily(res.t, res.net, start, end)[1]
        fam_rows[f] = full_metrics(res, start, end, bh_m["retorno_liquido_pct"])
    fam_tests = [{"hipotese": "F62-D", "ativo": sym, "familia": f, "contra": "lightgbm_base", **v.mean_test(fam_series[f] - fam_series["base"])}
                 for f in fams]
    return {"metricas": rows, "comprar_e_manter": bh_m, "calibracao": calib, "testes": tests, "fontes": {"metricas": fam_rows, "testes": fam_tests},
            "tempo_de_processamento_s": times, "shap_ultima_janela": shap_imp, "periodo_teste": [v.iso(start) if hasattr(v, "iso") else start, end]}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    t0 = time.time()
    out = {"natureza": "exploratória (desenvolvimento já consultado)", "janelas": len(WINDOWS),
           "versoes": {m.__name__: m.__version__ for m in (catboost, lightgbm, optuna, shap, xgboost)}, "ativos": {}}
    for sym, other in (("BTCUSDT", "ETHUSDT"), ("ETHUSDT", "BTCUSDT")):
        out["ativos"][sym] = run_symbol(sym, other)
        print(sym, "ok", round(time.time() - t0), "s")
    for key in ("testes",):
        allt = [t for a in out["ativos"].values() for t in a[key]]
        for t, p in zip(allt, v.holm([t["p_unilateral"] for t in allt])):
            t["p_holm"] = p
    allf = [t for a in out["ativos"].values() for t in a["fontes"]["testes"]]
    for t, p in zip(allf, v.holm([t["p_unilateral"] for t in allf])):
        t["p_holm"] = p
    out["tempo_total_s"] = time.time() - t0
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "ml_lab.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=float) + "\n", "utf-8")
    for sym, a in out["ativos"].items():
        print("==", sym, "comprar e manter", round(a["comprar_e_manter"]["retorno_liquido_pct"], 1))
        for n, r in a["metricas"].items():
            if "sharpe" in r:
                c = a["calibracao"].get(n, {})
                print(f"{n:22s} liq {r['retorno_liquido_pct']:8.1f}% sharpe {r['sharpe'] or 0:5.2f} dd {r['drawdown_max_pct']:5.1f} "
                      f"oper {r['operacoes']:3d} expo {r['exposicao_pct']:5.1f} brier {c.get('brier', float('nan')):.4f}/{c.get('brier_constante_taxa_base', float('nan')):.4f}")
        print("controle aleatório", a["metricas"]["controle_aleatorio"])
        for t in a["testes"]:
            print("  M", t["candidato"], round(t["media"] * 100, 4), "p", round(t["p_unilateral"], 3), "holm", round(t["p_holm"], 3))
        for t in a["fontes"]["testes"]:
            print("  D", t["familia"], round(t["media"] * 100, 4), "p", round(t["p_unilateral"], 3), "holm", round(t["p_holm"], 3))
        print("  tempos", {k: round(x, 1) for k, x in a["tempo_de_processamento_s"].items()})
        print("  shap", [(r["atributo"], round(r["shap_medio_abs"], 4)) for r in (a["shap_ultima_janela"] or [])[:6]])


if __name__ == "__main__":
    main()
