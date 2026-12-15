"""Fase 12: memória científica individual e coletiva.

Regra única: tudo é calculado com o que se sabia em `ate_ms` (previsão só conta se o prazo dela já venceu
até esse instante; reunião só conta se aconteceu antes). Nada aqui altera estratégia, pesos ou limites:
são diagnósticos para o conselho e para o proprietário.
"""
from __future__ import annotations

import re
import statistics
from datetime import datetime

MIN_AMOSTRA = 10
JANELA = 20


def _resolvidas(store, ate_ms: int, symbol: str | None = None) -> list[dict]:
    sql = ("SELECT meeting_id, agent, symbol, signal, return_pct, correct, due_ms FROM predictions "
           "WHERE correct IS NOT NULL AND due_ms <= ?")
    args: tuple = (ate_ms,)
    if symbol:
        sql, args = sql + " AND symbol = ?", (ate_ms, symbol)
    cols = ("meeting_id", "agent", "symbol", "signal", "return_pct", "correct", "due_ms")
    return [dict(zip(cols, r)) for r in store.db.execute(sql + " ORDER BY due_ms", args)]


def _taxa(itens) -> float | None:
    return round(sum(1 for p in itens if p["correct"]) / len(itens), 4) if itens else None


def desempenho_por_agente(store, ate_ms: int) -> dict:
    """Acerto acumulado e deterioração: últimas 20 previsões contra as 20 anteriores (queda ≥ 20 p.p.)."""
    por: dict[str, list] = {}
    for p in _resolvidas(store, ate_ms):
        por.setdefault(p["agent"], []).append(p)
    out = {}
    for agente, itens in por.items():
        recentes, anteriores = itens[-JANELA:], itens[-2 * JANELA:-JANELA]
        tr, ta = _taxa(recentes), _taxa(anteriores)
        out[agente] = {"resolvidas": len(itens), "taxa_de_acerto": _taxa(itens),
                       "recentes": tr, "anteriores": ta,
                       "deterioracao": bool(len(anteriores) == JANELA and tr is not None and ta - tr >= 0.2)}
    return out


def erros_recorrentes(store, ate_ms: int) -> list[dict]:
    """Combinações agente × ativo × sinal com pelo menos 10 casos e acerto abaixo de 40%."""
    grupos: dict[tuple, list] = {}
    for p in _resolvidas(store, ate_ms):
        grupos.setdefault((p["agent"], p["symbol"], p["signal"]), []).append(p)
    return [{"agente": a, "ativo": s, "sinal": g, "casos": len(i), "taxa_de_acerto": _taxa(i)}
            for (a, s, g), i in sorted(grupos.items())
            if len(i) >= MIN_AMOSTRA and _taxa(i) < 0.4]


def _reunioes(store, ate_ms: int, limite: int = 2000) -> list[dict]:
    out = []
    for m in store.events("meeting", limite):
        quando = datetime.fromisoformat(m["at"].replace("Z", "+00:00"))
        if quando.timestamp() * 1000 <= ate_ms:
            out.append(m)
    return sorted(out, key=lambda m: m["at"])


def oportunidades_perdidas(store, ate_ms: int, reunioes: list[dict] | None = None) -> list[dict]:
    """Reunião que não comprou enquanto um agente previu alta, e a previsão se confirmou depois."""
    acao = {m["id"]: m["decision"]["action"] for m in (reunioes if reunioes is not None else _reunioes(store, ate_ms))}
    return [{"reuniao": p["meeting_id"], "agente": p["agent"], "ativo": p["symbol"], "retorno_pct": p["return_pct"],
             "decisao": acao[p["meeting_id"]]}
            for p in _resolvidas(store, ate_ms)
            if p["signal"] == "BUY" and p["correct"] and acao.get(p["meeting_id"]) in ("WAIT", "HOLD")]


def fontes(reunioes: list[dict], ultimas: int = 48) -> dict:
    """Por agente, nas últimas reuniões: quantas vezes não contribuiu. ≥ 50% = fonte indisponível ou desatualizada."""
    conta: dict[str, dict] = {}
    for m in reunioes[-ultimas:]:
        for r in m["reports"]:
            c = conta.setdefault(r["agent"], {"reunioes": 0, "sem_contribuicao": 0, "ultimo_motivo": None})
            c["reunioes"] += 1
            if r.get("status") != "ok":
                c["sem_contribuicao"] += 1
                c["ultimo_motivo"] = r.get("summary", "")[:200]
    for c in conta.values():
        c["desatualizada"] = c["sem_contribuicao"] * 2 >= c["reunioes"]
    return conta


ATR = re.compile(r"ATR ([0-9.]+)%")


def mudanca_de_regime(reunioes: list[dict], recentes: int = 24, base: int = 72) -> dict:
    """Volatilidade (ATR do ATLAS) das últimas 24 reuniões de cada ativo contra as 72 anteriores."""
    por: dict[str, list[float]] = {}
    for m in reunioes:
        atlas = next((r for r in m["reports"] if r["agent"] == "ATLAS" and r.get("status") == "ok"), None)
        achado = ATR.search(atlas["summary"]) if atlas else None
        if achado:
            por.setdefault(m["symbol"], []).append(float(achado.group(1)))
    out = {}
    for ativo, serie in por.items():
        if len(serie) < recentes + base:
            out[ativo] = {"situacao": "amostra insuficiente", "pontos": len(serie), "necessarios": recentes + base}
            continue
        agora, antes = statistics.median(serie[-recentes:]), statistics.median(serie[-recentes - base:-recentes])
        razao = agora / antes if antes else None
        out[ativo] = {"atr_recente_pct": agora, "atr_base_pct": antes, "razao": round(razao, 3) if razao else None,
                      "situacao": ("volatilidade subiu" if razao and razao >= 1.5 else
                                   "volatilidade caiu" if razao and razao <= 1 / 1.5 else "estável")}
    return out


def diagnostico(store, ate_ms: int) -> dict:
    reunioes = _reunioes(store, ate_ms)
    return {"ate_ms": ate_ms, "reunioes": len(reunioes),
            "previsoes_resolvidas": len(_resolvidas(store, ate_ms)),
            "agentes": desempenho_por_agente(store, ate_ms),
            "erros_recorrentes": erros_recorrentes(store, ate_ms),
            "oportunidades_perdidas": oportunidades_perdidas(store, ate_ms, reunioes),
            "fontes": fontes(reunioes), "regime": mudanca_de_regime(reunioes),
            "nota": "diagnóstico apenas; nenhuma estratégia, peso ou limite é alterado automaticamente"}


def resumo_para_o_conselho(store, ate_ms: int, symbol: str) -> dict:
    """Versão curta para o prompt: só alertas, para não encarecer a chamada."""
    d = desempenho_por_agente(store, ate_ms)
    reunioes = _reunioes(store, ate_ms, limite=120)   # 96 bastam para o regime; leve para cada reunião
    return {"agentes_em_deterioracao": [a for a, v in d.items() if v["deterioracao"]],
            "erros_recorrentes": [e for e in erros_recorrentes(store, ate_ms) if e["ativo"] == symbol][:5],
            "oportunidades_perdidas_recentes": len([o for o in oportunidades_perdidas(store, ate_ms, reunioes)
                                                    if o["ativo"] == symbol]),
            "fontes_desatualizadas": [a for a, c in fontes(reunioes).items() if c["desatualizada"]],
            "regime": mudanca_de_regime(reunioes).get(symbol)}
