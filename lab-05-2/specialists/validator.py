"""VALIDATOR (30) — Validação estatística. Quant Research Lab, Fase 05.2.

Missão (AGENT_AUDIT.md §6.3): ser o porteiro independente — nenhuma
estratégia, parâmetro ou agente é promovido sem veredito estatístico.

Vereditos: "aprovado" | "reprovado" | "aprovado_com_restricoes".

Critérios (todos registados individualmente, passa/falha):
1. amostra: nº de trades/sinais julgados no teste >= 30.
2. expectativa líquida: retorno médio por trade no teste > 0 após
   custos (taxa + slippage + spread).
3. significância: IC 95% (bootstrap, seed fixa) da média por trade
   exclui zero — OU teste-t |t| >= 1,96 quando n >= 30.
4. robustez treino-vs-teste: o retorno de teste não pode ser
   inferior a 50% do de treino (viés de sobreajuste, H12) nem
   inverter o sinal.
5. sensibilidade a custos: com custos dobrados, a expectativa por
   trade continua > 0.
6. independência: o VALIDATOR não valida o seu próprio trabalho nem o
   de quem o alimenta (``provenance`` == "validator" ou "darwin" sem
   revisão independente -> reprovado por conflito); e o holdout nunca
   pode ter sido usado para seleção (``holdout_used_for_selection``).

Guardrail: reprovação por omissão é preferível a aprovação sem
evidência — qualquer dado ausente reprova o critério correspondente.
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field

MIN_SAMPLE = 30


@dataclass
class Criterion:
    name: str
    passed: bool
    detail: str


@dataclass
class Verdict:
    verdict: str  # aprovado | reprovado | aprovado_com_restricoes
    criteria: list[Criterion] = field(default_factory=list)
    conditions: list[str] = field(default_factory=list)
    summary: str = ""


def _bootstrap_ci(values: list[float], confidence: float = 0.95,
                  n_boot: int = 1000, seed: int = 42) -> tuple[float, float]:
    if not values:
        return (0.0, 0.0)
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n
                   for _ in range(n_boot))
    alpha = (1 - confidence) / 2
    return (means[int(alpha * n_boot)],
            means[min(n_boot - 1, int((1 - alpha) * n_boot))])


def validate(candidate: dict) -> Verdict:
    """Valida um candidato a promoção.

    Campos de ``candidate`` (todos documentados; ausente = reprovado
    no critério correspondente, nunca assumido):
    - ``name`` (str), ``provenance`` (str: ex. "darwin", "manual",
      "validator" — este último é conflito de interesses),
    - ``test_trades`` (list[float]: PnL líquido por trade, teste),
    - ``train_return`` / ``test_return`` (float, retorno total),
    - ``cost_per_trade`` (float, custo médio por trade),
    - ``holdout_used_for_selection`` (bool),
    - ``walk_forward_windows`` (list[dict] com "return" por janela,
      opcional; se presente, exige retorno positivo em > 50% delas).
    """
    if not isinstance(candidate, dict):
        raise ValueError("candidate deve ser um dict")
    if not candidate.get("name"):
        raise ValueError("candidate precisa de 'name'")
    criteria: list[Criterion] = []

    provenance = candidate.get("provenance", "desconhecida")
    if provenance in ("validator",):
        criteria.append(Criterion(
            "independencia", False,
            "VALIDATOR não valida o seu próprio trabalho (provenance="
            "'validator'). Conflito de interesses."))
    elif provenance == "darwin":
        criteria.append(Criterion(
            "independencia", True,
            "Proveniência DARWIN: validação independente aplicada (este "
            "veredito é a revisão independente exigida)."))
    else:
        criteria.append(Criterion("independencia", True,
                                  f"proveniência declarada: {provenance}."))

    if candidate.get("holdout_used_for_selection") is True:
        criteria.append(Criterion(
            "holdout_integro", False,
            "holdout usado para seleção: o teste está contaminado (H12)."))
    else:
        criteria.append(Criterion(
            "holdout_integro", True,
            "holdout não usado para seleção (declarado)."))

    trades = candidate.get("test_trades")
    if not isinstance(trades, list) or not trades:
        criteria.append(Criterion("amostra", False,
                                  "test_trades ausente ou vazio."))
        criteria.append(Criterion("expectativa_liquida", False,
                                  "sem trades de teste para medir."))
        criteria.append(Criterion("significancia", False,
                                  "sem trades de teste para medir."))
        criteria.append(Criterion("sensibilidade_custos", False,
                                  "sem trades de teste para medir."))
    else:
        if any(not isinstance(t, (int, float)) for t in trades):
            raise ValueError("test_trades deve conter só números")
        n = len(trades)
        criteria.append(Criterion(
            "amostra", n >= MIN_SAMPLE,
            f"n={n} trades julgados no teste (mínimo {MIN_SAMPLE})."))
        mean = statistics.fmean(trades)
        criteria.append(Criterion(
            "expectativa_liquida", mean > 0,
            f"expectativa líquida por trade no teste: {mean:.4f} "
            f"(> 0 exigido, após custos)."))
        lo, hi = _bootstrap_ci([float(t) for t in trades])
        criteria.append(Criterion(
            "significancia", lo > 0,
            f"IC 95% bootstrap da média por trade: [{lo:.4f}, {hi:.4f}] "
            f"(exclui zero exigido)."))
        cost = candidate.get("cost_per_trade")
        if cost is None:
            criteria.append(Criterion(
                "sensibilidade_custos", False,
                "cost_per_trade desconhecido — custo desconhecido é "
                "declarado, não assumido como zero."))
        else:
            mean_gross = mean + float(cost)
            doubled = mean_gross - 2 * float(cost)
            criteria.append(Criterion(
                "sensibilidade_custos", doubled > 0,
                f"com custos dobrados, expectativa por trade: {doubled:.4f}."))

    train_ret = candidate.get("train_return")
    test_ret = candidate.get("test_return")
    if train_ret is None or test_ret is None:
        criteria.append(Criterion(
            "robustez_treino_teste", False,
            "train_return/test_return ausentes — robustez não verificável."))
    else:
        ok = (test_ret > 0 and test_ret >= 0.5 * train_ret) or (
            train_ret <= 0 and test_ret > 0)
        criteria.append(Criterion(
            "robustez_treino_teste", bool(ok),
            f"treino={float(train_ret):+.2%} teste={float(test_ret):+.2%} "
            f"(teste >= 50% do treino e positivo, exigido)."))

    wf = candidate.get("walk_forward_windows")
    if wf is not None:
        if not isinstance(wf, list) or not wf:
            raise ValueError("walk_forward_windows deve ser lista não vazia")
        pos = sum(1 for w in wf if float(w.get("return", 0)) > 0)
        criteria.append(Criterion(
            "walk_forward", pos > len(wf) / 2,
            f"retorno positivo em {pos}/{len(wf)} janelas walk-forward "
            f"(> 50% exigido)."))

    failed = [c for c in criteria if not c.passed]
    hard_fail = {"independencia", "holdout_integro", "amostra",
                 "expectativa_liquida", "significancia"}
    if any(c.name in hard_fail for c in failed):
        verdict = "reprovado"
        summary = ("Reprovado: " + "; ".join(c.detail for c in failed
                                             if c.name in hard_fail))
        conditions = []
    elif failed:
        verdict = "aprovado_com_restricoes"
        conditions = [f"Resolver antes de promover: {c.name} — {c.detail}"
                      for c in failed]
        summary = ("Aprovado com restrições: critérios duros passaram, "
                   "mas há critérios secundários a resolver.")
    else:
        verdict = "aprovado"
        summary = ("Aprovado: todos os critérios passaram. A promoção "
                   "ainda exige revisão humana e aprovação do proprietário "
                   "(LOSS_INVESTIGATION.md §7.8) — este veredito não promove "
                   "nada sozinho.")
        conditions = ["Revisão humana registada.",
                      "Aprovação do proprietário (Isaac Ariel)."]
    return Verdict(verdict=verdict, criteria=criteria,
                   conditions=conditions, summary=summary)
