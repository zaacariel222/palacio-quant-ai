"""Contratos de entrada e saída dos 24 agentes e SENTINEL blindado (Fase 24-N).

Regra: na dúvida, BLOQUEAR a decisão simulada e registrar o motivo. Nenhuma entrada crítica inválida é classificada como íntegra.
"""
from __future__ import annotations

import math
from datetime import timedelta

from palacio.mega_brain.agentes_robustos import validar_candles, MIN_CANDLES
from palacio.orchestrator import analysts as A
from palacio.orchestrator.analysts import Context, report
from palacio.resiliencia.monitor import INVENTARIO

STATUS = {"ok", "sem_dados", "desconectado", "nao_implementado", "erro"}
MODOS = {"calculo", "ia", "regras"}
DIVERGENCIA_MAX = 0.02         # cotação × último fechamento: acima de 2 % as fontes se contradizem
IDADE_COTACAO_MAX = timedelta(minutes=10)


def problemas_de_dados(ctx: Context) -> list[str]:
    """Todas as verificações de integridade do mercado. Lista vazia = íntegro."""
    out = list(validar_candles(ctx, MIN_CANDLES))
    velas = ctx.candles or []
    if velas:
        # candle incompleto/atual: volume zero na última vela com preço mexendo
        ultima = velas[-1]
        if math.isfinite(ultima.volume) and ultima.volume == 0 and len(velas) > 1 and velas[-2].volume > 0:
            out.append("último candle sem volume (possivelmente incompleto)")
    q = (ctx.quotes or {}).get(ctx.symbol)
    if q is None:
        out.append("sem cotação para o ativo")
    else:
        if q.observed_at > ctx.now + timedelta(seconds=5):
            out.append("cotação no futuro")
        elif ctx.now - q.observed_at > IDADE_COTACAO_MAX:
            out.append("cotação atrasada")
        if velas and math.isfinite(velas[-1].close) and velas[-1].close > 0:
            div = abs(float(q.price) - velas[-1].close) / velas[-1].close
            if div > DIVERGENCIA_MAX:
                out.append(f"inconsistência entre fontes: cotação difere {div:.1%} do último fechamento")
    return out


def sentinel_blindado(ctx: Context):
    """SENTINEL v1 + todas as verificações acima. Objeção = bloqueio da decisão simulada. Dados ruins nunca viram 'íntegros'."""
    try:
        base = A.sentinel(ctx)
        base_obj = tuple(base.objections)
    except Exception as exc:  # noqa: BLE001  o próprio vigia quebrou: bloqueia
        base_obj = (f"SENTINEL v1 falhou ({type(exc).__name__})",)
    extras = tuple(dict.fromkeys(problemas_de_dados(ctx)))
    objecoes = tuple(dict.fromkeys((*base_obj, *extras)))
    if objecoes:
        return report(ctx, "SENTINEL", "decisão bloqueada: " + "; ".join(objecoes), objections=objecoes,
                      uncertainties=("dados não íntegros",))
    return report(ctx, "SENTINEL", "dados íntegros (candles, cotação e fontes verificados)")


# ---------------- contratos de ENTRADA por agente ----------------
def problemas_de_entrada(agente: str, ctx: Context) -> list[str]:
    deps = INVENTARIO[agente].dependencias
    out: list[str] = []
    if "dados_mercado" in deps:
        out += [p for p in problemas_de_dados(ctx)]
    if "noticias" in deps and not ctx.news:
        out.append("sem manchetes")
    if "fonte_onchain" in deps and not ctx.onchain:
        out.append("sem dados on-chain")
    if "fonte_onchain" in deps and ctx.onchain is not None and not ctx.onchain.get("source"):
        out.append("on-chain sem fonte")
    if "fonte_macro" in deps and not ctx.macro:
        out.append("sem dados macro")
    if "fonte_macro" in deps and ctx.macro is not None and not ctx.macro.get("source"):
        out.append("macro sem fonte")
    if "banco" in deps and ctx.portfolio is None:
        out.append("sem carteira")
    return out


# ---------------- contrato de SAÍDA ----------------
def problemas_de_saida(rel, agora=None) -> list[str]:
    """Valida tipo, formato, campos obrigatórios, limites e validade temporal de um AgentReport."""
    out: list[str] = []
    if rel.agent not in INVENTARIO:
        out.append(f"agente desconhecido: {rel.agent}")
    if rel.status not in STATUS:
        out.append(f"status inválido: {rel.status}")
    if rel.mode not in MODOS:
        out.append(f"modo inválido: {rel.mode}")
    if not isinstance(rel.summary, str) or not rel.summary.strip():
        out.append("resumo vazio")
    if rel.status == "ok" and rel.agent in INVENTARIO and not INVENTARIO[rel.agent].usa_ia and not rel.evidence \
            and not rel.uncertainties:
        out.append("resposta ok sem evidência nem incerteza")
    if rel.mode == "ia" and not rel.model:
        out.append("resposta de IA sem modelo registrado")
    for e in rel.evidence:
        if not getattr(e, "source", None):
            out.append("evidência sem fonte")
    if agora is not None and rel.created_at > agora + timedelta(seconds=5):
        out.append("relatório com data futura")
    if agora is not None and not rel.reaproveitada and agora - rel.created_at > timedelta(hours=1) and rel.status == "ok":
        out.append("relatório antigo apresentado como atual")
    return out
