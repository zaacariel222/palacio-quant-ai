"""Módulo 1 — Inteligência de mercado e qualidade dos dados.

Junta, em um só passo e com os MESMOS cálculos dos agentes atuais, o que hoje está espalhado por ATLAS, SENTINEL,
TREND, VOLUME e pelos agentes de contexto. Notícias e sentimento entram como NÚMEROS consultivos: ficam no registro,
mas nunca travam nem disparam ordens sozinhos (Fase 06: sem poder preditivo medido).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from palacio.orchestrator import analysts as A
from palacio.schemas import Action, AgentReport


@dataclass(frozen=True)
class Mercado:
    sinal: Action | None                     # TREND (SMA10 x SMA30)
    resumo_tendencia: str
    objecoes: tuple[str, ...]                # calculadas: tendência longa, volume, integridade dos dados
    problemas_dados: tuple[str, ...]         # SENTINEL: lacunas, cotação atrasada
    consultivo: dict = field(default_factory=dict)   # sentimento e notícias, só para registro
    relatorios: tuple[AgentReport, ...] = ()


def avaliar(ctx) -> Mercado:
    trend, volume, sentinel = A.trend(ctx), A.volume(ctx), A.sentinel(ctx)
    consultivo = {}
    if ctx.social:
        d = ctx.social[0]
        consultivo["sentimento"] = {"indice": d.get("value"), "classe": d.get("classification")}
    if ctx.news:
        consultivo["noticias"] = {"n": len(ctx.news), "corroboradas": sum(1 for n in ctx.news if n.get("corroborada"))}
    objecoes = tuple(dict.fromkeys(o for r in (trend, volume, sentinel) if r.status == "ok" for o in r.objections))
    return Mercado(sinal=trend.signal if trend.status == "ok" else None, resumo_tendencia=trend.summary,
                   objecoes=objecoes, problemas_dados=sentinel.objections if sentinel.status == "ok" else ("SENTINEL sem dados",),
                   consultivo=consultivo, relatorios=(trend, volume, sentinel))
