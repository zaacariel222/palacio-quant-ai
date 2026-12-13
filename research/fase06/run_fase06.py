"""Fase 06 — executa o protocolo do PRE_REGISTRO.md e grava research/fase06/results/resultados.json.

Ordem: desenvolvimento (grade + walk-forward + estudo de custos) → congelamento → holdout (uma única vez)
→ Holm sobre todos os testes de holdout → critérios C1–C7. Somente simulação.
Uso: python research/fase06/run_fase06.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab  # noqa: E402
from memory import Memory  # noqa: E402
import validate as v  # noqa: E402

HERE = Path(__file__).resolve().parent
DEV = (v.ms("2022-01-01"), v.ms("2026-12-12"))
HOLD = (v.ms("2018-07-01"), v.ms("2022-01-01"))
SYMBOLS = ("BTCUSDT", "ETHUSDT", "BNBUSDT", "XRPUSDT", "ADAUSDT", "SOLUSDT")
# Ensaio: só o desenvolvimento, sem tocar o holdout e sem gravar na memória (para achar defeitos de código antes).
DRY = "--sem-holdout" in sys.argv
TFS = ("1h", "4h", "1d")
MIN_HISTORY = 200 * v.DAY


def daily_net(res: lab.Result, start: int, end: int) -> np.ndarray:
    return lab.daily(res.t, res.net, start, end)[1]


def entry_at(b: lab.Bars, start: int) -> np.ndarray:
    """Comprar e manter: decide no candle anterior ao início, executa na abertura do início."""
    step = lab.TF_HOURS[b.tf] * lab.HOUR
    return (b.t >= start - step).astype(float)


def random_control(b: lab.Bars, switches: float, start: int, end: int, seeds: int = 20) -> float:
    """Média do retorno líquido de caminhos aleatórios com a mesma rotatividade da estratégia."""
    m = (b.t >= start) & (b.t < end)
    q = min(1.0, switches / max(1, m.sum()))
    out = []
    for s in range(seeds):
        rng = np.random.default_rng(v.SEED + s)
        flips = rng.random(len(b)) < q
        target = np.cumsum(flips) % 2.0
        target[~m] = 0
        out.append(lab.metrics(lab.simulate(b, target), start, end)["retorno_liquido_pct"])
    return float(np.mean(out))


def regime_table(res: lab.Result, b1d: lab.Bars, start: int, end: int) -> dict:
    days, net = lab.daily(res.t, res.net, start, end)
    labels = v.regimes(days, dict(zip(b1d.t.tolist(), b1d.c.tolist())))
    out: dict[str, list[float]] = {}
    for d, r in zip(days.tolist(), net):
        out.setdefault(labels[d], []).append(r)
    return {k: {"dias": len(x), "retorno_diario_medio_pct": float(np.mean(x) * 100)} for k, x in sorted(out.items())}


def evaluate(name: str, family: str, b: lab.Bars, targets: dict, b1d: lab.Bars) -> dict:
    """Desenvolvimento, walk-forward, congelamento e holdout de uma família num ativo e tempo gráfico."""
    grid = list(targets)
    sims = {p: lab.simulate(b, targets[p]) for p in grid}
    dev = {str(p): lab.metrics(sims[p], *DEV) for p in grid}
    picks, oos, folds = [], [], []
    for tr0, tr1, te0, te1 in v.walk_forward_windows("2022-01-01", "2026-12-12"):
        scores = {p: v.sharpe(daily_net(sims[p], tr0, tr1)) or -9.0 for p in grid}
        best = max(grid, key=lambda p: scores[p])
        picks.append(best)
        r = daily_net(sims[best], te0, te1)
        oos.append(r)
        folds.append(float((np.prod(1 + r) - 1) * 100))
    counts = {p: picks.count(p) for p in grid}
    top = max(counts.values())
    tied = [p for p in grid if counts[p] == top]
    frozen = tied[0] if len(tied) == 1 else grid[len(grid) // 2]
    stitched = np.concatenate(oos) if oos else np.array([])
    wf = {"escolhas": [str(p) for p in picks], "janelas_pct": folds,
          "retorno_oos_pct": float((np.prod(1 + stitched) - 1) * 100) if len(stitched) else 0.0,
          "fracao_janelas_positivas": float(np.mean([f > 0 for f in folds])) if folds else 0.0,
          "estabilidade_escolha": top / len(picks) if picks else 0.0}
    grid_sharpes = [dev[str(p)]["sharpe"] or 0.0 for p in grid]

    start = max(HOLD[0], int(b.t[0]) + MIN_HISTORY)
    out = {"nome": name, "familia": family, "ativo": b.symbol, "tf": b.tf, "grade": [str(p) for p in grid],
           "desenvolvimento": dev, "walk_forward": wf, "mediana_sharpe_grade_dev": float(np.median(grid_sharpes)),
           "parametro_congelado": str(frozen)}
    # Estudo de custos no desenvolvimento (não entra nos critérios do holdout)
    hold_bars = {"1h": 24, "4h": 6, "1d": 1}[b.tf]
    out["custos_desenvolvimento"] = {
        s: lab.metrics(lab.simulate(b, targets[frozen], s), *DEV)["retorno_liquido_pct"] for s in lab.COSTS}
    out["custos_desenvolvimento"]["permanencia_minima_1_dia"] = lab.metrics(
        lab.simulate(b, targets[frozen], "normal", hold_bars), *DEV)
    if start >= HOLD[1] or DRY:
        out["holdout"] = None
        return out
    res = sims[frozen]
    net = daily_net(res, start, HOLD[1])
    bh = lab.simulate(b, entry_at(b, start))
    bh_net = daily_net(bh, start, HOLD[1])
    hm = lab.metrics(res, start, HOLD[1])
    out["holdout"] = {
        "inicio": time.strftime("%Y-%m-%d", time.gmtime(start / 1000)),
        "normal": hm,
        "elevado": lab.metrics(lab.simulate(b, targets[frozen], "elevado"), start, HOLD[1]),
        "extremo": lab.metrics(lab.simulate(b, targets[frozen], "extremo"), start, HOLD[1]),
        "comprar_e_manter": lab.metrics(bh, start, HOLD[1]),
        "sharpe_comprar_e_manter": v.sharpe(bh_net),
        "controle_aleatorio_retorno_pct": random_control(b, hm["rotatividade"], start, HOLD[1]),
        "teste_media": v.mean_test(net),
        "monte_carlo": v.monte_carlo(net),
        "regimes": regime_table(res, b1d, start, HOLD[1]),
    }
    return out


def relative_strength_eval(daily_bars: dict[str, lab.Bars]) -> dict:
    """Força relativa como carteira: soma dos resultados de cada ativo com o peso decidido."""
    def run(k: int, scenario: str = "normal"):
        days, w = lab.relative_strength(daily_bars, k)
        t_all, gross, cost, pos = None, None, None, None
        for s, b in daily_bars.items():
            idx = np.searchsorted(days, b.t)
            r = lab.simulate(b, w[s][idx], scenario)
            g = dict(zip(b.t.tolist(), r.gross)); c = dict(zip(b.t.tolist(), r.cost)); p = dict(zip(b.t.tolist(), r.pos))
            if t_all is None:
                t_all = days
                gross, cost, pos = np.zeros(len(days)), np.zeros(len(days)), np.zeros(len(days))
            for i, d in enumerate(days.tolist()):
                gross[i] += g.get(d, 0.0); cost[i] += c.get(d, 0.0); pos[i] += p.get(d, 0.0)
        return lab.Result(t_all, gross, cost, np.minimum(pos, 1.0), 0.0)
    grid = [1, 2, 3]
    sims = {k: run(k) for k in grid}
    picks, oos, folds = [], [], []
    for tr0, tr1, te0, te1 in v.walk_forward_windows("2022-01-01", "2026-12-12"):
        best = max(grid, key=lambda k: v.sharpe(daily_net(sims[k], tr0, tr1)) or -9.0)
        picks.append(best)
        r = daily_net(sims[best], te0, te1)
        oos.append(r); folds.append(float((np.prod(1 + r) - 1) * 100))
    counts = {k: picks.count(k) for k in grid}
    top = max(counts.values()); tied = [k for k in grid if counts[k] == top]
    frozen = tied[0] if len(tied) == 1 else 2
    stitched = np.concatenate(oos)
    res = sims[frozen]
    btc = daily_bars["BTCUSDT"]
    bh = lab.simulate(btc, entry_at(btc, HOLD[0]))
    net = daily_net(res, *HOLD)
    head = {
        "nome": "forca_relativa/1d/carteira", "familia": "forca_relativa", "ativo": "carteira", "tf": "1d",
        "grade": [str(k) for k in grid], "desenvolvimento": {str(k): lab.metrics(sims[k], *DEV) for k in grid},
        "walk_forward": {"escolhas": [str(k) for k in picks], "janelas_pct": folds,
                         "retorno_oos_pct": float((np.prod(1 + stitched) - 1) * 100),
                         "fracao_janelas_positivas": float(np.mean([f > 0 for f in folds])),
                         "estabilidade_escolha": top / len(picks)},
        "mediana_sharpe_grade_dev": float(np.median([lab.metrics(sims[k], *DEV)["sharpe"] or 0 for k in grid])),
        "parametro_congelado": str(frozen),
        "custos_desenvolvimento": {s: lab.metrics(run(frozen, s), *DEV)["retorno_liquido_pct"] for s in lab.COSTS},
    }
    if DRY:
        return {**head, "holdout": None}
    return {**head,
        "holdout": {
            "inicio": "2018-07-01", "normal": lab.metrics(res, *HOLD),
            "elevado": lab.metrics(run(frozen, "elevado"), *HOLD), "extremo": lab.metrics(run(frozen, "extremo"), *HOLD),
            "comprar_e_manter": lab.metrics(bh, *HOLD), "sharpe_comprar_e_manter": v.sharpe(daily_net(bh, *HOLD)),
            "comparacao": "comprar e manter BTCUSDT", "controle_aleatorio_retorno_pct": None,
            "teste_media": v.mean_test(net), "monte_carlo": v.monte_carlo(net),
            "regimes": regime_table(res, btc, *HOLD),
        },
    }


def criteria(e: dict) -> dict:
    h = e["holdout"]
    if h is None:
        return {"veredito": "sem_holdout"}
    c = {
        "C1_walk_forward": e["walk_forward"]["retorno_oos_pct"] > 0 and e["walk_forward"]["fracao_janelas_positivas"] >= 0.6,
        "C2_estabilidade_grade": e["mediana_sharpe_grade_dev"] > 0,
        "C3_holdout_significativo": h["teste_media"]["media"] is not None and h["teste_media"]["media"] > 0 and h["p_holm"] < 0.05,
        "C4_sharpe_acima_comprar_e_manter": (h["normal"]["sharpe"] or -9) > (h["sharpe_comprar_e_manter"] or -9),
        "C5_custo_elevado_positivo": h["elevado"]["retorno_liquido_pct"] > 0,
        "C6_drawdown_ate_comprar_e_manter": h["normal"]["drawdown_max_pct"] <= h["comprar_e_manter"]["drawdown_max_pct"],
        "C7_monte_carlo": h["monte_carlo"] is not None and h["monte_carlo"]["prob_perda"] < 0.5,
    }
    c["veredito"] = "aprovada_para_teste_prospectivo" if all(c.values()) else "rejeitada"
    return c


HOLD_SEGMENT = "holdout_2018-07_2021-12"
HYPOTHESES = [
    ("F06-E", "Alguma configuração (família × tempo gráfico × ativo) tem vantagem líquida sustentável", "C1–C7 do PRE_REGISTRO.md"),
    ("F06-A1", "Sinais dos agentes técnicos preveem o retorno de 24 h", "p de Holm < 0,05 no holdout"),
    ("F06-A2", "CHRONOS mantém efeito em período independente", "p de Holm < 0,05 no holdout"),
    ("F06-A3", "Pares de agentes com correlação de sinais > 0,7 são redundantes", "correlação medida no holdout"),
]
LESSONS = [
    ("auditoria", "CAPITAL arredondava o valor permitido para cima e o motor de risco recusava toda compra",
     "conferir a ida e volta texto→número de qualquer valor que o motor de risco compara com limite"),
    ("auditoria", "saída de console em cp1252 quebrou scripts com acentos", "reconfigurar stdout para UTF-8 em todo script"),
    ("auditoria", "custos consumiram mais que o ganho bruto em todas as variantes", "medir rotatividade e custo antes do sinal"),
]


def main():
    t0 = time.time()
    mem = Memory(HERE / "runtime" / ("ensaio.sqlite" if DRY else "memoria.sqlite"))
    for code, text, crit in HYPOTHESES:
        mem.hypothesis(code, text, crit, "research/fase06/PRE_REGISTRO.md")
    if not mem.counts()["erros"]:
        for origin, err, lesson in LESSONS:
            mem.error(origin, err, lesson)
    used = [c for c in mem.db.execute("SELECT DISTINCT config_hash FROM experimentos WHERE segmento = ?", (HOLD_SEGMENT,))]
    if used and "--diagnostico" not in sys.argv:
        raise SystemExit(f"o holdout já foi usado por {len(used)} configurações (memória): não é mais inédito; recusado")
    manifest = json.loads((HERE / "data" / "MANIFEST.json").read_text("utf-8"))
    for name, info in manifest["arquivos"].items():
        if hashlib.sha256((HERE / "data" / name).read_bytes()).hexdigest() != info["sha256"]:
            raise SystemExit(f"{name} difere do manifesto")
    evals, daily_bars = [], {}
    for sym in SYMBOLS:
        raw = lab.load(sym)
        b1d = lab.resample(raw, "1d")
        daily_bars[sym] = b1d
        for tf in TFS:
            b = lab.resample(raw, tf)
            for fam, grid in lab.GRIDS.items():
                targets = {p: lab.signal(fam, b, p) for p in grid}
                evals.append(evaluate(f"{fam}/{tf}/{sym}", fam, b, targets, b1d))
            print(f"{sym} {tf} ok ({time.time() - t0:.0f} s)", flush=True)
    evals.append(relative_strength_eval(daily_bars))
    tested = [e for e in evals if e["holdout"]]
    adj = v.holm([e["holdout"]["teste_media"]["p_unilateral"] for e in tested])
    for e, p in zip(tested, adj):
        e["holdout"]["p_holm"] = p
    for e in evals:
        e["criterios"] = criteria(e)
        cfg = {"familia": e["familia"], "ativo": e["ativo"], "tf": e["tf"], "parametro": e["parametro_congelado"]}
        if e["holdout"] is not None:
            exp = mem.experiment(cfg, HOLD_SEGMENT, "run_fase06", "F06-E")
            mem.result(exp, e["criterios"]["veredito"], {k: v for k, v in e["criterios"].items() if k != "veredito"})
    mem.decision("run_fase06", f"aprovadas para teste prospectivo: {[e['nome'] for e in evals if e['criterios']['veredito'].startswith('aprovada')] or 'nenhuma'}",
                 "critérios C1–C7 do pré-registro; nenhuma promoção para produção sem o proprietário")
    mem.close()
    out = {"protocolo": "research/fase06/PRE_REGISTRO.md", "manifesto": manifest["arquivos"],
           "configuracoes_avaliadas_no_desenvolvimento": sum(len(e["grade"]) for e in evals),
           "testes_no_holdout": len(tested), "aprovadas": [e["nome"] for e in evals if e["criterios"]["veredito"].startswith("aprovada")],
           "tempo_s": round(time.time() - t0), "avaliacoes": evals}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / ("ensaio_desenvolvimento.json" if DRY else "resultados.json")).write_text(json.dumps(out, ensure_ascii=False, indent=1, default=float) + "\n", "utf-8")
    print(f"{len(tested)} testes no holdout; aprovadas: {out['aprovadas'] or 'nenhuma'}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
