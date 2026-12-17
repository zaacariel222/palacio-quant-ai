"""Módulo 4 — Gestão de capital e carteira.

Mesmas regras da produção: compra usa no máximo metade da fração máxima de posição sobre o caixa; não acumula;
não vende a descoberto; saída encerra a posição inteira. Gera a Decisão (que ainda passa pelo motor de risco).
"""
from __future__ import annotations

from datetime import timedelta
from decimal import ROUND_DOWN, Decimal

from palacio.schemas import ORDER_ACTIONS, Action, Decision, Evidence, Kind


def decidir(ctx, acao: Action, motivo: str, episodio, fracao_max: Decimal) -> Decision:
    held = ctx.portfolio.positions.get(ctx.symbol)
    preco = ctx.quotes[ctx.symbol].price
    quantidade = None
    if acao is Action.BUY and held:
        acao, motivo = Action.HOLD, f"HOLD: já existe posição em {ctx.symbol}; nova compra não acumula"
    if acao in (Action.SELL, Action.CLOSE):
        acao = Action.CLOSE if held else Action.WAIT
        motivo = motivo if held else "WAIT: venda sem posição aberta"
    if acao is Action.BUY:
        quantidade = (ctx.portfolio.cash * fracao_max / 2 / preco).quantize(Decimal("0.000001"), rounding=ROUND_DOWN)
        if not quantidade:
            acao, quantidade, motivo = Action.WAIT, None, f"WAIT: tamanho abaixo do mínimo (caixa {ctx.portfolio.cash})"
    elif acao is Action.CLOSE:
        quantidade = held
    prova = (Evidence(statement=f"cotação de {ctx.symbol}: {preco}", source=ctx.quotes[ctx.symbol].source,
                      observed_at=ctx.quotes[ctx.symbol].observed_at, kind=Kind.FACT),)
    chave = None
    if acao is Action.BUY:
        chave = f"{ctx.symbol}:{ctx.interval}:entrada:{episodio}" if episodio is not None else None
    if acao in ORDER_ACTIONS and chave is None:
        chave = f"{ctx.symbol}:{ctx.interval}:{ctx.candles[-1].open_time}:{acao}"
    return Decision(action=acao, symbol=ctx.symbol, quantity=quantidade,
                    price=preco if acao in ORDER_ACTIONS else None, rationale=motivo,
                    evidence=prova if acao in ORDER_ACTIONS else (), created_at=ctx.now,
                    valid_until=ctx.now + timedelta(seconds=180), dedupe_key=chave)
