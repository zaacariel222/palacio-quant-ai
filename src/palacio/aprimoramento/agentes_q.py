"""Agentes v4 (24-Q): defesa em profundidade sobre a v3 (24-M/24-N/24-P).

Cada defeito aqui nasceu de um cenário do conjunto de verificação ampliado (`homologacao/cenarios_q.py`), escrito antes da
implementação. A regra permanece: com dado LIMPO a v4 devolve exatamente o que a v1 devolve; com dado ruim declara 'sem_dados'
(ou objeção, no caso do SENTINEL) em vez de calcular sobre lixo. Nenhuma lógica de decisão, limite de risco ou estratégia muda.
"""
from __future__ import annotations

import math
import statistics
from datetime import timedelta

from palacio.mega_brain import agentes_robustos as R
from palacio.orchestrator import analysts as A
from palacio.orchestrator.analysts import Context, missing
from palacio.resiliencia import contratos as CT

FATAIS_Q = R.FATAIS + ("incoerente", "sem negociação", "outlier", "fora da grade")
GRADE_MS = {"1m": 60_000, "5m": 300_000, "15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}      # 24-S: Binance alinha toda abertura à grade
JANELA_OUTLIER, RAZAO_OUTLIER = 10, 3.0        # preço 3x acima/abaixo da mediana dos 5 vizinhos de cada lado = impossível em 1 candle de BTC/ETH
FRACAO_SEM_VOLUME = 0.5


def validar_candles_q(ctx: Context, minimo: int = R.MIN_CANDLES) -> list[str]:
    problemas = R.validar_candles(ctx, minimo)
    velas = ctx.candles or []
    finitos = [c for c in velas if all(math.isfinite(v) and v > 0 for v in (c.open, c.high, c.low, c.close))]
    if any(c.high < c.low or c.high < max(c.open, c.close) or c.low > min(c.open, c.close) for c in finitos):
        if not any("incoerente" in p for p in problemas):
            problemas.append("candle(s) com máxima/mínima incoerente")
    passo = GRADE_MS.get(getattr(ctx, "interval", None))
    if passo and velas and any(c.open_time % passo for c in velas):
        problemas.append("candles fora da grade do intervalo (horário desalinhado ou unidade de tempo incorreta)")
    recentes = velas[-50:]
    if recentes and sum(1 for c in recentes if math.isfinite(c.volume) and c.volume == 0) / len(recentes) >= FRACAO_SEM_VOLUME:
        problemas.append("mercado sem negociação (volume zero na maior parte da série)")
    fechos = [c.close for c in velas]
    meia = JANELA_OUTLIER // 2
    for i in range(len(fechos)):                       # vizinhança dos dois lados: pega também o início da série
        ref = [x for x in (*fechos[max(0, i - meia):i], *fechos[i + 1:i + 1 + meia]) if math.isfinite(x) and x > 0]
        if ref and math.isfinite(fechos[i]) and fechos[i] > 0:
            m = statistics.median(ref)
            if fechos[i] > m * RAZAO_OUTLIER or fechos[i] < m / RAZAO_OUTLIER:
                problemas.append("outlier de preço impossível em um candle")
                break
    return problemas


def endurecer_q(fn, minimo: int = 30):
    nome = fn.__name__.upper()

    def v4(ctx: Context):
        fatais = [p for p in validar_candles_q(ctx, minimo) if any(f in p for f in FATAIS_Q)]
        if fatais:
            return missing(ctx, nome, "dados inválidos para cálculo: " + "; ".join(fatais))
        return fn(ctx)
    v4.__name__ = fn.__name__ + "_v4"
    return v4


def sentinel_q(ctx: Context):
    base = CT.sentinel_blindado(ctx)
    extras = [p for p in validar_candles_q(ctx) if p not in base.objections]
    quote = ctx.quotes.get(ctx.symbol) if ctx.quotes else None
    if quote is not None and quote.symbol != ctx.symbol:
        extras.append("cotação pertence a outro ativo")
    if quote is not None and quote.observed_at > ctx.now + timedelta(minutes=5):
        extras.append("cotação com data no futuro")
    if not extras:
        return base
    objecoes = tuple(dict.fromkeys((*base.objections, *extras)))
    return A.report(ctx, "SENTINEL", "decisão bloqueada: " + "; ".join(objecoes), objections=objecoes, uncertainties=("dados não íntegros",))


def carteira_inconsistente_q(ctx: Context) -> str | None:
    motivo = R.carteira_inconsistente(ctx)
    if motivo:
        return motivo
    pf = ctx.portfolio
    if pf.cash < 0:
        return "caixa negativo"
    if any(q < 0 for q in pf.positions.values()):
        return "quantidade negativa (posição vendida não existe num sistema só-compra)"
    patrimonio = pf.cash + sum(q * ctx.quotes[s].price for s, q in pf.positions.items())
    if pf.peak_equity and pf.peak_equity < patrimonio:
        return "pico de patrimônio menor que o patrimônio atual"
    return None


def _carteira_q(fn, nome):
    def v4(ctx: Context):
        motivo = carteira_inconsistente_q(ctx)
        return missing(ctx, nome, f"carteira inconsistente: {motivo}") if motivo else fn(ctx)
    v4.__name__ = fn.__name__ + "_v4"
    return v4


def _numero(v, minimo=None, maximo=None) -> bool:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return False
    return (minimo is None or v >= minimo) and (maximo is None or v <= maximo)


def leviathan_q(ctx: Context):
    d = ctx.onchain
    if d:
        campos = {"transactions_24h": 0, "btc_sent_24h": 0, "taxa_1h_sat_vb": 0, "taxa_rapida_sat_vb": 0}
        ruins = [k for k, mn in campos.items() if k in d and not _numero(d[k], mn)]
        if ruins:
            return missing(ctx, "LEVIATHAN", "dados on-chain inválidos (valores negativos, não numéricos ou NaN): " + ", ".join(ruins))
    return R._exige_fonte(A.leviathan, "onchain", "LEVIATHAN")(ctx)


def macro_q(ctx: Context):
    d = ctx.macro
    if d:
        regras = {"cpi_yoy_pct": (-20, 100), "bills_avg_pct": (-5, 100), "fomc_dias_ate": (0, 400)}
        ruins = [k for k, (mn, mx) in regras.items() if k in d and not _numero(d[k], mn, mx)]
        if ruins:
            return missing(ctx, "MACRO", "dados macro inválidos (fora da faixa, não numéricos ou NaN): " + ", ".join(ruins))
    return R._exige_fonte(A.macro, "macro", "MACRO")(ctx)


def pulse_q(ctx: Context):
    if ctx.social and any(not _numero(i.get("value"), 0, 100) for i in ctx.social if isinstance(i, dict)):
        return missing(ctx, "PULSE", "indicador social inválido (valor fora de 0–100 ou não numérico)")
    return R.pulse_v2(ctx)


def oracle_q(ctx: Context):
    from datetime import datetime
    for n in ctx.news or []:
        try:
            quando = datetime.fromisoformat(str(n.get("published_at")))
        except (TypeError, ValueError):
            continue
        if quando.tzinfo and quando > ctx.now + timedelta(minutes=5):
            return missing(ctx, "ORACLE", "manchete com data de publicação no futuro: triagem por regras recusada")
    return R.oracle_regras_v2(ctx)


def funcoes_v4() -> dict:
    out = {n.upper(): endurecer_q(getattr(A, n)) for n in R.USAM_CANDLES}
    for n in ("guardian", "capital", "shield"):
        out[n.upper()] = _carteira_q(getattr(A, n), n.upper())
    out.update(FLOW=R.flow_v2, LEVIATHAN=leviathan_q, MACRO=macro_q, PULSE=pulse_q, ORACLE=oracle_q, SENTINEL=sentinel_q)
    return out
