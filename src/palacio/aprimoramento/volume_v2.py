"""24-W, EXPERIMENTAL: VOLUME V2. Não é usado pela produção.

Regras determinísticas sobre velas já fechadas (só passado). Cada sinal descreve uma ANOMALIA estatística de preço e volume.
`padrao_suspeito` significa "alta rápida com volume anormal e devolvida logo depois": pode ter causa legítima (notícia,
liquidação, erro da corretora). NUNCA é manipulação comprovada; com velas não há como saber quem negociou nem por quê.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median, pstdev

from palacio.data.binance import Candle

SINAIS = ("pico_anormal", "colapso", "divergencia", "liquidez_insuficiente", "padrao_suspeito", "rompimento_sem_confirmacao")
BASE = 20          # velas da mediana de referência
MINIMO = BASE + 1  # com menos que isto não há referência: nenhum sinal (abstenção)


@dataclass(frozen=True)
class Parametros:
    # escolhidos só na partição de desenvolvimento (research/fase24/excelencia_24w/avaliar_volume.py)
    pico: float = 4.0            # volume >= pico x mediana das 20 anteriores
    liquidez_vela: float = 0.3   # volume da última vela < x mediana das 20 anteriores
    liquidez_media: float = 0.4  # mediana das últimas 5 < x mediana das 30 antes delas
    suspeito_volume: float = 4.0
    suspeito_alta: float = 0.10  # alta mínima do salto
    suspeito_z: float = 2.0      # e em desvios-padrão dos retornos anteriores
    suspeito_devolve: float = 0.65
    suspeito_velas: int = 2      # velas entre o salto e a devolução


PADRAO = Parametros()


def _padrao_suspeito(c: list[Candle], p: Parametros) -> bool:
    n = len(c)
    for atraso in range(p.suspeito_velas + 1):     # 0: a mesma vela sobe e devolve (pavio)
        s = n - 1 - atraso
        if s < MINIMO:
            break
        base = c[s - 1].close
        antes = c[max(0, s - BASE):s]
        tipico = median(v.volume for v in antes)
        if base <= 0 or tipico <= 0 or c[s].volume < p.suspeito_volume * tipico:
            continue
        fechos = [v.close for v in c[max(0, s - 31):s]]
        sigma = pstdev([b / a - 1 for a, b in zip(fechos, fechos[1:]) if a > 0])
        topo = max(v.high for v in c[s:])
        alta = topo / base - 1
        if alta >= max(p.suspeito_alta, p.suspeito_z * sigma) and (topo - c[-1].close) / (topo - base) >= p.suspeito_devolve:
            return True
    return False


def sinais(candles: list[Candle], p: Parametros = PADRAO) -> set[str]:
    """Sinais sobre a última vela fechada. Usa no máximo as últimas 60."""
    c = list(candles[-60:])
    if len(c) < MINIMO:
        return set()
    ultima, anteriores = c[-1], c[-BASE - 1:-1]
    tipico = median(v.volume for v in anteriores)
    if tipico <= 0:
        return {"liquidez_insuficiente"}
    out: set[str] = set()
    razao = ultima.volume / tipico

    if razao >= p.pico:
        out.add("pico_anormal")

    recentes = median(v.volume for v in c[-6:-1])
    if recentes > 0 and ultima.volume < 0.35 * recentes:
        out.add("colapso")

    longa = c[-35:-5]
    base_longa = median(v.volume for v in longa) if len(longa) >= BASE else 0.0
    if razao < p.liquidez_vela or (base_longa > 0 and median(v.volume for v in c[-5:]) < p.liquidez_media * base_longa):
        out.add("liquidez_insuficiente")

    # preço anda 10% ou mais em 10 velas enquanto o volume típico cai 30% ou mais
    ret = ultima.close / c[-11].close - 1 if c[-11].close > 0 else 0.0
    antes = median(v.volume for v in c[-20:-10])
    if abs(ret) >= 0.10 and antes > 0 and median(v.volume for v in c[-10:]) < 0.7 * antes:
        out.add("divergencia")

    fora = ultima.close > max(v.high for v in anteriores) or ultima.close < min(v.low for v in anteriores)
    if fora and razao < 1.2:
        out.add("rompimento_sem_confirmacao")

    if _padrao_suspeito(c, p):
        out.add("padrao_suspeito")
    return out
