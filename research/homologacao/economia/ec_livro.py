"""Auditoria do livro de IA (ai_calls) e simulação OFFLINE de orçamento mensal. Só cálculo; nenhuma rede/chamada paga.

Formato do livro (delimitado por '|'): id|at|agent|model|status|tokens|cost_usd|latency_ms|in_tokens|out_tokens.
in/out só existem (e só são coerentes) para PULSE/ORACLE/SUPERVISOR; para os demais só `tokens` (total) vale.
"""
from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

AGENTES_IA = ("ORACLE", "PULSE", "SUPERVISOR", "STRATEGIST", "MAGNUS", "CHALLENGER")
COM_DETALHE = ("ORACLE", "PULSE", "SUPERVISOR")
TTL_CACHE_S = 21600          # config atual do gateway (cache_ttl_seconds padrão no código)
HORAS_MES = 720              # 30 dias x 24 h (premissa de calendário)
ATIVOS = 2                   # INFERÊNCIA: ORACLE aparece 2x por hora-reunião no livro (um por ativo); não gravado
RESERVA = 0.10               # margem declarada para variância (não medida)
TAXA_EVENTO_ILUSTRATIVA = (0.05, 0.10, 0.25)   # PARAMÉTRICO: a taxa real de eventos NÃO está no livro


def ler_livro(caminho) -> list[dict]:
    rows = []
    for lin in Path(caminho).read_text(encoding="utf-8").splitlines():
        p = lin.split("|")
        if len(p) < 7:
            continue
        try:
            at = datetime.fromisoformat(p[1])
            r = {"id": int(p[0]), "at": at, "agent": p[2], "model": p[3], "status": p[4], "tokens": int(p[5] or 0),
                 "cost": float(p[6] or 0), "lat": int(p[7]) if len(p) > 7 and p[7] else None,
                 "in": int(p[8]) if len(p) > 8 and p[8] else None, "out": int(p[9]) if len(p) > 9 and p[9] else None}
        except ValueError:
            continue
        rows.append(r)
    rows.sort(key=lambda r: r["id"])
    return rows


def _hora(r):
    return r["at"].strftime("%Y-%m-%dT%H")


def por_agente(rows):
    g = defaultdict(list)
    for r in rows:
        g[r["agent"]].append(r)
    total = sum(r["cost"] for r in rows) or 1.0
    out = {}
    for a, lst in sorted(g.items()):
        ok = [r for r in lst if r["status"] == "ok"]
        inv = [r for r in lst if r["status"] != "ok"]
        det = [r for r in lst if r["in"] is not None and a in COM_DETALHE]
        out[a] = {
            "modelo": lst[0]["model"], "chamadas": len(lst), "ok": len(ok), "invalidas": len(inv),
            "tokens_total": sum(r["tokens"] for r in lst), "custo_usd": round(sum(r["cost"] for r in lst), 6),
            "parcela_do_custo_pct": round(100 * sum(r["cost"] for r in lst) / total, 2),
            "custo_medio_por_chamada_usd": round(statistics.mean(r["cost"] for r in lst), 6),
            "custo_por_resposta_valida_usd": round(sum(r["cost"] for r in lst) / len(ok), 6) if ok else None,
            "custo_desperdicado_formato_usd": round(sum(r["cost"] for r in inv), 6),
            "tokens_entrada_medio": round(statistics.mean(r["in"] for r in det), 1) if det else None,
            "tokens_saida_medio": round(statistics.mean(r["out"] for r in det), 1) if det else None,
            "tokens_detalhe_n": len(det),
            "latencia_ms_mediana": statistics.median(r["lat"] for r in lst if r["lat"] is not None),
        }
    return out


def por_dia(rows):
    g = defaultdict(list)
    for r in rows:
        g[r["at"].strftime("%Y-%m-%d")].append(r)
    return {d: {"chamadas": len(l), "custo_usd": round(sum(x["cost"] for x in l), 6),
                "sonnet_usd": round(sum(x["cost"] for x in l if "sonnet" in x["model"]), 6),
                "horas_com_chamada": len({_hora(x) for x in l}),
                "ultima": max(x["at"] for x in l).isoformat()} for d, l in sorted(g.items())}


def por_decisao(rows):
    """Decisão = hora-reunião (conjunto de chamadas dos agentes de IA na mesma hora UTC)."""
    g = defaultdict(list)
    for r in rows:
        g[_hora(r)].append(r)
    custos = [sum(x["cost"] for x in l) for l in g.values()]
    com_sonnet = [sum(x["cost"] for x in l) for l in g.values() if any("sonnet" in x["model"] for x in l)]
    so_haiku = [sum(x["cost"] for x in l) for l in g.values() if not any("sonnet" in x["model"] for x in l)]
    return {"horas_com_chamada": len(g), "custo_por_hora_media_usd": round(statistics.mean(custos), 6),
            "custo_por_hora_mediana_usd": round(statistics.median(custos), 6),
            "custo_por_hora_max_usd": round(max(custos), 6),
            "horas_com_sonnet": len(com_sonnet),
            "custo_hora_com_sonnet_media_usd": round(statistics.mean(com_sonnet), 6) if com_sonnet else None,
            "horas_so_haiku": len(so_haiku),
            "custo_hora_so_haiku_media_usd": round(statistics.mean(so_haiku), 6) if so_haiku else None,
            "chamadas_por_hora_media": round(statistics.mean(len(l) for l in g.values()), 2)}


def chamadas_desnecessarias(rows, ttl_s=TTL_CACHE_S):
    """Regras PRÉ-DECLARADAS (antes de olhar os números):
    R1 entrada idêntica: mesmo agente, in_tokens igual ao da chamada anterior do agente dentro do TTL
       (só agentes com detalhe). É PROXY: igual contagem de tokens NÃO prova igual entrada.
    R2 falha de formato: status != ok (cobrada e sem resposta aproveitável).
    R3 repetição pós-falha: chamada ok do mesmo agente até 10 min depois de uma inválida (o custo da inválida é o
       'custo da repetição').
    R4 hora sem evento: NÃO VERIFICÁVEL (o livro não grava o evento que motivou a chamada)."""
    ultimo, r1 = {}, []
    for r in rows:
        if r["agent"] in COM_DETALHE and r["in"] is not None:
            p = ultimo.get(r["agent"])
            if p and p["in"] == r["in"] and (r["at"] - p["at"]).total_seconds() <= ttl_s:
                r1.append(r)
            ultimo[r["agent"]] = r
    r2 = [r for r in rows if r["status"] != "ok"]
    r3, inv_ult = [], {}
    for r in rows:
        if r["status"] != "ok":
            inv_ult[r["agent"]] = r
        elif r["agent"] in inv_ult and (r["at"] - inv_ult[r["agent"]]["at"]) <= timedelta(minutes=10):
            r3.append(inv_ult.pop(r["agent"]))
    custo = sum(r["cost"] for r in rows) or 1.0
    com_det = sum(1 for r in rows if r["agent"] in COM_DETALHE and r["in"] is not None)
    por_ag = defaultdict(lambda: [0, 0.0])
    for r in r2:
        por_ag[r["agent"]][0] += 1
        por_ag[r["agent"]][1] += r["cost"]
    return {
        "R1_entrada_identica_proxy": {"n": len(r1), "de": com_det, "custo_usd": round(sum(r["cost"] for r in r1), 6),
                                      "nota": "proxy por contagem de tokens; igualdade real de entrada NÃO VERIFICADA"},
        "R2_falha_de_formato": {"n": len(r2), "de": len(rows), "custo_usd": round(sum(r["cost"] for r in r2), 6),
                                "parcela_do_custo_pct": round(100 * sum(r["cost"] for r in r2) / custo, 2),
                                "por_agente": {a: {"n": v[0], "custo_usd": round(v[1], 6)} for a, v in sorted(por_ag.items())},
                                "datas": sorted({r["at"].strftime("%Y-%m-%d") for r in r2})},
        "R3_repeticao_pos_falha": {"n": len(r3), "custo_usd": round(sum(r["cost"] for r in r3), 6)},
        "R4_hora_sem_evento": "NÃO VERIFICADO (livro sem coluna de evento)",
    }


def cache_simulado(rows, ttl_s=TTL_CACHE_S):
    """Simulação do cache por IGUALDADE de entrada. O livro NÃO tem o conteúdo nem o hash da entrada; o único
    observável é in_tokens, que varia só ±1-2% mesmo com dados diferentes (o prompt é quase todo modelo fixo), logo
    NÃO discrimina entradas. Resultado: limite inferior estrito (igualdade exata de in_tokens) e nada mais.
    Além disso o livro registra só chamadas que FALHARAM no cache de produção (hit não gera linha): a economia
    abaixo seria ADICIONAL ao cache que já existe (Fase 19)."""
    r1 = chamadas_desnecessarias(rows, ttl_s)["R1_entrada_identica_proxy"]
    custo = sum(r["cost"] for r in rows) or 1.0
    com_det = r1["de"]
    return {"ttl_s": ttl_s, "acertos_proxy_estrito": r1["n"], "chamadas_avaliaveis": com_det,
            "taxa_acerto_proxy_estrita": round(r1["n"] / com_det, 4) if com_det else None,
            "economia_usd_na_janela": r1["custo_usd"], "economia_pct_do_custo_total": round(100 * r1["custo_usd"] / custo, 3),
            "taxa_de_acerto_real": "NÃO VERIFICADO (exige hash da entrada por chamada; proposta: coluna `entrada_hash` no livro, "
                                   "mudança de produção NÃO feita aqui)"}


def custos_unitarios(rows):
    g = defaultdict(list)
    for r in rows:
        g[r["agent"]].append(r["cost"])
    ok = defaultdict(int)
    for r in rows:
        if r["status"] == "ok":
            ok[r["agent"]] += 1
    return {a: sum(c) / max(ok[a], 1) for a, c in g.items() if a in AGENTES_IA}   # custo por resposta VÁLIDA


def cadencia_observada(rows):
    """Chamadas por dia por agente na janela (dias parciais incluídos; extrapolação mensal = x30, ROTULADA)."""
    dias = {r["at"].strftime("%Y-%m-%d") for r in rows}
    n = len(dias)
    g = defaultdict(int)
    for r in rows:
        g[r["agent"]] += 1
    custo = sum(r["cost"] for r in rows)
    return {"dias_na_janela": n, "chamadas_por_dia_media": {a: round(v / n, 2) for a, v in sorted(g.items())},
            "custo_por_dia_media_usd": round(custo / n, 4), "custo_mes_extrapolado_x30_usd": round(custo / n * 30, 2),
            "nota": "3 dias (o último parcial); 15/12 teve gasto anômalo não explicado; extrapolação NÃO é previsão"}


def cenario_orcamento(orcamento_usd: float, unit: dict, taxa_evento: float, horas=HORAS_MES, ativos=ATIVOS,
                      reserva=RESERVA):
    """Política pré-declarada 'evento primeiro, barato primeiro':
    1) horas COM evento: todos os agentes de IA, do mais barato ao mais caro, enquanto couber;
    2) o que sobrar: horas SEM evento, dos agentes mais baratos aos mais caros.
    Cobertura = fração dos slots (hora x ativo) atendidos por agente. Sem chamada paga: é aritmética sobre custos medidos."""
    util = orcamento_usd * (1 - reserva)
    ordem = sorted(unit, key=unit.get)
    slots_ev = horas * ativos * taxa_evento
    slots_sem = horas * ativos * (1 - taxa_evento)
    chamadas = {a: {"evento": 0.0, "sem_evento": 0.0} for a in ordem}
    resto = util
    for a in ordem:                                  # fase 1: eventos
        n = min(slots_ev, resto / unit[a])
        chamadas[a]["evento"] = n
        resto -= n * unit[a]
    for a in ordem:                                  # fase 2: sem evento
        n = min(slots_sem, resto / unit[a])
        chamadas[a]["sem_evento"] = n
        resto -= n * unit[a]
    por = {}
    for a in ordem:
        c = chamadas[a]
        por[a] = {"chamadas_mes": round(c["evento"] + c["sem_evento"]),
                  "cobertura_eventos_pct": round(100 * c["evento"] / slots_ev, 1) if slots_ev else None,
                  "cobertura_horas_sem_evento_pct": round(100 * c["sem_evento"] / slots_sem, 1) if slots_sem else None,
                  "cobertura_total_slots_pct": round(100 * (c["evento"] + c["sem_evento"]) / (slots_ev + slots_sem), 1),
                  "custo_mes_usd": round((c["evento"] + c["sem_evento"]) * unit[a], 2)}
    return {"orcamento_usd": orcamento_usd, "utilizavel_apos_reserva_usd": round(util, 2), "taxa_evento_ilustrativa": taxa_evento,
            "por_agente": por, "saldo_usd": round(resto, 2)}


def custo_cadencia_plena(unit, horas=HORAS_MES, ativos=ATIVOS):
    return {"por_agente_usd_mes": {a: round(horas * ativos * u, 2) for a, u in unit.items()},
            "total_usd_mes": round(sum(horas * ativos * u for u in unit.values()), 2)}


def reroteamento_haiku_estimado(rows):
    """ESTIMATIVA aritmética (NÃO é proposta aprovada): custo dos agentes Sonnet se cobrados pelo preço médio por token
    observado nos agentes Haiku do mesmo livro (ORACLE/PULSE/SUPERVISOR). Qualidade das respostas NÃO avaliada: 24-T não
    mostrou diferença significativa, mas também não provou equivalência."""
    haiku = [r for r in rows if "haiku" in r["model"] and r["tokens"]]
    sonnet = [r for r in rows if "sonnet" in r["model"]]
    if not haiku or not sonnet:
        return "NÃO VERIFICADO"
    preco = sum(r["cost"] for r in haiku) / sum(r["tokens"] for r in haiku)
    atual = sum(r["cost"] for r in sonnet)
    est = preco * sum(r["tokens"] for r in sonnet)
    return {"preco_medio_haiku_usd_por_mil_tokens": round(preco * 1000, 5), "custo_sonnet_observado_usd": round(atual, 4),
            "custo_estimado_se_haiku_usd": round(est, 4), "reducao_pct_estimada": round(100 * (1 - est / atual), 1),
            "qualidade": "NÃO AVALIADA; ganho financeiro NÃO DEMONSTRADO; decisão do fundador"}


def auditoria(rows):
    unit = custos_unitarios(rows)
    return {
        "janela": {"primeira": min(r["at"] for r in rows).isoformat(), "ultima": max(r["at"] for r in rows).isoformat(),
                   "linhas": len(rows), "custo_total_usd": round(sum(r["cost"] for r in rows), 4)},
        "por_agente": por_agente(rows), "por_dia": por_dia(rows), "por_decisao_hora_reuniao": por_decisao(rows),
        "chamadas_desnecessarias": chamadas_desnecessarias(rows), "cache_simulado": cache_simulado(rows),
        "cadencia_observada": cadencia_observada(rows), "custo_unitario_por_resposta_valida_usd": {a: round(v, 6) for a, v in unit.items()},
        "cadencia_plena_todos_os_agentes_toda_hora_todo_ativo": custo_cadencia_plena(unit),
        "reroteamento_sonnet_para_haiku_estimado": reroteamento_haiku_estimado(rows),
    }
