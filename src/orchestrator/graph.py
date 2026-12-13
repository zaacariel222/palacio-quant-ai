"""Grafo LangGraph opcional espelhando o ciclo do orquestrador.

O runner sequencial em cycle.py é a implementação de referência (sem
dependências extras). Com `pip install palacio-quant-ai[langgraph]`,
este módulo expõe o mesmo fluxo como StateGraph para visualização e
execução distribuída futura.
"""
from __future__ import annotations

from .cycle import DEPARTMENT_ORDER, Orchestrator


def build_langgraph(orchestrator: Orchestrator):
    try:
        from langgraph.graph import END, StateGraph
    except ImportError as exc:
        raise RuntimeError(
            "LangGraph não instalado. Instale com: pip install 'palacio-quant-ai[langgraph]'"
        ) from exc

    def make_node(agent_id: str):
        def node(state: dict) -> dict:
            context = state["context"]
            report = orchestrator.agents[agent_id].run(context)
            context.reports.append(report)
            return state
        return node

    graph = StateGraph(dict)
    previous = None
    for agent_id in DEPARTMENT_ORDER:
        graph.add_node(agent_id, make_node(agent_id))
        if previous:
            graph.add_edge(previous, agent_id)
        previous = agent_id
    graph.set_entry_point(DEPARTMENT_ORDER[0])
    graph.add_edge(previous, END)
    return graph.compile()
