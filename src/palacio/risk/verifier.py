"""Segunda barreira, independente do motor de risco.

Não confia na aprovação recebida nem reutiliza as contas do motor: olha a carteira COMO FICARIA
depois da ordem e confere se ela respeita os limites. Roda dentro da corretora, antes de gravar.
"""
from decimal import Decimal

TOLERANCE = Decimal("0.00000001")


def verify(decision, approval, before, after, fill, quotes, limits, now, halted: bool) -> list[str]:
    problems = []
    for nome, valor in (("quantidade", fill.quantity), ("preço", fill.price)):   # H-1: 2ª barreira também rejeita valores inválidos
        if not (isinstance(valor, Decimal) and valor.is_finite() and valor > 0):
            return [f"{nome} da execução inválida (não finita ou não positiva)"]
    if not (isinstance(fill.fee, Decimal) and fill.fee.is_finite() and fill.fee >= 0):
        return ["taxa da execução inválida"]
    if not approval.approved or approval.decision_id != decision.id:
        problems.append("aprovação não pertence a esta decisão")
    if approval.fingerprint != decision.fingerprint():
        problems.append("a decisão mudou depois da aprovação")
    if not 0 <= (now - approval.checked_at).total_seconds() <= 5:
        problems.append("aprovação vencida")
    if fill.symbol != decision.symbol or fill.quantity != decision.quantity:
        problems.append("execução diferente da decisão")
    quote = quotes.get(decision.symbol)
    if quote is None or not -5 <= (now - quote.observed_at).total_seconds() <= limits.max_data_age_seconds:
        return problems + ["cotação ausente ou desatualizada"]

    held, kept = (p.positions.get(decision.symbol, Decimal(0)) for p in (before, after))
    buying = fill.side == "BUY"
    sign = 1 if buying else -1
    if kept != held + sign * fill.quantity or kept < 0 or after.cash < 0:
        problems.append("saldo ou posição inconsistente")
    if abs(before.cash - after.cash - sign * fill.quantity * fill.price - fill.fee) > TOLERANCE:
        problems.append("caixa não confere com a execução")
    if not buying:
        return problems

    if halted:
        problems.append("compra com o sistema parado")
    if decision.symbol not in limits.allowed_symbols:
        problems.append("símbolo não autorizado")
    if not after.protection.get(decision.symbol):
        problems.append("compra sem stop-loss e take profit")
    if len(after.positions) > limits.max_open_positions:
        problems.append("posições acima do máximo")
    if set(after.positions) - set(quotes):
        return problems + ["posição sem cotação"]
    values = {s: q * quotes[s].price for s, q in after.positions.items()}
    equity = after.cash + sum(values.values())
    if equity <= 0 or values[decision.symbol] * 100 > limits.max_position_pct * equity:
        problems.append("exposição projetada por ativo acima do limite")
    if equity <= 0 or sum(values.values()) * 100 > limits.max_total_exposure_pct * equity:
        problems.append("exposição projetada total acima do limite")
    return problems
