"""REPROVADO na auditoria 24-W (G1): critérios tautológicos e sem vantagem financeira. Não usar.

24-W: TREND V2 experimental. NÃO é usado em produção: o V1 (`orchestrator/analysts.trend`) segue intacto.

Parte da direção do V1 (SMA10 x SMA30) e se ABSTÉM (WAIT) quando o filtro da hipótese não passa. Só lê velas já fechadas
(as últimas 300 recebidas); não guarda estado entre chamadas. Três hipóteses (ver RELATORIO_TREND.md):

* "eficiencia" (H1): razão de eficiência de Kaufman das últimas `n` velas >= `minimo`;
* "adx"        (H2): ADX(14) >= `minimo`;
* "separacao"  (H3): (SMA10 - SMA30) / ATR(14) com módulo >= `k`, no mesmo sentido, nas últimas `m` velas.

`ESCOLHIDA` foi definida só com dados de desenvolvimento (`avaliar_trend.py --so-desenvolvimento`).
"""
from __future__ import annotations

from palacio.data.binance import Candle
from palacio.quant.indicators import adx, atr, sma

JANELA = 300
JANELA_WILDER = 150                                  # ADX/ATR: a suavização de Wilder já convergiu; poupa cálculo
ESCOLHIDA: tuple[str, dict] = ("eficiencia", {"n": 60, "minimo": 0.25})


def direcao(closes: list[float]) -> int:
    """Regra do V1: +1, -1 ou 0 (sem dados ou médias iguais)."""
    lenta = sma(closes, 30)
    if lenta is None:
        return 0
    rapida = sma(closes, 10)
    return (rapida > lenta) - (rapida < lenta)


def eficiencia(closes: list[float], n: int) -> float | None:
    """Deslocamento líquido / caminho percorrido nas últimas n variações (0 = vaivém, 1 = reta)."""
    if len(closes) <= n:
        return None
    t = closes[-n - 1:]
    caminho = sum(abs(b - a) for a, b in zip(t, t[1:]))
    return abs(t[-1] - t[0]) / caminho if caminho else 0.0


def _hlc(candles):
    return [c.high for c in candles], [c.low for c in candles], [c.close for c in candles]


def sinal_de(candles: list[Candle], hipotese: str, params: dict) -> str:
    candles = candles[-JANELA:]
    closes = [c.close for c in candles]
    d = direcao(closes)
    if not d:
        return "WAIT"
    if hipotese == "eficiencia":
        er = eficiencia(closes, params["n"])
        passa = er is not None and er >= params["minimo"]
    elif hipotese == "adx":
        forca = adx(*_hlc(candles[-JANELA_WILDER:]))
        passa = forca is not None and forca >= params["minimo"]
    elif hipotese == "separacao":
        passa = True
        for atraso in range(params["m"]):
            fim = len(candles) - atraso
            trecho = candles[max(0, fim - JANELA_WILDER):fim]
            c = closes[:fim]
            amplitude = atr(*_hlc(trecho))
            if len(c) < 30 or not amplitude or d * (sma(c, 10) - sma(c, 30)) / amplitude < params["k"]:
                passa = False
                break
    else:
        raise ValueError(f"hipótese desconhecida: {hipotese}")
    if not passa:
        return "WAIT"
    return "BUY" if d > 0 else "SELL"


def sinal(candles: list[Candle]) -> str:
    """BUY, SELL ou WAIT sobre a última vela fechada."""
    return sinal_de(candles, *ESCOLHIDA)
