"""Avaliação individual dos agentes (Fase 24-M). Critérios objetivos, sem notas arbitrárias.

Entradas aceitas:
- atas de reunião da produção (lista de relatórios por reunião) -> execuções, sucesso, erros, modo, objeções;
- chamadas de IA (ai_calls) -> tokens, custo, latência por agente;
- registros históricos de pesquisa (registrar_agentes.py) -> precisão, calibração, redundância, latência de cálculo;
- resultado da ablação -> contribuição marginal.
Agente sem dado para um critério recebe None ("não aplicável" ou "indisponível"), nunca um valor inventado.
"""
from __future__ import annotations

import math
import statistics as st
from collections import Counter, defaultdict

AGENTES = ("ATLAS", "ORACLE", "PULSE", "LEVIATHAN", "MACRO", "VISION", "TREND", "VOLUME", "FLOW", "LEVELS",
           "EINSTEIN", "CHRONOS", "MULTIVERSE", "NEURAL", "GUARDIAN", "CAPITAL", "SHIELD", "SENTINEL",
           "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS", "EXECUTOR", "AUDITOR")
IA = ("ORACLE", "PULSE", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")


def de_reunioes(reunioes: list[dict]) -> dict[str, dict]:
    """Execuções, sucesso, erros, modo e objeções por agente, a partir das atas."""
    out = {a: {"execucoes": 0, "ok": 0, "erro": 0, "sem_evento": 0, "modos": Counter(), "sinais": Counter(),
               "com_objecao": 0, "ultima_ok": None} for a in AGENTES}
    for m in reunioes:
        for r in m.get("relatorios") or m.get("reports") or []:
            a = r.get("agent")
            if a not in out:
                continue
            o = out[a]
            o["execucoes"] += 1
            status = r.get("status")
            o["ok" if status == "ok" else "sem_evento" if status == "sem_evento" else "erro"] += 1
            o["modos"][r.get("mode")] += 1
            o["sinais"][r.get("signal")] += 1
            o["com_objecao"] += bool(r.get("objections"))
            if status == "ok":
                o["ultima_ok"] = max(o["ultima_ok"] or "", m.get("at", ""))
    for o in out.values():
        o["taxa_sucesso"] = round(o["ok"] / (o["execucoes"] - o["sem_evento"]), 3) if o["execucoes"] - o["sem_evento"] else None
        o["modos"], o["sinais"] = dict(o["modos"]), dict(o["sinais"])
    return out


def de_chamadas_ia(chamadas: list[dict]) -> dict[str, dict]:
    out = defaultdict(lambda: {"chamadas": 0, "ok": 0, "invalidas": 0, "tokens": 0, "custo_usd": 0.0,
                               "latencias": []})
    for c in chamadas:
        o = out[c["agent"]]
        o["chamadas"] += 1
        o["ok"] += c["status"] == "ok"
        o["invalidas"] += c["status"] == "formato_invalido"
        o["tokens"] += int(c.get("tokens") or 0) or int(c.get("in_tokens") or 0) + int(c.get("out_tokens") or 0)
        o["custo_usd"] += float(c.get("cost_usd") or 0)
        if c.get("latency_ms"):
            o["latencias"].append(float(c["latency_ms"]))
    final = {}
    for a, o in out.items():
        lat = o.pop("latencias")
        final[a] = {**o, "custo_usd": round(o["custo_usd"], 4),
                    "latencia_mediana_ms": round(st.median(lat)) if lat else None,
                    "custo_por_chamada_ok_usd": round(o["custo_usd"] / o["ok"], 5) if o["ok"] else None}
    return final


def precisao(direcoes: list[int], retornos: list[float]) -> dict:
    """Acerto de direção (só onde o agente opinou) contra a taxa base do MESMO conjunto de instantes."""
    pares = [(d, r) for d, r in zip(direcoes, retornos) if d and r is not None]
    if not pares:
        return {"casos": 0, "acerto": None, "taxa_base": None, "vantagem_pp": None}
    acerto = sum((r > 0) == (d > 0) for d, r in pares) / len(pares)
    alta = sum(r > 0 for _, r in pares) / len(pares)
    maioria = sum(d > 0 for d, _ in pares) / len(pares)
    base = alta * maioria + (1 - alta) * (1 - maioria)        # acerto esperado sem informação (mesmas proporções)
    return {"casos": len(pares), "acerto": round(acerto, 4), "taxa_base": round(base, 4),
            "vantagem_pp": round((acerto - base) * 100, 2)}


def brier(probs: list[float | None], ocorreu: list[int | None]) -> dict:
    pares = [(p, o) for p, o in zip(probs, ocorreu) if p is not None and o is not None]
    if not pares:
        return {"casos": 0, "brier": None, "brier_referencia": None}
    b = sum((p - o) ** 2 for p, o in pares) / len(pares)
    freq = sum(o for _, o in pares) / len(pares)
    ref = sum((freq - o) ** 2 for _, o in pares) / len(pares)    # prever sempre a frequência observada
    return {"casos": len(pares), "brier": round(b, 4), "brier_referencia": round(ref, 4),
            "habilidade": round(1 - b / ref, 4) if ref else None}


def redundancia(series: dict[str, list[int]]) -> dict[str, dict[str, float | None]]:
    """Correlação entre as direções de cada par de agentes (−1, 0, +1) nos mesmos instantes."""
    nomes = sorted(series)
    out: dict[str, dict[str, float | None]] = {}
    for a in nomes:
        out[a] = {}
        for b in nomes:
            x, y = series[a], series[b]
            mx, my = st.mean(x), st.mean(y)
            den = math.sqrt(sum((v - mx) ** 2 for v in x) * sum((v - my) ** 2 for v in y))
            out[a][b] = round(sum((i - mx) * (j - my) for i, j in zip(x, y)) / den, 3) if den else None
    return out


def margem_pp(casos: int, sobreposicao: int = 1) -> float:
    """Meia largura do IC 95% de uma proporção perto de 50%, descontando instantes sobrepostos
    (horizonte de 24 h amostrado a cada 6 h => sobreposicao 4)."""
    return round(1.96 * 0.5 / math.sqrt(max(1, casos / sobreposicao)) * 100, 2)


def veredito(agente: str, ablacao: dict | None, eh_trava: bool, precisao_vantagem_pp: float | None,
             decisoes_mudadas_ia: int | None, margem: float | None = None) -> str:
    """Justificativa de existência por regra fixa (pré-registrada), sem notas."""
    if ablacao is not None and ablacao.get("piora_significativa"):
        return "JUSTIFICADO: a remoção piora resultado ou risco com significância"
    if eh_trava:
        return "JUSTIFICADO POR FUNÇÃO: proteção, execução ou registro (não se mede por retorno)"
    if ablacao is not None and ablacao.get("decisoes_identicas"):
        base = "SEM CONTRIBUIÇÃO MEDIDA: a remoção não muda nenhuma decisão"
    elif ablacao is not None:
        base = "CONTRIBUIÇÃO NÃO SIGNIFICATIVA: a remoção muda decisões, sem efeito significativo"
    else:
        base = "SEM CONTRIBUIÇÃO MEDIDA: não entra na regra de decisão"
    if precisao_vantagem_pp is not None:
        if margem is not None and abs(precisao_vantagem_pp) <= margem:
            base += f"; sem vantagem preditiva detectável ({precisao_vantagem_pp:+.1f} pp, margem ±{margem:.1f})"
        elif precisao_vantagem_pp < 0:
            base += f"; previsão pior que a taxa base ({precisao_vantagem_pp:+.1f} pp)"
        else:
            base += f"; vantagem preditiva {precisao_vantagem_pp:+.1f} pp acima da margem"
    if decisoes_mudadas_ia == 0:
        base += "; IA mudou 0 decisões"
    return base
