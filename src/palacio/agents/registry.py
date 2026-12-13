"""Carrega os 24 agentes e aplica permissões por ferramenta."""
from pathlib import Path

import yaml
from pydantic import Field

from palacio.schemas import Frozen

# chave do YAML -> (identificador do contrato do escritório 3D, nome de exibição)
DEPARTMENTS = {
    "mercado": ("01_inteligencia_de_mercado", "Inteligência de Mercado"),
    "tecnica": ("02_analise_tecnica", "Análise Técnica"),
    "quant": ("03_inteligencia_quantitativa", "Inteligência Quantitativa"),
    "risco": ("04_protecao_patrimonial", "Proteção Patrimonial"),
    "executivo": ("05_conselho_executivo", "Conselho Executivo"),
    "execucao": ("06_execucao_e_auditoria", "Execução e Auditoria"),
}

# Únicos agentes que podem consultar um modelo de IA. Os demais são código.
AI_AGENTS = ("ORACLE", "PULSE", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")
STATISTICAL = ("EINSTEIN", "CHRONOS", "MULTIVERSE", "NEURAL")
RULES = ("LEVIATHAN", "MACRO", "EXECUTOR", "AUDITOR", "SENTINEL")


def intelligence(codename: str) -> str:
    if codename in AI_AGENTS:
        return "llm_interpretation"
    if codename in STATISTICAL:
        return "statistical"
    return "deterministic_rules" if codename in RULES else "mathematical"


class AgentConfig(Frozen):
    number: int = Field(ge=1, le=24)
    codename: str
    department: str
    role: str
    model: str
    tools: frozenset[str]
    system_prompt: str

    @property
    def agent_id(self) -> str:
        return f"{self.number:02d}_{self.codename.lower()}"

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


def find_agent(agents: dict[str, AgentConfig], key: str) -> AgentConfig | None:
    """Aceita "22_magnus", "MAGNUS" ou "22"."""
    wanted = key.strip().lower()
    return next((a for a in agents.values()
                 if wanted in (a.agent_id, a.codename.lower(), str(a.number), f"{a.number:02d}")), None)
