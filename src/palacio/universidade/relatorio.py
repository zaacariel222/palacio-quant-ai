"""Relatório por agente: quais AGREGAM valor e quais só consomem recursos. Veredito por regra pré-declarada; nada é inventado.
 AGREGA (evidência): contribuição marginal líquida e bruta > 0 E IC95% (laboratório) exclui 0 positivo.
 INDÍCIO EXPLORATÓRIO: marginal líquida e bruta > 0, mas sem IC (ou IC inclui 0). NÃO é mérito.
 NÃO AGREGA: marginal medida <= 0 (consome só CPU, sem benefício medido).
 CONSOME RECURSO (IA paga): agente de IA; custo por agente NÃO VERIFICADO; contribuição marginal não medida.
 SEM EVIDÊNCIA DISPONÍVEL: sem sinal histórico (dados/risco/execução, estatísticos sem sinal direcional)."""
import json
from pathlib import Path

from . import marginal as MG
from .avaliacao import avaliar_agente

V_AGREGA = "AGREGA (evidência)"
V_INDICIO = "INDÍCIO EXPLORATÓRIO (sem confiança estatística)"
V_NAO = "NÃO AGREGA (marginal <= 0)"
V_IA = "CONSOME RECURSO (IA paga) - VALOR NÃO DEMONSTRADO"
V_SEM = "SEM EVIDÊNCIA DISPONÍVEL"
VEREDITOS = (V_AGREGA, V_INDICIO, V_NAO, V_IA, V_SEM)
CAMINHO_TEMPO = Path(__file__).resolve().parents[3] / "docs/homologacao/dados/tempo_agentes.json"


def _veredito(ag, m, lab):
    if m["situacao"] == "medida":
        liq, brt = m["liquida_pp"], m["bruta_pp"]
        if lab is not None and lab.get("exclui_zero") and lab["media_diaria_pp"] > 0 and liq > 0 and brt > 0:
            return V_AGREGA
        return V_INDICIO if (liq > 0 and brt > 0) else V_NAO
    return V_IA if ag.tipo == "ia" else V_SEM


def consolidar(catalogo: dict, lab: dict | None = None, aprendizado: dict | None = None, redundancia: dict | None = None) -> dict:
    marg = MG.contribuicao_real_armazenada(catalogo)
    tempo = json.loads(CAMINHO_TEMPO.read_text("utf-8")).get("ms_por_agente_trabalho_medio", {}) if CAMINHO_TEMPO.exists() else {}
    out = {}
    for nome, ag in catalogo.items():
        av = avaliar_agente(ag)
        l = (lab or {}).get(nome)
        v = _veredito(ag, marg[nome], l)
        out[nome] = {"numero": ag.numero, "tipo": ag.tipo, "especialidade": ag.especialidade, "nao_sabe_quando": ag.nao_sabe_quando,
                     "eixos": {e: x["classe"] for e, x in av["eixos"].items()}, "resumo_eixos": av["resumo"], "marginal": marg[nome], "laboratorio": l,
                     "custo_cpu_ms_por_ciclo": tempo.get(nome), "custo_ia_por_agente": "NÃO VERIFICADO" if ag.tipo == "ia" else "zero (código)",
                     "aprendizado": (aprendizado or {}).get(nome), "redundancia": (redundancia or {}).get(nome), "veredito": v}
    return {"agentes": out, "regras": __doc__}


def renderizar_markdown(rel: dict) -> str:
    L = ["| # | Agente | Tipo | Veredito | Marginal líquida (pp) | CPU ms/ciclo | Custo IA |", "|---|---|---|---|---|---|---|"]
    for n, r in sorted(rel["agentes"].items(), key=lambda kv: kv[1]["numero"]):
        m = r["marginal"]
        liq = f"{m['liquida_pp']:+.2f}" if m["situacao"] == "medida" else "sem evidência"
        cpu = "n/d" if r["custo_cpu_ms_por_ciclo"] is None else r["custo_cpu_ms_por_ciclo"]
        L.append(f"| {r['numero']} | {n} | {r['tipo']} | {r['veredito']} | {liq} | {cpu} | {r['custo_ia_por_agente']} |")
    return "\n".join(L)
