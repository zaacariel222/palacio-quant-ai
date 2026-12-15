"""Mesmo fluxo do Pipeline, como grafo LangGraph (dependência opcional)."""
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from palacio.orchestrator.pipeline import Pipeline


class CycleState(TypedDict, total=False):
    ctx: Any
    cycle: str
    reports: list
    started: float
    cost_start: float
    decision: Any
    approved: bool | None
    reasons: tuple
    fill: Any
    meeting: dict
    evento: str | None  # Fase 09
    oportunidade: bool  # Fase 23
    tipo_wait: str | None


def build_graph(pipeline: Pipeline):
    graph = StateGraph(CycleState)
    previous = START
    for stage in pipeline.STAGES:
        name = f"stage_{stage}"
        graph.add_node(name, getattr(pipeline, stage))
        graph.add_edge(previous, name)
        previous = name
    graph.add_edge(previous, END)
    return graph.compile()
