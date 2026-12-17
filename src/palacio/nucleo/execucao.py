"""Módulo 5 — Execução e reconciliação.

Executa pela corretora existente (simulada ou Testnet, com o motor de risco e a verificação independente) e, depois
de cada execução, refaz caixa e posições a partir do livro de execuções. Divergência = parada de emergência e
registro na auditoria: nenhuma nova entrada até alguém conferir.
"""
from __future__ import annotations

from palacio.schemas import ORDER_ACTIONS, Action


def executar(broker, decisao, ctx):
    if decisao.action not in ORDER_ACTIONS:
        return None, (), None
    quotes, agora = ctx.quotes, ctx.now
    if ctx.refresh:
        quotes, agora = ctx.refresh()              # cotação e horário atuais na hora de executar
    resultado, fill = broker.execute(decisao, quotes, agora, origin="nucleo")
    return resultado.approved, tuple(resultado.reasons), fill


def reconciliar(broker, store) -> str | None:
    problema = broker.reconcile()
    if problema:
        store.put("halt", True)
        store.log("reconciliation_failed", {"problem": problema, "origem": "nucleo"})
        broker.sync_halt()
    return problema


def parado(broker) -> bool:
    broker.sync_halt()
    return broker.halted


__all__ = ["executar", "reconciliar", "parado", "Action"]
