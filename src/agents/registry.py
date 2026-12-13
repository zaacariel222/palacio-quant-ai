"""Registro e fábrica dos 24 agentes a partir das configurações YAML."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import yaml

from core.agent_base import AgentBase, AgentConfig
from core.events import EventBus
from core.llm import build_llm_client
from core.memory import MemoryStore
from core.schemas import Department

from .implementations import AGENT_CLASSES


def load_agent_configs(config_dir: str | Path = "config/agents") -> list[AgentConfig]:
    models_path = Path(config_dir).parent / "models.yaml"
    model_overrides: dict[str, str] = {}
    if models_path.exists():
        model_overrides = (yaml.safe_load(models_path.read_text(encoding="utf-8")) or {}).get("agents", {})
    configs = []
    for path in sorted(Path(config_dir).glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if data["agent_id"] in model_overrides:
            data["model"] = model_overrides[data["agent_id"]]
        configs.append(
            AgentConfig(
                agent_id=data["agent_id"],
                name=data["name"],
                role=data["role"],
                department=Department(data["department"]),
                system_prompt=data["system_prompt"],
                tools=tuple(data.get("tools", [])),
                permissions=tuple(data.get("permissions", [])),
                model=data.get("model", "simulated"),
                max_evidence_age_minutes=int(data.get("max_evidence_age_minutes", 120)),
                intelligence_type=data.get("intelligence_type", "mathematical"),
                data_status=data.get("data_status", "real"),
            )
        )
    return configs


def build_agents(
    config_dir: str | Path = "config/agents",
    memory: Optional[MemoryStore] = None,
    events: Optional[EventBus] = None,
    gateway=None,
) -> dict[str, AgentBase]:
    from core.llm_providers import LLMGateway

    gateway = gateway or LLMGateway()
    agents: dict[str, AgentBase] = {}
    for cfg in load_agent_configs(config_dir):
        cls = AGENT_CLASSES.get(cfg.agent_id)
        if cls is None:
            raise KeyError(f"Sem implementação para o agente {cfg.agent_id}")
        provider = cfg.model.split(":", 1)[0]
        agents[cfg.agent_id] = cls(cfg, memory=memory, events=events,
                                   llm=build_llm_client(provider), gateway=gateway)
    return agents
