"""Auditoria de contribuição dos 24 agentes.

Classifica cada agente sem removê-lo da produção.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class AgentClass(Enum):
    ESSENTIAL = "ESSENCIAL"
    COMPLEMENTARY = "COMPLEMENTAR"
    EXPERIMENTAL = "EXPERIMENTAL"
    REDUNDANT = "REDUNDANTE"
    INSUFFICIENT = "SEM EVIDÊNCIA SUFICIENTE"


@dataclass
class AgentAudit:
    name: str
    original_function: str
    actual_function: str
    influences_decision: bool
    classification: AgentClass
    notes: str


# Classificação baseada na auditoria fornecida
# Não remove agentes. Apenas documenta.
AGENT_REGISTRY: list[AgentAudit] = [
    AgentAudit(
        name="TREND",
        original_function="Determinar compras e vendas",
        actual_function="Determina compras e vendas",
        influences_decision=True,
        classification=AgentClass.ESSENTIAL,
        notes="Influencia diretamente decisões.",
    ),
    AgentAudit(
        name="VOLUME",
        original_function="Confirmar volume",
        actual_function="Pode bloquear entradas",
        influences_decision=True,
        classification=AgentClass.ESSENTIAL,
        notes="Pode bloquear entradas.",
    ),
    AgentAudit(
        name="SENTINEL",
        original_function="Monitorar risco",
        actual_function="Pode bloquear entradas",
        influences_decision=True,
        classification=AgentClass.ESSENTIAL,
        notes="Agente de segurança. Não precisa gerar lucro.",
    ),
    AgentAudit(
        name="ORACLE",
        original_function="Processar notícias",
        actual_function="Esgota cota de tokens",
        influences_decision=False,
        classification=AgentClass.EXPERIMENTAL,
        notes="Consome ~4000 tokens/chamada. Processa notícias repetidas.",
    ),
    AgentAudit(
        name="MAGNUS",
        original_function="Orquestrar agentes",
        actual_function="Não conecta ao conselho",
        influences_decision=False,
        classification=AgentClass.EXPERIMENTAL,
        notes="Sistema oficial equivale a caixa quando desconectado.",
    ),
]

# Agentes restantes: SEM EVIDÊNCIA SUFICIENTE até exportação de sinais
for i in range(1, 20):
    AGENT_REGISTRY.append(
        AgentAudit(
            name=f"AGENT_{i:02d}",
            original_function="A documentar",
            actual_function="A documentar",
            influences_decision=False,
            classification=AgentClass.INSUFFICIENT,
            notes="Aguardando exportação de sinais históricos.",
        )
    )


def get_agents_by_class(cls: AgentClass) -> list[AgentAudit]:
    return [a for a in AGENT_REGISTRY if a.classification == cls]


def summary() -> dict:
    return {
        cls.value: len(get_agents_by_class(cls))
        for cls in AgentClass
    }
