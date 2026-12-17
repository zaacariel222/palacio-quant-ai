"""Painel executivo (Fase 24-M, proposta em desenvolvimento). Cada número leva a ORIGEM:

- real          lido da produção (com o instante da leitura);
- estimado      cálculo sobre dado real (ex.: custo mensal projetado);
- simulado      resultado de pesquisa/simulação (nunca apresentado como operação real);
- indisponivel  não há dado; mostra-se "—", nunca um número inventado.

`montar` só organiza dados recebidos; `html` gera uma página estática para avaliar o layout sem mexer no site.
"""
from __future__ import annotations

import html as _h
from datetime import datetime

ORIGENS = ("real", "estimado", "simulado", "indisponivel")
IA_AGENTES = {"ORACLE", "PULSE", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS"}
CORES = {"real": "#1f9d55", "estimado": "#b7791f", "simulado": "#6b46c1", "indisponivel": "#718096"}


def valor(v, origem: str, fonte: str = "", em: str | None = None) -> dict:
    if origem not in ORIGENS:
        raise ValueError(f"origem inválida: {origem}")
    if v is None:
        origem = "indisponivel"
    return {"valor": v, "origem": origem, "fonte": fonte, "em": em}


def _status(a: dict | None, erros_recentes: int, agora: datetime) -> str:
    if not a or not a.get("ultima_atividade"):
        return "sem registro"
    idade_h = (agora - datetime.fromisoformat(a["ultima_atividade"])).total_seconds() / 3600
    if idade_h > 2:
        return "parado"
    return "com falhas" if erros_recentes else "funcionando"


def montar(snapshot: dict, avaliacao_agentes: dict[str, dict], chamadas_ia: dict[str, dict],
           experimentos: dict, agora: datetime) -> dict:
    em = snapshot.get("coletado_em")
    agentes = []
    for nome, av in avaliacao_agentes.items():
        a = snapshot.get("agentes", {}).get(nome)
        erros = snapshot.get("erros_desde_16_12", {}).get(nome, 0)
        ia = chamadas_ia.get(nome)
        agentes.append({
            "agente": nome,
            "estado": valor(_status(a, erros, agora) if a else None, "real", "agent_state", em),
            "ultima_atividade": valor(a.get("ultima_atividade") if a else None, "real", "agent_state", em),
            "memoria_entradas": valor(snapshot.get("memoria", {}).get(nome), "real", "memory", em),
            "erros_desde_16_12": valor(erros, "real", "audit/agent_error", em),
            "tokens": valor(ia["tokens"] if ia else (0 if nome not in IA_AGENTES else None), "real",
                            "ai_calls" if nome in IA_AGENTES else "agente de cálculo: não usa IA", em),
            "custo_usd": valor(ia["custo_usd"] if ia else (0 if nome not in IA_AGENTES else None), "real",
                               "ai_calls" if nome in IA_AGENTES else "agente de cálculo: não usa IA", em),
            "avaliacao": valor(av.get("veredito"), "simulado", "ablação e registro histórico (24-M)"),
        })
    custo_total = sum(c["custo_usd"] for c in chamadas_ia.values())
    return {
        "gerado_em": agora.isoformat(timespec="seconds"),
        "agentes": agentes,
        "custos": {"ia_acumulado_usd": valor(round(custo_total, 4), "real", "ai_calls", em),
                   "ia_mensal_projetado_usd": valor(experimentos.get("ia_mensal_projetado_usd"), "estimado",
                                                    "média diária desde 16/12 × 30"),
                   "infra_mensal_brl": valor(experimentos.get("infra_mensal_brl"), "estimado", "CUSTOS.md")},
        "infraestrutura": {"conteineres": valor(len(snapshot.get("conteineres", [])), "real", "docker ps", em),
                           "fora_do_ar": valor([c["nome"] for c in snapshot.get("conteineres", [])
                                                if not c["estado"].startswith("Up")], "real", "docker ps", em),
                           "disco": valor(snapshot.get("disco", {}).get("uso"), "real", "df", em),
                           "carga": valor(snapshot.get("carga"), "real", "/proc/loadavg", em),
                           "supervisao_problemas": valor(snapshot.get("supervisao", {}).get("problemas"), "real",
                                                         "supervisão 24-K", em)},
        "divergencias": valor(experimentos.get("divergencias"), "real", "atas de reunião", em),
        "mega_brain": valor(experimentos.get("mega_brain"), "simulado", "comparar_abcd.py (exploratório)"),
        "experimentos": valor(experimentos.get("resumo"), "simulado", "RESULTADO_*.json"),
    }


def _celula(v: dict) -> str:
    x = v.get("valor")
    texto = "—" if x is None else (", ".join(map(str, x)) if isinstance(x, list) else str(x))
    cor = CORES[v["origem"]]
    return (f'<td>{_h.escape(texto or "nenhum")} <span class="o" style="background:{cor}" '
            f'title="{_h.escape(v.get("fonte") or "")}">{v["origem"].upper()}</span></td>')


def html(p: dict) -> str:
    linhas = "".join(
        "<tr><th>" + _h.escape(a["agente"]) + "</th>" + "".join(_celula(a[k]) for k in (
            "estado", "ultima_atividade", "memoria_entradas", "erros_desde_16_12", "tokens", "custo_usd", "avaliacao"))
        + "</tr>" for a in p["agentes"])
    blocos = ""
    for titulo, sec in (("Custos", p["custos"]), ("Infraestrutura", p["infraestrutura"])):
        blocos += f"<h2>{titulo}</h2><table>" + "".join(
            f"<tr><th>{_h.escape(k)}</th>{_celula(v)}</tr>" for k, v in sec.items()) + "</table>"
    for titulo, chave in (("Divergências entre agentes", "divergencias"), ("Mega Brain (simulação)", "mega_brain"),
                          ("Experimentos", "experimentos")):
        v = p[chave]
        corpo = v["valor"]
        conteudo = ("—" if corpo is None else "<ul>" + "".join(
            f"<li><b>{_h.escape(str(k))}</b>: {_h.escape(str(x))}</li>" for k, x in corpo.items()) + "</ul>"
            if isinstance(corpo, dict) else _h.escape(str(corpo)))
        blocos += (f'<h2>{titulo} <span class="o" style="background:{CORES[v["origem"]]}">{v["origem"].upper()}'
                   f"</span></h2>{conteudo}")
    legenda = " ".join(f'<span class="o" style="background:{c}">{o.upper()}</span>' for o, c in CORES.items())
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Painel executivo — proposta 24-M</title>
<style>body{{font-family:system-ui,sans-serif;margin:24px;color:#1a202c}}table{{border-collapse:collapse;width:100%;font-size:13px}}
td,th{{border-bottom:1px solid #e2e8f0;padding:6px;text-align:left;vertical-align:top}}.o{{color:#fff;border-radius:4px;padding:1px 5px;font-size:10px;margin-left:4px}}
.aviso{{background:#fffaf0;border:1px solid #f6ad55;padding:8px;margin:8px 0}}</style></head><body>
<h1>Palácio — painel executivo (proposta de desenvolvimento)</h1>
<p class="aviso">Ambiente de desenvolvimento. Dados de produção lidos em {_h.escape(str(p["agentes"][0]["estado"]["em"]))}; nada aqui altera a produção.
Resultados de simulação NÃO são operações reais. Legenda: {legenda}</p>
<h2>Os 24 agentes</h2><table><tr><th>Agente</th><th>Estado</th><th>Última atividade</th><th>Memória</th><th>Erros (16/12+)</th>
<th>Tokens</th><th>Custo US$</th><th>Avaliação 24-M</th></tr>{linhas}</table>{blocos}
<p>Gerado em {_h.escape(p["gerado_em"])}.</p></body></html>"""
