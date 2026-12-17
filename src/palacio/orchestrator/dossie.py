"""Fase 12: dossiê estruturado de cada decisão do conselho.

Montado só com o que a reunião já tinha no momento da decisão (relatórios, risco e ordem). O resultado
posterior NÃO é gravado aqui: a trilha de auditoria é imutável. Ele é juntado na leitura (rota do dossiê),
a partir das previsões resolvidas depois.
"""
from __future__ import annotations

from decimal import Decimal

# Quem participa de toda reunião: 16 analistas + ORACLE e PULSE + conselho (4) + EXECUTOR e AUDITOR = 24.
ESPERADOS = 24
from palacio import custos  # noqa: E402  (Fase 24-J: premissa única)
TAXA, DERRAPAGEM = custos.TAXA_PCT / 100, custos.DERRAPAGEM_PCT / 100
COMPRA, VENDA = {"BUY"}, {"SELL", "CLOSE"}


def _lado(sinal: str | None) -> str:
    return "compra" if sinal in COMPRA else "venda" if sinal in VENDA else "neutro"


def _resumo(reports: list[dict], nome: str) -> str | None:
    r = next((r for r in reports if r["agent"] == nome), None)
    return r["summary"] if r else None


def montar(meeting: dict) -> dict:
    reports, decisao = meeting["reports"], meeting["decision"]
    acao = decisao["action"]
    lado = _lado(acao)
    favor, contra, contribuicoes = [], [], {}
    for r in reports:
        sinal, ok = r.get("signal"), r.get("status") == "ok"
        alinhado = None
        if ok and sinal and _lado(sinal) != "neutro":
            alinhado = _lado(sinal) == lado
            (favor if alinhado else contra).append(f"{r['agent']} {sinal}: {r['summary']}"[:300])
        elif ok and lado == "neutro" and sinal in ("WAIT", "HOLD"):
            alinhado = True
        for o in r.get("objections", []) or []:
            (contra if lado != "neutro" else favor).append(f"{r['agent']} objeção: {o}"[:300])
        contribuicoes[r["agent"]] = {"status": r.get("status"), "modo": r.get("mode"), "sinal": sinal,
                                     "objecoes": len(r.get("objections") or []), "alinhado_com_decisao": alinhado,
                                     "evidencias": len(r.get("evidence") or [])}
    ok = [r for r in reports if r.get("status") == "ok"]
    falhas = {r["agent"]: r["summary"][:200] for r in reports if r.get("status") not in ("ok", None)}
    evid = sum(len(r.get("evidence") or []) for r in reports)
    sentinela = next((r for r in reports if r["agent"] == "SENTINEL"), None)
    preco = Decimal(str(decisao["price"])) if decisao.get("price") else None
    qtd = Decimal(str(decisao["quantity"])) if decisao.get("quantity") else None
    custo_ordem = float((preco * qtd * (TAXA + DERRAPAGEM)).quantize(Decimal("0.0001"))) if preco and qtd else 0.0
    return {
        "contexto": {"ativo": meeting["symbol"], "intervalo": meeting["interval"], "quando": meeting["at"],
                     "mercado": _resumo(reports, "ATLAS"), "tendencia": _resumo(reports, "TREND"),
                     "evento_relevante": meeting.get("evento")},
        "evidencias_favoraveis": favor,
        "evidencias_contrarias": contra,
        "qualidade_dos_dados": {"sentinel": sentinela["summary"] if sentinela else None,
                                "bloqueios": list((sentinela or {}).get("objections") or []),
                                "agentes_com_falha": falhas},
        "risco": {"aprovado_pelo_motor": meeting.get("risk_approved"), "motivos": meeting.get("risk_reasons", []),
                  "drawdown": _resumo(reports, "GUARDIAN"), "posicao": _resumo(reports, "SHIELD")},
        "custos_estimados": {"ordem_usdt": custo_ordem, "ia_usd": meeting.get("ai_cost_usd", 0.0),
                             "premissa": "taxa 0,10% + derrapagem 0,05% sobre o valor da ordem"},
        "exposicao": _resumo(reports, "CAPITAL"),
        "motivo": decisao["rationale"], "tipo_wait": meeting.get("tipo_wait"), "acao": acao,
        "contribuicoes": contribuicoes,
        "processamento": {"esperados": ESPERADOS, "recebidos": len(reports), "analisados": len(ok),
                          "descartados": len(reports) - len(ok), "pendentes": max(0, ESPERADOS - len(reports)),
                          "evidencias_recebidas": evid},
    }


def resultado_posterior(previsoes: list[dict]) -> dict:
    """Junta as previsões desta reunião já resolvidas (acerto e retorno). Sem previsão resolvida: pendente."""
    feitas = [p for p in previsoes if p.get("correct") is not None]
    if not previsoes:
        return {"situacao": "sem previsão registrada"}
    if not feitas:
        return {"situacao": "pendente", "previsoes": len(previsoes)}
    return {"situacao": "resolvido", "previsoes": len(previsoes), "resolvidas": len(feitas),
            "acertos": sum(1 for p in feitas if p["correct"]),
            "detalhe": [{"agente": p["agent"], "sinal": p["signal"], "retorno_pct": p["return_pct"],
                         "acertou": bool(p["correct"])} for p in feitas]}
