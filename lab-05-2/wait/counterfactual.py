"""Contrafactuais de WAIT — Quant Research Lab, Fase 05.2 (P03).

EXCLUSIVAMENTE em simulação. Para uma oportunidade recusada (WAIT ou
veto), calcula o que teria acontecido se a decisão recusada tivesse
sido executada — usando APENAS os dados disponíveis no momento da
decisão para definir a operação (preço de entrada, stop, take,
quantidade, custos) e os preços POSTERIORES só para medir o resultado.

Regra anti-look-ahead: o preço de entrada é o preço no índice da
decisão (ou no candle seguinte, como na arena — nunca um preço
anterior à decisão escolhido por ser favorável); stop/take são os do
desenho (3% / 6% por defeito); os custos são taxa + slippage por
perna. Nenhum parâmetro é ajustado depois de ver o resultado.

AVISO REGISTADO EM CADA RESULTADO: o contrafactual NÃO prova que a
decisão estava errada. Uma decisão correta ex ante (sem edge, sem
dados, com risco) pode ter um contrafactual positivo por sorte — e
vice-versa. O contrafactual mede custo de oportunidade, não erro de
decisão (LOSS_INVESTIGATION.md §7.4).
"""
from __future__ import annotations

from dataclasses import dataclass

DISCLAIMER = (
    "Contrafactual em simulação: NÃO prova que a decisão estava errada. "
    "Mede o custo de oportunidade ex post; a decisão deve ser julgada "
    "com a informação disponível no momento (ex ante).")


@dataclass
class CounterfactualResult:
    decision_id: str
    action: str
    entry_price: float
    exit_price: float | None
    exit_reason: str  # take_profit | stop_loss | horizon | sem_execucao
    pnl_pct_net: float | None
    would_have_profit: bool | None
    horizon_bars: int
    disclaimer: str = DISCLAIMER


def counterfactual(decision_id: str, action: str, prices: list[float],
                   decision_index: int, horizon_bars: int = 24,
                   stop_loss_pct: float = 0.03,
                   take_profit_pct: float = 0.06,
                   fee_rate: float = 0.001,
                   slippage_rate: float = 0.0005,
                   execute_next_bar: bool = True) -> CounterfactualResult:
    """Simula o que teria acontecido com a oportunidade recusada.

    ``prices``: série completa de preços; ``decision_index``: índice do
    preço conhecido no momento da decisão. A entrada usa o preço de
    ``decision_index + 1`` (execução no candle seguinte, como na arena)
    ou de ``decision_index`` se ``execute_next_bar`` for False.
    O resultado é medido até ``horizon_bars`` depois da entrada, ou
    até stop/take disparar primeiro (verificado barra a barra).
    """
    if not decision_id:
        raise ValueError("decision_id obrigatório")
    if action not in ("BUY", "SELL"):
        raise ValueError("action deve ser BUY ou SELL")
    if not prices or len(prices) < 2:
        raise ValueError("prices precisa de ao menos 2 pontos")
    if any(p <= 0 for p in prices):
        raise ValueError("todos os preços devem ser > 0")
    if not 0 <= decision_index < len(prices):
        raise ValueError("decision_index fora da série")
    if horizon_bars < 1:
        raise ValueError("horizon_bars deve ser >= 1")
    if not 0 < stop_loss_pct < 1 or not 0 < take_profit_pct < 1:
        raise ValueError("stop/take devem estar entre 0 e 1")
    if fee_rate < 0 or slippage_rate < 0:
        raise ValueError("fee/slippage devem ser >= 0")

    entry_index = decision_index + 1 if execute_next_bar else decision_index
    if entry_index >= len(prices):
        return CounterfactualResult(
            decision_id=decision_id, action=action,
            entry_price=float(prices[decision_index]),
            exit_price=None, exit_reason="sem_execucao",
            pnl_pct_net=None, would_have_profit=None,
            horizon_bars=horizon_bars)
    entry = float(prices[entry_index])
    if action == "BUY":
        stop = entry * (1 - stop_loss_pct)
        take = entry * (1 + take_profit_pct)
    else:
        stop = entry * (1 + stop_loss_pct)
        take = entry * (1 - take_profit_pct)

    exit_price: float | None = None
    exit_reason = "horizon"
    last = min(len(prices) - 1, entry_index + horizon_bars)
    for i in range(entry_index + 1, last + 1):
        p = float(prices[i])
        hit_take = (p >= take) if action == "BUY" else (p <= take)
        hit_stop = (p <= stop) if action == "BUY" else (p >= stop)
        if hit_take and hit_stop:
            # Ambos no mesmo candle: conservador — assume-se o stop.
            exit_price, exit_reason = stop, "stop_loss"
            break
        if hit_take:
            exit_price, exit_reason = take, "take_profit"
            break
        if hit_stop:
            exit_price, exit_reason = stop, "stop_loss"
            break
    if exit_price is None:
        exit_price = float(prices[last])
        exit_reason = "horizon"
    cost = 2 * (fee_rate + slippage_rate)
    if action == "BUY":
        gross = exit_price / entry - 1
    else:
        gross = entry / exit_price - 1
    pnl_net = gross - cost
    return CounterfactualResult(
        decision_id=decision_id, action=action, entry_price=entry,
        exit_price=exit_price, exit_reason=exit_reason,
        pnl_pct_net=round(pnl_net, 6),
        would_have_profit=bool(pnl_net > 0),
        horizon_bars=horizon_bars)
