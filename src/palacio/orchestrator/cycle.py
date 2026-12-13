"""Ciclo de análise mínimo, com REGRAS DETERMINÍSTICAS (sem IA generativa).

Participam apenas ATLAS, TREND, CHALLENGER e MAGNUS. Os demais agentes estão
configurados, mas não implementados, e por isso não aparecem na ata.
"""
from datetime import datetime, timedelta
from decimal import ROUND_DOWN, Decimal
from typing import Sequence

from palacio.quant.indicators import atr, sma
from palacio.schemas import (
    ORDER_ACTIONS, Action, AgentReport, Decision, Evidence, Frozen, Kind, Quote,
)
from palacio.simulation.broker import SimulatedBroker
from palacio.store import Store


class Candle(Frozen):
    high: float
    low: float
    close: float
    volume: float


class Meeting(Frozen):
    symbol: str
    started_at: datetime
    reports: tuple[AgentReport, ...]
    decision: Decision
    risk_approved: bool | None
    risk_reasons: tuple[str, ...] = ()
    filled: bool = False


def run_cycle(symbol: str, candles: Sequence[Candle], observed_at: datetime, source: str,
              broker: SimulatedBroker, store: Store, now: datetime) -> Meeting:
    closes = [c.close for c in candles]
    fact = lambda text: Evidence(statement=text, source=source, observed_at=observed_at, kind=Kind.FACT)

    range_ = atr([c.high for c in candles], [c.low for c in candles], closes)
    volatility = None if range_ is None else Decimal(str(round(range_ / closes[-1] * 100, 4)))
    atlas = AgentReport(
        agent="ATLAS",
        summary=f"{symbol}: último preço {closes[-1]:.2f}; ATR {volatility}%",
        evidence=(fact(f"último fechamento {closes[-1]:.2f}"), fact(f"último volume {candles[-1].volume:.2f}")),
    )

    fast, slow = sma(closes, 10), sma(closes, 30)
    if fast is None or slow is None:
        trend = AgentReport(agent="TREND", summary="histórico insuficiente",
                            uncertainties=("menos de 30 candles",))
    else:
        signal = Action.BUY if fast > slow else Action.SELL if fast < slow else Action.WAIT
        trend = AgentReport(agent="TREND", summary=f"SMA10={fast:.2f} SMA30={slow:.2f}",
                            signal=signal, evidence=(fact(f"SMA10={fast:.2f}, SMA30={slow:.2f}"),))

    objections = []
    long = sma(closes, 100)
    if long is None:
        objections.append("sem 100 candles para confirmar a tendência longa")
    elif trend.signal is Action.BUY and closes[-1] < long:
        objections.append("preço abaixo da média de 100 períodos")
    average_volume = sma([c.volume for c in candles], 20)
    if average_volume is None or candles[-1].volume < average_volume:
        objections.append("volume não confirma o movimento")
    challenger = AgentReport(agent="CHALLENGER", summary=f"{len(objections)} objeção(ões)",
                             objections=tuple(objections))

    reports = (atlas, trend, challenger)
    price = Decimal(str(round(closes[-1], 2)))
    quote = Quote(symbol=symbol, price=price, volatility_pct=volatility,
                  observed_at=observed_at, source=source)
    quotes = {symbol: quote}
    # Atualiza pico e referência diária a cada ciclo, mesmo sem ordem.
    if set(broker.portfolio.positions) <= set(quotes):
        broker.mark(quotes, now)
    held = broker.portfolio.positions.get(symbol)

    action, quantity, rationale = Action.WAIT, None, "evidência insuficiente ou contestada"
    if held and trend.signal is Action.SELL:
        action, quantity, rationale = Action.CLOSE, held, "tendência virou para baixo"
    elif held:
        action, rationale = Action.HOLD, "posição aberta sem sinal de saída"
    elif trend.signal is Action.BUY and not objections:
        # Metade do limite por ativo, como margem. Usa o caixa como base (conservador).
        budget = broker.portfolio.cash * broker.max_position_fraction / 2
        quantity = (budget / price).quantize(Decimal("0.000001"), rounding=ROUND_DOWN) or None
        if quantity:
            action, rationale = Action.BUY, "tendência de alta sem objeções"

    is_order = action in ORDER_ACTIONS
    decision = Decision(
        action=action, symbol=symbol, quantity=quantity, price=price if is_order else None,
        rationale=rationale, evidence=atlas.evidence + trend.evidence,
        uncertainties=tuple(objections) + trend.uncertainties,
        created_at=now, valid_until=now + timedelta(seconds=60),
    )

    approved, reasons, fill = None, (), None
    if is_order:
        result, fill = broker.execute(decision, quotes, now)
        approved, reasons = result.approved, result.reasons

    meeting = Meeting(symbol=symbol, started_at=now, reports=reports, decision=decision,
                      risk_approved=approved, risk_reasons=reasons, filled=fill is not None)
    for report in (*reports, AgentReport(agent="MAGNUS", summary=f"{action}: {rationale}")):
        store.remember(report.agent, report.summary)
    store.log("meeting", meeting.model_dump(mode="json"))
    return meeting
