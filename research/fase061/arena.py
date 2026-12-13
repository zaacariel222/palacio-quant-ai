"""Fase 06.1 — Champion vs Challenger em condições equivalentes (mesmos dias, mesmos custos, mesmo teste).

O campeão é a referência atual. Cada desafiante é comparado ao campeão pelo teste pareado da diferença de
retornos diários líquidos (bootstrap em blocos de 7 dias, unilateral) com Holm sobre todos os desafiantes.
Resultado possível para um desafiante: "superou_o_campeao" (p de Holm < 0,05 e Sharpe maior) ou "nao_superou".
Nenhum resultado promove nada: o campo "promocao" é sempre "decisao_do_proprietario".
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fase06"))
import validate as v  # noqa: E402


def _sharpe(x):
    sd = x.std(ddof=1) if len(x) > 1 else 0
    return float(x.mean() / sd * math.sqrt(365)) if sd > 0 else None


def compete(series: dict[str, np.ndarray], champion: str) -> dict:
    n = min(len(x) for x in series.values())
    s = {k: np.asarray(x[-n:], dtype=float) for k, x in series.items()}  # mesmo período para todos
    champ = s[champion]
    rows, ps = [], []
    for name, x in s.items():
        if name == champion:
            continue
        t = v.mean_test(x - champ)
        rows.append({"desafiante": name, "sharpe": _sharpe(x), "retorno_liquido_pct": float((np.prod(1 + x) - 1) * 100),
                     "diferenca_diaria_media_pct": t["media"] * 100, "p_unilateral": t["p_unilateral"]})
        ps.append(t["p_unilateral"])
    for r, p in zip(rows, v.holm(ps)):
        r["p_holm"] = p
        r["resultado"] = "superou_o_campeao" if p < 0.05 and (r["sharpe"] or -9) > (_sharpe(champ) or -9) else "nao_superou"
        r["promocao"] = "decisao_do_proprietario"
    rows.sort(key=lambda r: -(r["sharpe"] if r["sharpe"] is not None else -9))
    return {"campeao": champion, "dias": n, "sharpe_campeao": _sharpe(champ),
            "retorno_campeao_pct": float((np.prod(1 + champ) - 1) * 100), "desafiantes": rows}
