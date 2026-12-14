"""SHERLOCK (25) — Investigação de perdas. Quant Research Lab, Fase 05.2.

Missão (AGENT_AUDIT.md §6.3): para cada perda simulada (e cada ganho
atípico), determinar a causa com evidência: qual agente, qual decisão,
qual dado, qual custo, qual regime.

Só pesquisa/simulação. Não executa ordens, não altera decisões passadas
nem produção, não atribui intenção sem evidência. Todo número vem de
cálculo executado sobre os registros fornecidos. Sem evidência
suficiente, a causa é "desconhecida" — nunca inventada.

Causas possíveis (alinhadas às hipóteses H1–H26 de LOSS_INVESTIGATION.md):
- "custo": taxas+slippage consumiram o resultado (H7/H18)
- "stop_antecipado": stop de 3% disparado e o preço recuperou (H15)
- "sinal_errado": entrada contra a direção posterior de 24 candles (H6/H9)
- "dados": decisão tomada sobre dados degradados/ausentes (H1/H21)
- "regime_inadequado": estratégia de tendência operando em lateral (H6)
- "volatilidade": movimento extremo fora do desenho (H15/H19)
- "desconhecida": sem evidência suficiente para atribuir causa
- "sem_perda": o trade não teve prejuízo (nada a investigar)

Entradas: registros de trades já ocorridos em simulação (dicts).
Saídas: Investigation (dataclass) por trade, com causa primária,
contribuintes, evidências citadas e confiança declarada.
"""
from __future__ import annotations

from dataclasses import dataclass, field

CAUSES = (
    "custo",
    "stop_antecipado",
    "sinal_errado",
    "dados",
    "regime_inadequado",
    "volatilidade",
    "desconhecida",
    "sem_perda",
)

# Custo de ida-e-volta do desenho oficial (broker.py): 0,1% taxa + 0,05%
# slippage por perna -> ~0,3% por trade. Usado só como referência.
ROUND_TRIP_COST_PCT = 0.003


@dataclass
class Investigation:
    trade_id: str
    primary_cause: str
    contributing_causes: list[str] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)
    confidence: str = "baixa"  # baixa | media | alta
    recommendation: str = ""
    agent_responsible: str | None = None


def _require_trade(trade: dict) -> None:
    if not isinstance(trade, dict):
        raise ValueError("trade deve ser um dict")
    for key in ("trade_id", "pnl"):
        if key not in trade:
            raise ValueError(f"trade sem campo obrigatório: {key}")
    if not isinstance(trade["pnl"], (int, float)):
        raise ValueError("pnl deve ser numérico")
    if not isinstance(trade["trade_id"], str) or not trade["trade_id"]:
        raise ValueError("trade_id deve ser uma string não vazia")


def investigate(trade: dict) -> Investigation:
    """Atribui causa a um trade simulado, com evidência.

    Campos opcionais do trade (todos com valor ausente = "não informado",
    nunca assumido): ``cost`` (custos totais), ``exit_reason``
    ("stop_loss" | "take_profit" | "signal" | ...), ``entry_price``,
    ``exit_price``, ``price_24_after_exit`` (preço 24 candles após a
    saída, para testar H15), ``agent`` (agente da decisão),
    ``data_degraded`` (bool), ``regime`` ("tendencia_alta" |
    "tendencia_baixa" | "lateral" | "volatil" | "crise"),
    ``signal_return_24`` (retorno do preço 24 candles após o sinal),
    ``atr_pct`` (volatilidade ATR/preço no momento, fração).
    """
    _require_trade(trade)
    pnl = float(trade["pnl"])
    if pnl >= 0:
        return Investigation(
            trade_id=trade["trade_id"],
            primary_cause="sem_perda",
            evidence=[f"pnl={pnl:.2f} >= 0: não há perda a investigar."],
            confidence="alta",
            recommendation="Nenhuma investigação necessária.",
            agent_responsible=trade.get("agent"),
        )

    evidence: list[str] = [f"pnl={pnl:.2f} (prejuízo)."]
    contributors: list[str] = []
    scores: dict[str, int] = {}

    def add(cause: str, points: int, text: str) -> None:
        scores[cause] = scores.get(cause, 0) + points
        evidence.append(text)
        if cause not in contributors:
            contributors.append(cause)

    cost = trade.get("cost")
    if cost is not None:
        if not isinstance(cost, (int, float)) or cost < 0:
            raise ValueError("cost deve ser numérico e >= 0")
        if abs(pnl) > 0 and float(cost) >= 0.5 * abs(pnl):
            add("custo", 2,
                f"custo={float(cost):.2f} representa "
                f"{100 * float(cost) / abs(pnl):.0f}% do prejuízo "
                f"(H7/H18: custos consumiram o resultado).")
        else:
            evidence.append(f"custo={float(cost):.2f} abaixo de 50% do prejuízo.")

    if trade.get("data_degraded") is True:
        add("dados", 3,
            "decisão tomada sobre dados degradados/ausentes (H1/H21).")
    elif trade.get("data_degraded") is False:
        evidence.append("dados íntegros no momento da decisão.")

    exit_reason = trade.get("exit_reason")
    price_after = trade.get("price_24_after_exit")
    entry = trade.get("entry_price")
    if exit_reason == "stop_loss" and price_after is not None and entry is not None:
        if float(price_after) > float(entry):
            add("stop_antecipado", 3,
                f"saída por stop_loss, mas o preço 24 candles depois "
                f"({float(price_after):.2f}) recuperou acima da entrada "
                f"({float(entry):.2f}) (H15).")
        else:
            evidence.append("saída por stop_loss sem recuperação posterior.")
    elif exit_reason == "stop_loss":
        add("stop_antecipado", 1,
            "saída por stop_loss; recuperação posterior não informada "
            "(evidência parcial, H15).")

    sig_ret = trade.get("signal_return_24")
    if sig_ret is not None:
        action = trade.get("action", "BUY")
        wrong = (action == "BUY" and float(sig_ret) < 0) or (
            action == "SELL" and float(sig_ret) > 0)
        if wrong:
            add("sinal_errado", 2,
                f"retorno 24 candles após o sinal: {float(sig_ret):+.2%} "
                f"contra a ação {action} (H6/H9).")
        else:
            evidence.append(
                f"sinal correto a 24 candles ({float(sig_ret):+.2%}); "
                f"a perda veio de outro fator.")

    if trade.get("regime") == "lateral" and trade.get("action", "BUY") == "BUY":
        add("regime_inadequado", 2,
            "estratégia de tendência (SMA 10/30) operando em regime "
            "lateral — whipsaw provável (H6).")

    atr = trade.get("atr_pct")
    if atr is not None:
        if float(atr) > 0.08:
            add("volatilidade", 2,
                f"ATR/preço={float(atr):.2%} acima do limite de 8% do "
                f"desenho (H13/H15).")
        elif float(atr) > 0.05:
            add("volatilidade", 1,
                f"ATR/preço={float(atr):.2%} elevado (acima de 5%).")

    if not scores:
        return Investigation(
            trade_id=trade["trade_id"],
            primary_cause="desconhecida",
            evidence=evidence + ["nenhum fator com evidência suficiente."],
            confidence="baixa",
            recommendation="Recolher mais evidência (atas, fills, regime, "
            "custos) antes de atribuir causa; não repetir a atribuição.",
            agent_responsible=trade.get("agent"),
        )

    primary = max(scores, key=lambda c: (scores[c], c))
    total = sum(scores.values())
    confidence = "alta" if scores[primary] >= 3 and total >= 4 else (
        "media" if scores[primary] >= 2 else "baixa")
    contributors = [c for c in contributors if c != primary]
    return Investigation(
        trade_id=trade["trade_id"],
        primary_cause=primary,
        contributing_causes=contributors,
        evidence=evidence,
        confidence=confidence,
        recommendation=_recommendation(primary),
        agent_responsible=trade.get("agent"),
    )


def _recommendation(cause: str) -> str:
    return {
        "custo": "Testar redução de frequência / filtro de custo mínimo por trade em walk-forward (H7/H18).",
        "stop_antecipado": "Testar stop adaptativo (ex.: 1x ATR) vs. fixo de 3% por regime (H15).",
        "sinal_errado": "Rever a regra de entrada; testar filtro de significância (EINSTEIN) antes de operar (H6/H9).",
        "dados": "Corrigir a fonte de dados antes de operar; decisão sobre dados degradados deve ser WAIT (H1/H21).",
        "regime_inadequado": "Desligar a estratégia de tendência em regime lateral (REGIME 29) e validar fora da amostra (H6).",
        "volatilidade": "Rever limites de volatilidade e travões de crise (TEMPEST 28) com o proprietário (H13/H15).",
        "desconhecida": "Ampliar a coleta de evidência; não atribuir causa sem dados.",
        "sem_perda": "Nenhuma investigação necessária.",
    }[cause]


def investigate_many(trades: list[dict]) -> dict:
    """Investiga vários trades e resume a recorrência de causas."""
    if not isinstance(trades, list):
        raise ValueError("trades deve ser uma lista")
    results = [investigate(t) for t in trades]
    counts: dict[str, int] = {}
    for r in results:
        counts[r.primary_cause] = counts.get(r.primary_cause, 0) + 1
    losses = [r for r in results if r.primary_cause != "sem_perda"]
    attributed = [r for r in losses if r.primary_cause != "desconhecida"]
    return {
        "investigations": results,
        "cause_counts": counts,
        "n_trades": len(results),
        "n_losses": len(losses),
        "attribution_rate": (len(attributed) / len(losses)) if losses else 0.0,
    }
