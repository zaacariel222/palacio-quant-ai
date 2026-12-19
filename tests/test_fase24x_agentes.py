"""24-X, missão 5: os 24 agentes têm exatamente uma classe, com evidência."""
import json
from pathlib import Path

from palacio.agents.registry import load_agents

RAIZ = Path(__file__).resolve().parents[1]
CLASSES = {"comprovada", "operacional", "redundancia", "desconhecida", "negativa"}


def test_os_24_agentes_estao_classificados():
    r = json.loads((RAIZ / "research/fase24/conclusao_24x/RESULTADO_AGENTES.json").read_text("utf-8"))
    c = r["classificacao"]
    assert set(c) == set(load_agents(RAIZ / "config")) and len(c) == 24
    assert all(v["classe"] in CLASSES and v["evidencia"] for v in c.values())
    # classe e medição não podem se contradizer: "comprovada" exige efeito favorável (retirar piora o resultado)
    for nome, v in c.items():
        if v["classe"] == "comprovada":
            assert r["longo"]["sem"][nome]["delta_retorno_pp_ao_retirar"] < 0
