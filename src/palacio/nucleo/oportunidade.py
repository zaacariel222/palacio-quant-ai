"""Módulo 2 — Identificação de oportunidades.

Regra de entrada (a mesma das regras determinísticas atuais, que a IA nunca contrariou nas reuniões medidas):
TREND em alta, nenhuma objeção calculada, sem posição. Regra de saída: TREND em baixa com posição.

O "episódio" é a alta atual do TREND. Seu estado fica no banco (sobrevive a reinícios) e serve para:
- avaliar a alta no máximo duas vezes com IA auxiliar (quando aparece e quando as condições ficam favoráveis);
- dar à entrada uma chave única por episódio (nenhuma alta gera duas entradas).
"""
from __future__ import annotations

from dataclasses import dataclass

from palacio.schemas import Action


@dataclass(frozen=True)
class Oportunidade:
    acao: Action                 # BUY, CLOSE ou WAIT/HOLD
    motivo: str
    episodio: int | None
    nova: bool                   # primeira avaliação deste episódio neste estado (dispara IA auxiliar, se houver)
    favoravel: bool


def inicio_da_alta(candles, limite: int = 500) -> int:
    """open_time do primeiro candle da alta atual (SMA10 > SMA30), olhando no máximo `limite` candles para trás."""
    closes = [float(c.close) for c in candles]
    inicio = len(closes) - 1
    for i in range(len(closes) - 1, max(29, len(closes) - 1 - limite), -1):
        janela = closes[:i + 1]
        if sum(janela[-10:]) / 10 > sum(janela[-30:]) / 30:
            inicio = i
        else:
            break
    return candles[inicio].open_time


def episodio(store, symbol: str, candles, sinal, favoravel: bool, posicionado: bool) -> tuple[bool, int | None]:
    """Atualiza o estado da alta no banco e diz se esta hora é uma avaliação nova. Ver pipeline._portao."""
    chave, vela = f"portao:{symbol}", candles[-1].open_time
    antes = store.get(chave) or {}
    if sinal is not Action.BUY:
        store.put(chave, {"trend": str(sinal) if sinal else None, "episodio": None, "avaliados": [], "vela": vela})
        return False, None
    if antes.get("trend") == str(Action.BUY) and antes.get("episodio") is not None:
        ep, avaliados = antes["episodio"], set(antes.get("avaliados", []))
    elif antes:
        ep, avaliados = vela, set()
    else:
        ep, avaliados = inicio_da_alta(candles), set()
    nova = not avaliados or (favoravel and "favoravel" not in avaliados)
    if nova and not posicionado:
        avaliados |= {"inicial", "favoravel"} if favoravel else {"inicial"}
    store.put(chave, {"trend": str(Action.BUY), "episodio": ep, "avaliados": sorted(avaliados), "vela": vela,
                      "favoravel": favoravel})
    return nova, ep


def identificar(store, ctx, mercado) -> Oportunidade:
    posicionado = ctx.symbol in ctx.portfolio.positions
    favoravel = mercado.sinal is Action.BUY and not mercado.objecoes and not mercado.problemas_dados
    nova, ep = episodio(store, ctx.symbol, ctx.candles, mercado.sinal, favoravel, posicionado)
    if posicionado:
        if mercado.sinal is Action.SELL:
            return Oportunidade(Action.CLOSE, f"saída: TREND em baixa ({mercado.resumo_tendencia})", ep, nova, favoravel)
        return Oportunidade(Action.HOLD, "posição mantida: TREND sem baixa", ep, nova, favoravel)
    if favoravel:
        return Oportunidade(Action.BUY, f"entrada: TREND em alta sem objeção calculada ({mercado.resumo_tendencia})",
                            ep, nova, favoravel)
    if mercado.sinal is Action.BUY:
        why = "; ".join((*mercado.objecoes, *mercado.problemas_dados))
        return Oportunidade(Action.WAIT, f"alta com objeção calculada: {why}", ep, nova, favoravel)
    return Oportunidade(Action.WAIT, f"sem alta do TREND ({mercado.sinal})", ep, nova, favoravel)
