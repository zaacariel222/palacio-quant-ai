"""Parte 2: arquiteturas A-G no motor comum. Executar: python -I op_arquiteturas.py PASTA_ZIPS [saida.json]"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import op_dados as D  # noqa: E402
import op_motor as M  # noqa: E402

FX = 5.5
QUANTIAS_BRL = (500, 1000, 5000, 10000)
MIN_NOTIONAL = (5.0, 10.0)
POLITICAS = ("rejeitar", "piso")
FRAC_PADRAO = 0.05
FRAC_LONGO_PRAZO = 0.10
N_DRAWS = 1000


def _m(r, capital, com_ic=True):
    o = {k: (round(r[k], 4) if isinstance(r[k], float) else r[k]) for k in ("retorno_liquido_pct", "liquido_usd", "bruto_usd", "custos_usd", "n_operacoes", "n_ordens", "n_recusadas",
                                                                              "queda_maxima_pct", "exposicao_media_pct")}
    o["recusadas"] = r["recusadas"]
    if com_ic and r["n_operacoes"] > 0:
        o["ic95_retorno_liquido_pct"] = [round(x, 3) for x in M.ic_bloco(M.pnl_diario(r["_eq"], capital), capital)]
    return o


def estrategias(velas, ops, s0):
    return {"A": M.trades_A(ops), "C": M.trades_C(velas, s0), "D": M.trades_D(velas, s0), "E": M.trades_E(velas, s0)}


def executar(pasta, saida=None):
    t_ini = time.time()
    velas = D.ler_candles(pasta)
    ops = D.indexar(D.carregar_ops(), velas)
    t0 = velas["BTCUSDT"]["t0"]
    s0 = (D.INICIO_S - t0) // D.H
    n = len(velas["BTCUSDT"]["c"])
    TR = estrategias(velas, ops, s0)
    res = {"rotulo": "EXPLORATORIO; simulacao; periodo 2025-03-01..2026-12-15 (ja examinado)", "periodo_horas": n - s0, "cambio_nao_verificado": FX,
           "passo_nao_verificado": M.PASSO, "min_notional_faixa": list(MIN_NOTIONAL),
           "n_trades": {k: len(v) for k, v in TR.items()}, "n_trades_G_por_sorteio": len(ops)}
    # validação do motor com as quantidades do registro (US$ 10.000)
    r = M.liquidar(M.trades_A_qtd_registro(ops), velas, s0, 10000.0, 0.05, limites=False, serie=False)
    res["validacao_motor_registro"] = {"liquido": round(r["liquido_usd"], 2), "bruto": round(r["bruto_usd"], 2), "custos": round(r["custos_usd"], 2),
                                       "alvo": {"liquido": -743.51, "bruto": -135.58, "custos": 607.93}}
    capitais = [("US$10.000 (referencia)", 10000.0, 10000.0)]
    for b in QUANTIAS_BRL:
        capitais.append((f"R${b}", b / FX, b))
    cells = []
    for nome, cap, brl in capitais:
        mins = (5.0,) if cap >= 10000 else MIN_NOTIONAL
        pols = ("rejeitar",) if cap >= 10000 else POLITICAS
        for mn in mins:
            for pol in pols:
                cells.append({"capital": nome, "cap_usd": cap, "brl": brl, "min_notional": mn, "politica": pol})
    for c in cells:
        c["res"] = {}
        for k, tr in TR.items():
            frac = FRAC_LONGO_PRAZO if k in ("D", "E") else FRAC_PADRAO
            r = M.liquidar(tr, velas, s0, c["cap_usd"], frac, c["min_notional"], c["politica"])
            c["res"][k] = _m(r, c["cap_usd"])
        r = M.liquidar(TR["E"], velas, s0, c["cap_usd"], 0.4985, c["min_notional"], c["politica"], limites=False)
        c["res"]["E50_sem_limite_49_85pct_por_ativo"] = _m(r, c["cap_usd"])
        c["res"]["F"] = {"retorno_liquido_pct": 0.0, "liquido_usd": 0.0, "bruto_usd": 0.0, "custos_usd": 0.0, "n_operacoes": 0, "queda_maxima_pct": 0.0, "exposicao_media_pct": 0.0}
        c["_G"] = {"net": [], "dd": [], "expo": [], "nops": [], "rec": []}
    # G: sorteios (laço externo nos sorteios para não guardar tudo)
    for k, tr in enumerate(M.sorteios_G(ops, velas, s0, N_DRAWS)):
        for c in cells:
            r = M.liquidar(tr, velas, s0, c["cap_usd"], FRAC_PADRAO, c["min_notional"], c["politica"])
            g = c["_G"]
            g["net"].append(r["retorno_liquido_pct"]); g["dd"].append(r["queda_maxima_pct"]); g["expo"].append(r["exposicao_media_pct"])
            g["nops"].append(r["n_operacoes"]); g["rec"].append(r["n_recusadas"])
    for c in cells:
        g = {k: np.array(v) for k, v in c.pop("_G").items()}
        a_net = c["res"]["A"]["retorno_liquido_pct"]
        c["res"]["G"] = {"sorteios": N_DRAWS, "retorno_liquido_pct_media": round(float(g["net"].mean()), 4), "p2_5_p97_5": [round(float(np.percentile(g["net"], 2.5)), 4), round(float(np.percentile(g["net"], 97.5)), 4)],
                         "queda_maxima_media_pct": round(float(g["dd"].mean()), 4), "exposicao_media_pct": round(float(g["expo"].mean()), 4), "n_operacoes_media": round(float(g["nops"].mean()), 2),
                         "n_recusadas_media": round(float(g["rec"].mean()), 2), "fracao_sorteios_abaixo_de_A": round(float((g["net"] < a_net).mean()), 4),
                         "fracao_sorteios_acima_de_zero": round(float((g["net"] > 0).mean()), 4)}
        c["liquido_brl"] = {k: round(v["liquido_usd"] * FX, 2) for k, v in c["res"].items() if "liquido_usd" in v}
    res["celulas"] = cells
    # sensibilidade ao câmbio (A, C, D, E; min 5 e 10; política rejeitar)
    sens = []
    for fx in (4.5, 5.5, 6.5):
        for b in QUANTIAS_BRL:
            for mn in MIN_NOTIONAL:
                row = {"fx": fx, "brl": b, "cap_usd": round(b / fx, 2), "min_notional": mn}
                for k in ("A", "C", "D", "E"):
                    frac = FRAC_LONGO_PRAZO if k in ("D", "E") else FRAC_PADRAO
                    r = M.liquidar(TR[k], velas, s0, b / fx, frac, mn, "rejeitar", serie=False)
                    row[k] = {"n_operacoes": r["n_operacoes"], "retorno_liquido_pct": round(r["retorno_liquido_pct"], 3)}
                sens.append(row)
    res["sensibilidade_cambio"] = sens
    res["tempo_s"] = round(time.time() - t_ini, 1)
    if saida:
        Path(saida).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", "utf-8")
    return res


if __name__ == "__main__":
    r = executar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(json.dumps(r["validacao_motor_registro"]), r["tempo_s"])
