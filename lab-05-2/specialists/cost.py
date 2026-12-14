"""COST (31) — Custos. Quant Research Lab, Fase 05.2.

Missão (AGENT_AUDIT.md §6.3): medir o custo total de cada decisão,
ciclo, agente e estratégia — e dizer quando o custo come o retorno.

Fontes de custo (desenho oficial lido na Fase 05):
- execução: taxa 0,1% + slippage 0,05% por perna (broker.py); o backtest
  soma ainda metade do spread (0,01% por lado).
- IA: preços Claude em models.yaml (haiku 0,1/0,5; sonnet 2,0/10,0
  USD por milhão de tokens, entrada/saída); orçamento diário 2,00 USD.
- dados: custo declarado pelo chamador; desconhecido = declarado,
  nunca assumido como zero.

Guardrail: nenhum custo é estimado sem fonte. Se um componente for
desconhecido (None), o total sai marcado como "desconhecido" e o
``CostBreakdown`` regista ``unknown_components`` — nunca se assume zero.
Sem teto autorizado, nada pago roda (guarda do Gateway).
"""
from __future__ import annotations

from dataclasses import dataclass, field

DEFAULT_FEE_RATE = 0.001
DEFAULT_SLIPPAGE_RATE = 0.0005
DEFAULT_SPREAD_HALF = 0.0001  # metade do spread de 0,02% (backtest)
DAILY_AI_BUDGET_USD = 2.00  # models.yaml: daily_cost_budget_usd

# USD por milhão de tokens (entrada, saída) — models.yaml, só Claude.
AI_PRICES_PER_MILLION = {
    "claude-haiku-5-5": (0.1, 0.5),
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-opus-5-5": (4.0, 20.0),
}


@dataclass
class CostBreakdown:
    fee: float
    slippage: float
    spread: float
    ai_cost_usd: float
    data_cost_usd: float
    total_usd: float
    unknown_components: list[str] = field(default_factory=list)
    breakeven_return_pct: float | None = None


def _check_rate(name: str, value: float) -> None:
    if not isinstance(value, (int, float)) or value < 0:
        raise ValueError(f"{name} deve ser numérico e >= 0")


def execution_cost(notional: float, fee_rate: float = DEFAULT_FEE_RATE,
                   slippage_rate: float = DEFAULT_SLIPPAGE_RATE,
                   spread_half: float = 0.0) -> dict:
    """Custo de UMA perna (compra ou venda) sobre o valor negociado."""
    if not isinstance(notional, (int, float)) or notional <= 0:
        raise ValueError("notional deve ser > 0")
    _check_rate("fee_rate", fee_rate)
    _check_rate("slippage_rate", slippage_rate)
    _check_rate("spread_half", spread_half)
    fee = notional * fee_rate
    slip = notional * slippage_rate
    spread = notional * spread_half
    return {"fee": fee, "slippage": slip, "spread": spread,
            "total": fee + slip + spread}


def ai_call_cost(model: str, input_tokens: int,
                 output_tokens: int) -> float:
    """Custo em USD de uma chamada de IA, pelo preço registado.

    Modelo sem preço registado (ex.: grok/openai/gemini, sem preço em
    models.yaml) -> ValueError: custo desconhecido, não zero.
    """
    if model not in AI_PRICES_PER_MILLION:
        raise ValueError(
            f"modelo {model!r} sem preço registado em models.yaml; "
            "custo desconhecido — não assumir zero.")
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("tokens devem ser >= 0")
    pin, pout = AI_PRICES_PER_MILLION[model]
    return input_tokens / 1_000_000 * pin + output_tokens / 1_000_000 * pout


def cost_per_trade(notional: float, fee_rate: float = DEFAULT_FEE_RATE,
                   slippage_rate: float = DEFAULT_SLIPPAGE_RATE,
                   spread_half: float = DEFAULT_SPREAD_HALF,
                   ai_cost_usd: float = 0.0,
                   data_cost_usd: float | None = None) -> CostBreakdown:
    """Custo total de um trade (ida e volta) + custos associados.

    ``data_cost_usd=None`` significa custo de dados DESCONHECIDO:
    o total sai marcado em ``unknown_components``.
    """
    if ai_cost_usd is None or ai_cost_usd < 0:
        raise ValueError("ai_cost_usd deve ser numérico e >= 0")
    leg = execution_cost(notional, fee_rate, slippage_rate, spread_half)
    fee = 2 * leg["fee"]
    slip = 2 * leg["slippage"]
    spread = 2 * leg["spread"]
    unknown: list[str] = []
    data_cost = 0.0
    if data_cost_usd is None:
        unknown.append("data_cost_usd")
    else:
        if data_cost_usd < 0:
            raise ValueError("data_cost_usd deve ser >= 0")
        data_cost = float(data_cost_usd)
    total = fee + slip + spread + float(ai_cost_usd) + data_cost
    breakeven = (fee + slip + spread) / notional if notional else None
    return CostBreakdown(fee=fee, slippage=slip, spread=spread,
                         ai_cost_usd=float(ai_cost_usd),
                         data_cost_usd=data_cost, total_usd=total,
                         unknown_components=unknown,
                         breakeven_return_pct=breakeven)


def cost_per_agent(agent_records: list[dict]) -> dict:
    """Agrega custos por agente a partir de registros.

    Cada registro: {"agent": str, "ai_cost_usd": float|None,
    "trade_cost_usd": float|None, "n_decisions": int}.
    Componente None = desconhecido (contado em ``unknown``).
    """
    if not isinstance(agent_records, list):
        raise ValueError("agent_records deve ser uma lista")
    per_agent: dict[str, dict] = {}
    for rec in agent_records:
        if not isinstance(rec, dict) or not rec.get("agent"):
            raise ValueError("cada registro precisa de 'agent'")
        agent = rec["agent"]
        slot = per_agent.setdefault(agent, {
            "ai_cost_usd": 0.0, "trade_cost_usd": 0.0,
            "n_decisions": 0, "unknown": []})
        for key in ("ai_cost_usd", "trade_cost_usd"):
            val = rec.get(key)
            if val is None:
                if key not in slot["unknown"]:
                    slot["unknown"].append(key)
            else:
                if val < 0:
                    raise ValueError(f"{key} deve ser >= 0")
                slot[key] += float(val)
        slot["n_decisions"] += int(rec.get("n_decisions", 0))
    for agent, slot in per_agent.items():
        slot["total_usd"] = slot["ai_cost_usd"] + slot["trade_cost_usd"]
        slot["cost_per_decision"] = (
            slot["total_usd"] / slot["n_decisions"]
            if slot["n_decisions"] else 0.0)
    return per_agent


def budget_check(total_ai_usd: float,
                 budget_usd: float = DAILY_AI_BUDGET_USD) -> dict:
    """Verifica o gasto de IA contra o orçamento diário (2,00 USD)."""
    if total_ai_usd < 0 or budget_usd <= 0:
        raise ValueError("valores inválidos para budget_check")
    return {
        "total_ai_usd": total_ai_usd,
        "budget_usd": budget_usd,
        "remaining_usd": budget_usd - total_ai_usd,
        "usage_pct": 100.0 * total_ai_usd / budget_usd,
        "within_budget": total_ai_usd <= budget_usd,
    }
