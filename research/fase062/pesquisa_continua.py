"""Fase 06.2 — ciclo de pesquisa contínua (item 05). Somente pesquisa; nada é promovido.

Cada execução:
1. mede a qualidade dos dados (lacunas, duplicados, volume zero, saltos, OHLC incoerente) e compara com a execução anterior;
2. mede deriva dos atributos (PSI dos últimos 90 dias contra os 2 anos anteriores);
3. detecta mudança de regime (motor causal da Fase 06.1);
4. identifica informação redundante (pares de atributos com |correlação| > 0,9);
5. avalia a degradação dos candidatos (guardião de perdas) e a competição contra o campeão (arena);
6. registra tudo na memória somente-acréscimo, inclusive resultados negativos, com a versão do código (commit).

Promoção para produção não existe aqui: memory.promote() levanta PermissionError e a arena sempre devolve
"decisao_do_proprietario". Uso: python research/fase062/pesquisa_continua.py [--memoria caminho] [--estado caminho]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fase061"))
sys.path.insert(0, str(HERE.parent / "fase06"))
import arena  # noqa: E402
import guardiao_perdas as G  # noqa: E402
import lab  # noqa: E402
import regime as RG  # noqa: E402
from memory import Memory  # noqa: E402
from run_fase061 import features  # noqa: E402

FEATURES = ["ret1", "ret5", "ret20", "ret60", "ret90", "vol20", "vol60", "dist_sma50", "dist_sma200", "volume_rel20", "rsi14"]
HOUR = 3_600_000


def data_quality(b: lab.Bars) -> dict:
    d = np.diff(b.t)
    r = b.c[1:] / b.c[:-1] - 1
    return {"candles": int(len(b.t)), "ultimo": int(b.t[-1]), "lacunas": int((d > HOUR).sum()), "duplicados_ou_fora_de_ordem": int((d <= 0).sum()),
            "volume_zero": int((b.v == 0).sum()), "saltos_acima_25pct": int((np.abs(r) > 0.25).sum()),
            "ohlc_incoerente": int(((b.h < np.maximum(b.o, b.c)) | (b.l > np.minimum(b.o, b.c)) | (b.l <= 0)).sum())}


def quality_changes(prev: dict | None, now: dict) -> list[str]:
    if not prev:
        return []
    out = []
    for k in ("lacunas", "duplicados_ou_fora_de_ordem", "volume_zero", "saltos_acima_25pct", "ohlc_incoerente"):
        if now[k] > prev[k]:
            out.append(f"{k}: {prev[k]} → {now[k]}")
    if now["candles"] < prev["candles"]:
        out.append(f"série encolheu: {prev['candles']} → {now['candles']} candles")
    return out


def psi(ref: np.ndarray, cur: np.ndarray, bins: int = 10) -> float:
    ref, cur = ref[~np.isnan(ref)], cur[~np.isnan(cur)]
    if len(ref) < 50 or len(cur) < 20:
        return float("nan")
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    edges[0], edges[-1] = -np.inf, np.inf
    a = np.histogram(ref, edges)[0] / len(ref) + 1e-6
    c = np.histogram(cur, edges)[0] / len(cur) + 1e-6
    return float(((c - a) * np.log(c / a)).sum())


def redundancy(X: np.ndarray, names: list[str], thr: float = 0.9) -> list[dict]:
    ok = ~np.isnan(X).any(1)
    C = np.corrcoef(X[ok].T)
    return [{"a": names[i], "b": names[j], "correlacao": float(C[i, j])}
            for i in range(len(names)) for j in range(i + 1, len(names)) if abs(C[i, j]) > thr]


def git_version() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=HERE, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "desconhecida"


def cycle(symbols: list[str], mem: Memory, state_path: Path, candidates: dict[str, dict[str, np.ndarray]] | None = None,
          champion: str | None = None) -> dict:
    state = json.loads(state_path.read_text("utf-8")) if state_path.exists() else {}
    version = git_version()
    report = {"executado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"), "versao": version, "ativos": {}}
    for sym in symbols:
        raw = lab.load(sym)
        q = data_quality(raw)
        changes = quality_changes(state.get(sym, {}).get("qualidade"), q)
        b = lab.resample(raw, "1d")
        X = features(b)
        cur, ref = X[-90:], X[-90 - 730:-90]
        drift = {n: psi(ref[:, i], cur[:, i]) for i, n in enumerate(FEATURES)}
        reg = RG.classify(b.c, b.qv)
        label = str(reg["rotulo"][-1])
        prev_label = state.get(sym, {}).get("regime")
        a = {"qualidade": q, "mudancas_na_qualidade": changes, "deriva_psi": drift,
             "atributos_com_deriva_forte": [n for n, p in drift.items() if p == p and p > 0.25],
             "regime": label, "mudanca_de_regime_desde_ultima_execucao": prev_label is not None and prev_label != label,
             "choque_hoje": bool(reg["choque"][-1]), "liquidez_reduzida_hoje": bool(reg["liquidez_reduzida"][-1]),
             "redundancias": redundancy(X[-730:], FEATURES)}
        if candidates and sym in candidates and champion:
            series = candidates[sym]
            a["arena"] = arena.compete(series, champion)
            a["degradacao"] = {k: G.diagnose(x[:-90], x[-90:])["estado"] for k, x in series.items() if len(x) > 180}
        report["ativos"][sym] = a
        for ch in changes:
            mem.error("pesquisa_continua", f"{sym}: mudança na qualidade dos dados — {ch}", "verificar a fonte antes de usar dados novos")
        mem.market_context("prospectivo", sym, f"regime {label}; deriva forte: {', '.join(a['atributos_com_deriva_forte']) or 'nenhuma'}")
        state[sym] = {"qualidade": q, "regime": label}
    mem.version("pesquisa_continua", version, "ciclo de pesquisa contínua executado")
    state_path.write_text(json.dumps(state, indent=1) + "\n", "utf-8")
    return report


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--memoria", default=str(HERE / "results" / "memoria_pesquisa_continua.sqlite"))
    ap.add_argument("--estado", default=str(HERE / "results" / "estado_pesquisa_continua.json"))
    ap.add_argument("--ativos", default="BTCUSDT,ETHUSDT")
    args = ap.parse_args()
    mem = Memory(args.memoria)
    try:
        rep = cycle(args.ativos.split(","), mem, Path(args.estado))
    finally:
        mem.close()
    out = HERE / "results" / "pesquisa_continua_ultimo.json"
    out.write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for s, a in rep["ativos"].items():
        print(s, a["regime"], "mudanças:", a["mudancas_na_qualidade"], "deriva forte:", a["atributos_com_deriva_forte"],
              "redundâncias:", [(r["a"], r["b"], round(r["correlacao"], 2)) for r in a["redundancias"]])


if __name__ == "__main__":
    main()
