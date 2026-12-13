"""Carrega os 24 agentes e aplica permissões por ferramenta."""
from pathlib import Path

import yaml
from pydantic import Field

from palacio.schemas import Frozen


class AgentConfig(Frozen):
    number: int = Field(ge=1, le=24)
    codename: str
    department: str
    role: str
    model: str
    tools: frozenset[str]
    system_prompt: str

    def require(self, tool: str) -> None:
        if tool not in self.tools:
            raise PermissionError(f"{self.codename} não tem permissão para '{tool}'")


def load_agents(config_dir: str | Path) -> dict[str, AgentConfig]:
    """Lê config/agents/*.yaml e antepõe as regras universais a cada prompt."""
    config_dir = Path(config_dir)
    rules = (config_dir / "universal_rules.md").read_text("utf-8")
    agents: dict[str, AgentConfig] = {}
    for path in sorted((config_dir / "agents").glob("*.yaml")):
        data = yaml.safe_load(path.read_text("utf-8"))
        data["system_prompt"] = f"{rules}\n{data['system_prompt']}"
        agent = AgentConfig.model_validate(data)
        if agent.codename in agents:
            raise ValueError(f"agente duplicado: {agent.codename}")
        agents[agent.codename] = agent
    return agents
