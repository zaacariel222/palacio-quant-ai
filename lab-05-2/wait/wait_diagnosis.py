"""Diagnóstico de WAIT — Quant Research Lab, Fase 05.2 (P03).

Base: LOSS_INVESTIGATION.md §6.7 e H13 — WAIT é decisão legítima
quando protege o capital; deixa de ser válido quando é causado por
falha de dados, por limites demasiado conservadores ou quando é
sistemático e indefinido. A distinção exige tabular os motivos de
WAIT — é o que este módulo faz, caso a caso.

Motivos (9, por ordem de prioridade de diagnóstico — a primeira
condição verdadeira na ordem abaixo vence; a ordem está documentada
porque duas causas podem coexistir):
1. "falha_conexao" — sem conexão com a fonte de dados/execução.
2. "dados_insuficientes" — candles/cotação ausentes, atrasados ou
   degradados; ou contexto ausente quando exigido.
3. "bloqueio_legitimo_risco" — veto do motor de risco (exposição,
   drawdown, cooldown, limite de volatilidade): proteção legítima.
4. "volatilidade_excessiva" — volatilidade acima do limite, sem que
   o veto de risco tenha sido o registo primário.
5. "custos_elevados" — custo estimado da operação >= retorno esperado.
6. "divergencia_agentes" — agentes favoráveis e contrários empatados
   ou contraditórios, sem regra de desempate.
7. "baixa_confianca" — confiança da decisão abaixo do limiar.
8. "vetos_redundantes" — vários vetos independentes sobre o mesmo
   facto (ex.: 3 agentes vetam pela mesma SMA100).
9. "ausencia_oportunidade" — nenhum sinal: mercado sem oportunidade
   segundo os critérios — WAIT legítimo por ausência de edge.

``legitimate`` é True quando o WAIT protege o capital (bloqueio de
risco, ausência de oportunidade, custos, volatilidade) e False quando
indica falha operacional a corrigir (conexão, dados).
"""
from __future__ import annotations

from dataclasses import dataclass, field

REASONS = (
    "falha_conexao",
    "dados_insuficientes",
    "bloqueio_legitimo_risco",
    "volatilidade_excessiva",
    "custos_elevados",
    "divergencia_agentes",
    "baixa_confianca",
    "vetos_redundantes",
    "ausencia_oportunidade",
)

# Ordem de prioridade do diagnóstico (ver docstring do módulo).
_PRIORITY = list(REASONS)


@dataclass
class WaitRecord:
    """Um WAIT observado (ou simulado) a diagnosticar.

    Campos booleanos/numéricos; ausente (None) = "não informado" e
    NÃO conta como evidência a favor do motivo correspondente.
    """
    decision_id: str
    connection_ok: bool | None = None
    data_complete: bool | None = None
    data_age_seconds: float | None = None
    max_data_age_seconds: float = 60.0
    risk_blocked: bool = False
    risk_reasons: list[str] = field(default_factory=list)
    volatility_pct: float | None = None
    max_volatility_pct: float = 0.08
    expected_return_pct: float | None = None
    estimated_cost_pct: float | None = None
    agents_for: int = 0
    agents_against: int = 0
    confidence: float | None = None
    min_confidence: float = 0.5
    vetoes: list[str] = field(default_factory=list)
    opportunity_present: bool | None = None


@dataclass
class WaitDiagnosis:
    decision_id: str
    reason: str
    legitimate: bool
    evidence: list[str] = field(default_factory=list)
    suggested_action: str = ""
    all_matching_reasons: list[str] = field(default_factory=list)


def diagnose(record: WaitRecord) -> WaitDiagnosis:
    """Classifica o motivo de um WAIT."""
    if not isinstance(record, WaitRecord):
        raise ValueError("record deve ser um WaitRecord")
    if not record.decision_id:
        raise ValueError("decision_id obrigatório")
    if record.max_data_age_seconds <= 0:
        raise ValueError("max_data_age_seconds deve ser > 0")
    if record.confidence is not None and not 0.0 <= record.confidence <= 1.0:
        raise ValueError("confidence deve estar entre 0 e 1")

    matches: dict[str, str] = {}
    if record.connection_ok is False:
        matches["falha_conexao"] = "connection_ok=False: sem conexão com a fonte de dados/execução."
    stale = (record.data_age_seconds is not None
             and record.data_age_seconds > record.max_data_age_seconds)
    if record.data_complete is False or stale:
        detail = []
        if record.data_complete is False:
            detail.append("dados incompletos")
        if stale:
            detail.append(
                f"idade dos dados {record.data_age_seconds:.0f}s > "
                f"{record.max_data_age_seconds:.0f}s")
        matches["dados_insuficientes"] = "; ".join(detail) + " (H1/H21)."
    if record.risk_blocked:
        why = ", ".join(record.risk_reasons) if record.risk_reasons else "veto do motor de risco"
        matches["bloqueio_legitimo_risco"] = f"veto de risco: {why} (H13)."
    if (record.volatility_pct is not None
            and record.volatility_pct > record.max_volatility_pct):
        matches["volatilidade_excessiva"] = (
            f"volatilidade {record.volatility_pct:.2%} > limite "
            f"{record.max_volatility_pct:.0%}.")
    if (record.expected_return_pct is not None
            and record.estimated_cost_pct is not None
            and record.estimated_cost_pct >= record.expected_return_pct):
        matches["custos_elevados"] = (
            f"custo estimado {record.estimated_cost_pct:.2%} >= retorno "
            f"esperado {record.expected_return_pct:.2%} (H7/H18).")
    if record.agents_for > 0 and record.agents_against > 0 \
            and abs(record.agents_for - record.agents_against) <= 1:
        matches["divergencia_agentes"] = (
            f"{record.agents_for} agentes favoráveis vs. "
            f"{record.agents_against} contrários, sem desempate (H24/§6.4).")
    if (record.confidence is not None
            and record.confidence < record.min_confidence):
        matches["baixa_confianca"] = (
            f"confiança {record.confidence:.2f} < limiar "
            f"{record.min_confidence:.2f}.")
    if len(record.vetoes) >= 3 and len(set(record.vetoes)) < len(record.vetoes):
        matches["vetos_redundantes"] = (
            f"{len(record.vetoes)} vetos, dos quais repetidos: "
            f"{sorted(set(v for v in record.vetoes if record.vetoes.count(v) > 1))} "
            f"(H4/H20: o mesmo facto contado várias vezes).")
    if record.opportunity_present is False:
        matches["ausencia_oportunidade"] = (
            "nenhum sinal segundo os critérios — ausência de oportunidade.")

    if not matches:
        reason = "ausencia_oportunidade"
        evidence = ["nenhum motivo de falha registado; WAIT por ausência "
                    "de sinal segundo os critérios."]
        all_matching = ["ausencia_oportunidade"]
    else:
        reason = next(r for r in _PRIORITY if r in matches)
        evidence = [matches[r] for r in _PRIORITY if r in matches]
        all_matching = [r for r in _PRIORITY if r in matches]

    legitimate = reason not in ("falha_conexao", "dados_insuficientes")
    actions = {
        "falha_conexao": "Corrigir a conexão/fonte antes de operar; registar o incidente.",
        "dados_insuficientes": "Corrigir a fonte de dados; WAIT por falha de dados é falha operacional, não proteção.",
        "bloqueio_legitimo_risco": "WAIT legítimo; rever limites só com o proprietário, nunca por contornar o veto.",
        "volatilidade_excessiva": "WAIT legítimo; avaliar travão de crise (TEMPEST 28) com revisão humana.",
        "custos_elevados": "WAIT legítimo; custos comem o retorno esperado — rever frequência ou filtro de custo.",
        "divergencia_agentes": "Definir regra de desempate pré-registada; medir acerto por agente (JUDGE 32).",
        "baixa_confianca": "Exigir evidência adicional antes de operar; não operar por contagem de votos.",
        "vetos_redundantes": "Fundir vetos sobre o mesmo facto; um facto, um veto (H4/H20).",
        "ausencia_oportunidade": "WAIT legítimo; sem edge medido, não operar é proteger o capital.",
    }
    return WaitDiagnosis(
        decision_id=record.decision_id, reason=reason,
        legitimate=legitimate, evidence=evidence,
        suggested_action=actions[reason], all_matching_reasons=all_matching)


def summarize_diagnoses(diagnoses: list[WaitDiagnosis]) -> dict:
    """Tabula motivos de WAIT por frequência (o teste de H13)."""
    if not isinstance(diagnoses, list):
        raise ValueError("diagnoses deve ser uma lista")
    counts: dict[str, int] = {}
    for d in diagnoses:
        counts[d.reason] = counts.get(d.reason, 0) + 1
    n = len(diagnoses)
    legit = sum(1 for d in diagnoses if d.legitimate)
    return {
        "counts": counts,
        "n": n,
        "legitimate_pct": (100.0 * legit / n) if n else 0.0,
        "operational_failure_pct": (100.0 * (n - legit) / n) if n else 0.0,
        "dominant_reason": max(counts, key=counts.get) if counts else None,
    }
