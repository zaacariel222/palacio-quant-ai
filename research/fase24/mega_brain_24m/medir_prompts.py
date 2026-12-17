"""Fase 24-M: tokens das instruções ANTES (produção) e DEPOIS (experimental) + auditoria estrutural dos 24 prompts.

    python medir_prompts.py AI_CALLS.json SAIDA.json
Sem chamada de IA. Estimativa de tokens = a do gateway (len // 3 + 1). Os 18 agentes que não usam modelo também têm
prompt no YAML (papel e ferramentas), mas ele nunca é enviado a um modelo: é só documentação.
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
from palacio.agents.registry import AI_AGENTS, load_agents  # noqa: E402
from palacio.mega_brain import prompts_v2 as V2  # noqa: E402

ELEMENTOS = {"identidade": ("você é",), "responsabilidades": ("responsabilidade", "missão"),
             "limites": ("limite", "restrição", "nunca", "não "), "fontes autorizadas": ("fonte",),
             "critérios": ("critério",), "formato estruturado": ("json", "formato"),
             "evidências": ("evidên",), "contestação": ("contest", "objeç", "discord"),
             "abstenção": ("abst",), "dados insuficientes": ("insuficien", "sem dados", "indispon")}


def main(chamadas_p: Path, saida: Path):
    agentes = load_agents(RAIZ / "config")
    chamadas = json.loads(chamadas_p.read_bytes().decode("utf-8"))
    por_agente = {}
    for nome, a in agentes.items():
        txt = a.system_prompt.lower()
        presentes = [k for k, termos in ELEMENTOS.items() if any(t in txt for t in termos)]
        por_agente[nome] = {"usa_modelo": nome in AI_AGENTS, "tokens_prompt_atual": V2.tokens(a.system_prompt),
                            "elementos_presentes": presentes,
                            "elementos_ausentes": [k for k in ELEMENTOS if k not in presentes], "ferramentas": sorted(a.tools)}
    antes_depois = {}
    for nome in AI_AGENTS:
        cs = [c for c in chamadas if c["agent"] == nome and c["status"] == "ok"]
        med = sum(int(c["tokens"]) for c in cs) / len(cs) if cs else None
        novo = V2.tokens(V2.prompt(nome))
        atual = por_agente[nome]["tokens_prompt_atual"]
        novo_txt = V2.prompt(nome).lower()
        antes_depois[nome] = {"tokens_prompt_atual": atual, "tokens_prompt_v2": novo, "delta_por_chamada": novo - atual,
                              "media_tokens_por_chamada_observada": round(med) if med else None,
                              "variacao_pct_da_chamada": round((novo - atual) / med * 100, 1) if med else None,
                              "elementos_v2": [k for k, termos in ELEMENTOS.items() if any(t in novo_txt for t in termos)]}
    saida.write_text(json.dumps({"agentes": por_agente, "antes_depois": antes_depois, "elementos_exigidos": list(ELEMENTOS)},
                                ensure_ascii=False, indent=1), encoding="utf-8")
    for n, v in antes_depois.items():
        print(n, v["tokens_prompt_atual"], "->", v["tokens_prompt_v2"], v["variacao_pct_da_chamada"], "% da chamada;", len(v["elementos_v2"]), "/10 elementos")
    print({n: len(v["elementos_ausentes"]) for n, v in por_agente.items()})


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
