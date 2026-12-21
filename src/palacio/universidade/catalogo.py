"""Catálogo dos 24 agentes, lido de config/agentes_avaliacao.json (fonte única já existente; nada é duplicado)."""
import json
from dataclasses import dataclass, field
from pathlib import Path

CAMINHO_CONFIG = Path(__file__).resolve().parents[3] / "config" / "agentes_avaliacao.json"


@dataclass(frozen=True)
class Agente:
    numero: int
    nome: str
    tipo: str                       # "codigo" | "ia"
    tipo_inteligencia: str
    especialidade: str
    nao_sabe_quando: str
    medido: bool
    eixos: dict = field(default_factory=dict)         # eixo -> {classificacao, evidencia, n, ...} (como no config)
    indicadores: dict = field(default_factory=dict)


def carregar_catalogo(caminho=None) -> dict:
    d = json.loads(Path(caminho or CAMINHO_CONFIG).read_text("utf-8"))
    out = {}
    for nome, a in sorted(d["agentes"].items(), key=lambda kv: kv[1]["numero"]):
        out[nome] = Agente(numero=a["numero"], nome=nome, tipo="ia" if a["tipo"] == "IA" else "codigo",
                           tipo_inteligencia=a["tipo_inteligencia"], especialidade=a["especialidade"],
                           nao_sabe_quando=a["deve_dizer_que_nao_sabe_quando"], medido=bool(a["medido_alguma_vez"]),
                           eixos=a["eixos"], indicadores=a.get("indicadores", {}))
    return out
