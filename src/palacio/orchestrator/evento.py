"""Evento relevante: decide se vale chamar a IA do conselho nesta hora (Fase 09, cenário C da Fase 07).

Mesma definição medida em `research/fase07/custo_ia.py` (≈37% das horas em 9.587 horas reais):
cruzamento SMA 10/30, movimento acima de 2× a mediana absoluta, ou nova máxima/mínima de 24 candles.
Usa só candles já fechados do contexto. Sem evento, a decisão é WAIT "sem evento relevante" e nada é pago;
as proteções automáticas (stop, alvo, liquidação) continuam rodando a cada minuto, fora do conselho.
"""
from __future__ import annotations

import statistics


def _sma(c: list[float], n: int, fim: int) -> float:
    return sum(c[fim - n:fim]) / n


def evento_relevante(fechamentos: list[float]) -> str | None:
    """Motivo do evento no último candle fechado, ou None. Exige 31 candles."""
    c = fechamentos
    if len(c) < 31:
        return "histórico curto: sem base para dispensar a análise"
    motivos = []
    agora, antes = _sma(c, 10, len(c)) > _sma(c, 30, len(c)), _sma(c, 10, len(c) - 1) > _sma(c, 30, len(c) - 1)
    if agora != antes:
        motivos.append("cruzamento SMA 10/30")
    retornos = [abs(c[i] / c[i - 1] - 1) for i in range(1, len(c) - 1)]
    ultimo = abs(c[-1] / c[-2] - 1)
    mediana = statistics.median(retornos)
    if mediana > 0 and ultimo > 2 * mediana:
        motivos.append(f"movimento de {ultimo * 100:.2f}% (> 2× a mediana de {mediana * 100:.2f}%)")
    janela = c[-25:-1]
    if c[-1] >= max(janela):
        motivos.append("nova máxima de 24 candles")
    elif c[-1] <= min(janela):
        motivos.append("nova mínima de 24 candles")
    return "; ".join(motivos) or None
