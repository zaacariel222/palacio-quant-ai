"""JUDGE (32) — Avaliação de agentes. Quant Research Lab, Fase 05.2.

Missão (AGENT_AUDIT.md §6.3): pontuar cada agente de forma comparável
e independente, com ablação, e recomendar manter / fundir / suspender /
promover.

Guardrails de independência:
- O JUDGE NÃO julga quem o alimenta: se ``feeds_judge`` for True, o
  agente é excluído com motivo "conflito_de_interesses" — a pontuação
  sai como None e o veredito é "excluido".
- Nenhuma pontuação sem ablação ou sem dados: sem ``ablation`` ou sem
  sinais julgados suficientes, o veredito é "sem_dados".
- Vereditos são RECOMENDAÇÕES, não alterações automáticas. O JUDGE não
  altera permissões, limites, configurações nem o sistema oficial.

Pontuação (0–100, com incerteza): contribuição (mudança de decisão na
ablação, peso 40), fiabilidade (acurácia dos sinais julgados, peso 30),
eficiência (custo por decisão influenciada, peso 15) e parcimónia
(1 − taxa de sem_dados, peso 15). Cada componente é 0–100; a incerteza
é "alta" quando n < 30 (amostra insuficiente — nunca se assume que 30
é automaticamente suficiente; ver lab/collective/scorecard.py).
"""
from __future__ import annotations

from dataclasses import dataclass, field

MIN_SAMPLE = 30


@dataclass
class AgentScore:
    agent: str
    score: float | None
    components: dict = field(default_factory=dict)
    verdict: str = "sem_dados"  # manter | fundir | suspender | promover | excluido | sem_dados
    uncertainty: str = "alta"
    reasons: list[str] = field(default_factory=list)


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def score_agent(record: dict) -> AgentScore:
    """Pontua um agente a partir do seu registro.

    Campos de ``record``:
    - ``agent`` (str, obrigatório).
    - ``feeds_judge`` (bool): True = alimenta o JUDGE -> excluído.
    - ``n_judged`` (int): sinais julgados; ``accuracy`` (float 0..1).
    - ``ablation`` (dict): {"decision_change_rate": float 0..1,
      "return_delta_oos": float} — efeito de retirar o agente.
    - ``cost_per_decision`` (float, USD) e ``cost_reference`` (float):
      custo de referência para normalizar a eficiência.
    - ``missing_rate`` (float 0..1): fração de ciclos sem dados.
    """
    if not isinstance(record, dict) or not record.get("agent"):
        raise ValueError("record precisa de 'agent'")
    agent = record["agent"]
    if record.get("feeds_judge") is True:
        return AgentScore(
            agent=agent, score=None, verdict="excluido",
            uncertainty="alta",
            reasons=["conflito_de_interesses: o agente alimenta o JUDGE; "
                     "o JUDGE não julga quem o alimenta."])

    n = record.get("n_judged", 0)
    if not isinstance(n, int) or n < 0:
        raise ValueError("n_judged deve ser inteiro >= 0")
    ablation = record.get("ablation")
    if ablation is None or n == 0:
        return AgentScore(
            agent=agent, score=None, verdict="sem_dados",
            uncertainty="alta",
            reasons=["sem ablação ou sem sinais julgados: nenhuma "
                     "pontuação sem dados."])

    for key in ("decision_change_rate", "return_delta_oos"):
        if key not in ablation:
            raise ValueError(f"ablation sem {key!r}")
    change = float(ablation["decision_change_rate"])
    delta = float(ablation["return_delta_oos"])
    if not 0.0 <= change <= 1.0:
        raise ValueError("decision_change_rate deve estar entre 0 e 1")
    accuracy = record.get("accuracy")
    if accuracy is None or not 0.0 <= float(accuracy) <= 1.0:
        raise ValueError("accuracy deve estar entre 0 e 1")
    missing = float(record.get("missing_rate", 0.0))
    if not 0.0 <= missing <= 1.0:
        raise ValueError("missing_rate deve estar entre 0 e 1")
    cost = float(record.get("cost_per_decision", 0.0))
    ref = float(record.get("cost_reference", 0.0))
    if cost < 0 or ref < 0:
        raise ValueError("custos devem ser >= 0")

    # Componentes 0..100.
    contribution = 100.0 * _clamp01(change / 0.20)  # 20% de mudança = nota máx
    if delta < 0:
        # Retirar o agente PIORA o resultado -> o agente tem valor:
        # bónus de até +20 na contribuição (limitado a 100).
        contribution = min(100.0, contribution + 20.0 * _clamp01(-delta / 0.05))
    elif delta > 0:
        # Retirar o agente MELHORA o resultado -> penalização.
        contribution = max(0.0, contribution - 30.0 * _clamp01(delta / 0.05))
    reliability = 100.0 * _clamp01((float(accuracy) - 0.5) * 2)  # 50% -> 0
    efficiency = 100.0 if ref == 0 else 100.0 * _clamp01(1 - cost / (2 * ref))
    parsimony = 100.0 * (1.0 - missing)
    score = round(0.40 * contribution + 0.30 * reliability
                  + 0.15 * efficiency + 0.15 * parsimony, 2)
    components = {
        "contribution": round(contribution, 2),
        "reliability": round(reliability, 2),
        "efficiency": round(efficiency, 2),
        "parsimony": round(parsimony, 2),
    }
    reasons: list[str] = []
    if missing > 0.5:
        reasons.append(f"sem_dados em {missing:.0%} dos ciclos (> 50%).")
    if change < 0.03:
        reasons.append(f"ablação muda só {change:.1%} das decisões (< 3%).")
    if delta > 0:
        reasons.append("retirar o agente melhora o retorno fora da amostra.")
    if float(accuracy) < 0.5 and n >= MIN_SAMPLE:
        reasons.append(f"acurácia {float(accuracy):.0%} abaixo de 50% com "
                       f"n={n}.")

    if missing > 0.5:
        verdict = "suspender"
    elif change < 0.03 and score < 40:
        verdict = "fundir"
    elif score >= 70 and delta <= 0 and float(accuracy) >= 0.55:
        verdict = "promover"
    elif score >= 40:
        verdict = "manter"
    else:
        verdict = "suspender"
    uncertainty = "baixa" if n >= MIN_SAMPLE else "alta"
    if n < MIN_SAMPLE:
        reasons.append(f"amostra insuficiente (n={n} < {MIN_SAMPLE}); "
                       "veredito provisório.")
    return AgentScore(agent=agent, score=score, components=components,
                      verdict=verdict, uncertainty=uncertainty,
                      reasons=reasons)


def rank_agents(records: list[dict]) -> dict:
    """Pontua vários agentes e devolve o ranking com incerteza."""
    if not isinstance(records, list) or not records:
        raise ValueError("records deve ser uma lista não vazia")
    scored = [score_agent(r) for r in records]
    ranked = sorted(
        [s for s in scored if s.score is not None],
        key=lambda s: s.score, reverse=True)
    return {
        "ranking": ranked,
        "excluded": [s for s in scored if s.verdict == "excluido"],
        "without_data": [s for s in scored if s.verdict == "sem_dados"],
        "note": "Vereditos são recomendações. Nenhuma alteração "
                "automática ao sistema oficial.",
    }
