"""Módulo 3 — Gerenciamento de risco.

Três camadas, nesta ordem, nenhuma contornável pela IA:
1. bloqueios de pré-decisão (dados com falha, parada de emergência);
2. parecer da IA auxiliar, que só pode VETAR (BUY -> WAIT), nunca criar ou aumentar uma ordem;
3. o motor de risco independente existente (palacio.risk.engine), aplicado na execução, sem alteração de limites.
"""
from __future__ import annotations

from palacio.schemas import Action


def bloqueios(mercado, parado: bool) -> tuple[str, ...]:
    motivos = [f"dados: {p}" for p in mercado.problemas_dados]
    if parado:
        motivos.append("parada de emergência ativa")
    return tuple(motivos)


def aplicar_parecer_ia(acao: Action, parecer: dict | None) -> tuple[Action, str | None]:
    """A IA auxiliar pode pedir para NÃO entrar; qualquer outro pedido é ignorado e registrado."""
    if not parecer:
        return acao, None
    pedido = str(parecer.get("signal", "")).upper()
    if acao is Action.BUY and pedido in ("WAIT", "HOLD", "SELL", "CLOSE"):
        return Action.WAIT, f"IA auxiliar vetou a entrada: {parecer.get('summary', '')}"[:300]
    if pedido and pedido != str(acao):
        return acao, f"IA auxiliar pediu {pedido}; ignorado (a IA não cria nem aumenta ordens)"
    return acao, None
