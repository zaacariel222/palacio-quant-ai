"""Gera docs/fase-24v/FICHAS_AGENTES.md a partir dos critérios fixados e das medições. Uso: python gerar_fichas.py"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))

from palacio.agents.registry import AI_AGENTS, intelligence  # noqa: E402
from palacio.coletivo.fichas import FICHAS, avaliar  # noqa: E402

AQUI = Path(__file__).resolve().parent
NOME = {"atende": "atende", "nao_atende": "**NÃO atende**", "insuficiente": "poucos casos", "nao_verificado": "não verificado"}


def gerar() -> str:
    med = json.loads((AQUI / "MEDICOES.json").read_text(encoding="utf-8"))
    dia = json.loads((AQUI / "DIARIO_E_NIVEIS.json").read_text(encoding="utf-8"))
    codigo = {**med["validacao"]["medidas"], **med["propriedades"]["medidas"]}
    linhas, resumo = [], {}
    for ag, f in FICHAS.items():
        medidas = med["ia_24t"][ag]["medidas"] if ag in AI_AGENTS else codigo
        res = avaliar(ag, medidas)
        sits = [r["situacao"] for r in res]
        resumo[ag] = "falha" if "nao_atende" in sits else "atende" if set(sits) == {"atende"} else "incompleto"
        linhas += [f"## {ag}", f"*{'IA' if ag in AI_AGENTS else 'código'} · {intelligence(ag)}*", "",
                   f"- **Precisa dominar:** {f.dominar}.", f"- **Deve dizer que não sabe quando:** {f.nao_sabe}.", f"- **Como melhorar:** {f.melhorar}.", "",
                   "| Critério (fixado antes) | Exigido | Medido | Casos | Situação |", "|---|---|---|---|---|"]
        linhas += [f"| {r['criterio']} | {r['exigido']} | {'—' if r['valor'] is None else format(r['valor'], 'g')} | {r['casos']} | {NOME[r['situacao']]} |" for r in res]
        if ag in AI_AGENTS:
            d, h = med["ia_24t"][ag]["acerto_geral_por_dimensao_24t"], dia["diario_24t"][ag]
            fracos = ", ".join(f"{k} {a}/{n}" for k, (a, n) in d.items() if a < n * 0.9)
            linhas += ["", f"- **Demonstrado (24-T, problemas gerais, não os da função):** {sum(a for a, _ in d.values())}/{sum(n for _, n in d.values())}.",
                       f"- **Ainda erra:** {fracos or 'nenhuma dimensão abaixo de 90%'}.",
                       f"- **Reincidências:** {', '.join(f'{k} ({n})' for k, n in h['reincidentes'].items())}. Lições: {h['licoes_em_hipotese']} em hipótese, 0 validadas."]
        linhas += ["", "- **Como comprovar evolução:** o mesmo critério em casos inéditos, sem piorar os demais.", ""]
    grupos = {k: ", ".join(a for a, v in resumo.items() if v == k) for k in ("falha", "atende", "incompleto")}
    cab = ["# Fichas dos 24 agentes (24-V)", "",
           "Critérios gravados no commit `acc6eab`, **antes** das medições. Histórico já examinado: resultado exploratório. "
           "Os rótulos de mercado são regras sobre o passado e, em alguns casos (LEVELS), quase repetem a regra do próprio agente.", "",
           f"- **Falham em algum critério:** {grupos['falha']}.", f"- **Atendem aos critérios medidos:** {grupos['atende']}.",
           f"- **Sem prova suficiente:** {grupos['incompleto']}.", ""]
    return "\n".join(cab + linhas)


if __name__ == "__main__":
    saida = RAIZ / "docs" / "fase-24v" / "FICHAS_AGENTES.md"
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(gerar(), encoding="utf-8", newline="\n")
    print("\n".join(gerar().splitlines()[:9]))
