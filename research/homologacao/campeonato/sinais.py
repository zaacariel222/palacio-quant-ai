"""Sinais determinísticos dos agentes REAIS (palacio.orchestrator.analysts), sem IA, sem rede.
Cada sinal no índice i usa APENAS velas[: i + 1] (velas já fechadas). Teste: tests/test_campeonato.py.
NEURAL (regressão logística) é reavaliado uma vez por dia (fechamento 00:00 UTC) por custo computacional e mantido até a próxima reavaliação.
CHRONOS, MULTIVERSE: sem sinal direcional próprio (resumem um backtest de SMA 10/30), não competem; ATLAS/SENTINEL/GUARDIAN/CAPITAL/SHIELD: dados e risco (cobertos pelo motor).
Códigos: trend: +1 BUY, -1 SELL, 0 WAIT; lev: +1 rompimento, -1 perda de suporte, 0 dentro; vis: +1 engolfo de alta, -1 de baixa."""
import re
from datetime import datetime, timezone

import numpy as np

from palacio.data.binance import Candle
from palacio.orchestrator import analysts as A
from palacio.quant.neural import MIN_CANDLES
from palacio.schemas import Action

JANELA = 300
H = 3_600_000
CAMPOS = ("trend", "trend_obj", "vol_obj", "lev", "vis", "ein_t", "neu_p", "neu_edge")


def _ctx(simbolo, janela, agora):
    return A.Context(symbol=simbolo, interval="1h", candles=janela, quotes={}, source="local", now=agora, portfolio=None, limits=None)


def calcular(velas, simbolo, i_ini: int, i_fim: int) -> dict:
    """Sinais nos índices i_ini..i_fim (inclusive). `velas` = [(t_ms, o, h, l, c, v)]. Devolve arrays de tamanho len(velas)."""
    n = len(velas)
    out = {k: np.zeros(n, dtype=float) for k in CAMPOS}
    candles = [Candle(open_time=v[0], open=v[1], high=v[2], low=v[3], close=v[4], volume=v[5]) for v in velas[: i_fim + 1]]
    neu = (0.5, 0.0)
    for i in range(i_ini, i_fim + 1):
        janela = candles[max(0, i - JANELA + 1): i + 1]
        agora = datetime.fromtimestamp((velas[i][0] + H) / 1000, timezone.utc)
        ctx = _ctx(simbolo, janela, agora)
        tr, vo, lv, vi, ei = A.trend(ctx), A.volume(ctx), A.levels(ctx), A.vision(ctx), A.einstein(ctx)
        if tr.status == "ok":
            out["trend"][i] = 1 if tr.signal is Action.BUY else -1 if tr.signal is Action.SELL else 0
            out["trend_obj"][i] = len(tr.objections) > 0
        out["vol_obj"][i] = vo.status == "ok" and len(vo.objections) > 0
        if lv.status == "ok":
            out["lev"][i] = 1 if "rompimento" in lv.summary else -1 if "perda de suporte" in lv.summary else 0
        if vi.status == "ok":
            out["vis"][i] = 1 if vi.summary.startswith("engolfo de alta") else -1 if vi.summary.startswith("engolfo de baixa") else 0
        if ei.status == "ok":
            m = re.search(r"t=(-?[0-9.]+):", ei.summary)
            out["ein_t"][i] = float(m.group(1)) if m else 0.0
        if (velas[i][0] // H) % 24 == 23:                               # fechamento 00:00 UTC: reavalia NEURAL
            if len(janela) >= MIN_CANDLES:
                nr = A.neural(ctx)
                p = re.search(r"prob\. de alta ([0-9.]+)%", nr.summary)
                edge = not any("não supera" in u for u in nr.uncertainties)
                neu = (float(p.group(1)) / 100 if p else 0.5, 1.0 if edge else 0.0)
        out["neu_p"][i], out["neu_edge"][i] = neu
    return out
