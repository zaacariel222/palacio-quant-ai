"""Versões EXPERIMENTAIS endurecidas de agentes de cálculo (Fase 24-M). Nada aqui é importado pela produção.

- `validar_candles`: problemas de dados que o SENTINEL v1 não olha (ATLAS conta incoerência de OHLC e volume zero,
  mas só o SENTINEL pode objetar; hoje ele só vê lacunas e cotação atrasada).
- `sentinel_v2`: SENTINEL v1 + validação de candles (preço não finito/não positivo, OHLC incoerente, duplicados,
  fora de ordem, vela no futuro, última vela velha demais). Só ACRESCENTA objeções; nunca remove as da v1.
- `seguro`: executa um agente e transforma exceção em relatório de erro explícito (a produção já faz isso em
  `Pipeline._safe`; aqui o relatório diz qual dado estava ruim).
- `oracle_regras_v2` / `pulse_v2`: não quebram com lista vazia.
"""
from __future__ import annotations

import math

from palacio.data.binance import INTERVAL_MS, find_gaps
from palacio.orchestrator import analysts as A
from palacio.orchestrator.analysts import Context, missing, report


MIN_CANDLES = 100   # a maior janela usada pelo núcleo (SMA100); a produção entrega 200
FATAIS = ("sem candles", "preço não finito", "duplicados", "fora de ordem", "no futuro", "insuficientes",
          "lacunas", "velho demais", "sem volume")   # 24-P: lacuna, dado velho e candle sem volume também invalidam o cálculo


def validar_candles(ctx: Context, minimo: int = MIN_CANDLES) -> list[str]:
    velas = ctx.candles
    problemas: list[str] = []
    if not velas:
        return ["sem candles"]
    if len(velas) < minimo:
        problemas.append(f"candles insuficientes ({len(velas)} < {minimo})")
    passo = INTERVAL_MS[ctx.interval]
    ruins = sum(1 for c in velas if not all(math.isfinite(v) and v > 0 for v in (c.open, c.high, c.low, c.close))
                or not math.isfinite(c.volume) or c.volume < 0)
    if ruins:
        problemas.append(f"{ruins} candle(s) com preço não finito/não positivo ou volume inválido")
    incoerentes = sum(1 for c in velas if math.isfinite(c.high + c.low + c.open + c.close)
                      and (c.high < max(c.open, c.close) or c.low > min(c.open, c.close)))
    if incoerentes:
        problemas.append(f"{incoerentes} candle(s) com máxima/mínima incoerente")
    tempos = [c.open_time for c in velas]
    if len(set(tempos)) != len(tempos):
        problemas.append("candles duplicados")
    if any(b <= a for a, b in zip(tempos, tempos[1:])) and len(set(tempos)) == len(tempos):
        problemas.append("candles fora de ordem")
    agora_ms = int(ctx.now.timestamp() * 1000)
    if tempos[-1] > agora_ms:
        problemas.append("candle no futuro")
    elif agora_ms - tempos[-1] > 3 * passo:
        problemas.append("último candle velho demais")
    if find_gaps(velas[-200:], ctx.interval):                       # 24-P: a v2 da 24-M não via lacunas
        problemas.append("lacunas nos candles")
    if len(velas) > 1 and math.isfinite(velas[-1].volume) and velas[-1].volume == 0 and velas[-2].volume > 0:
        problemas.append("último candle sem volume (possivelmente incompleto)")
    return problemas


def endurecer(fn, minimo: int = 30):
    """Versão experimental de um agente que usa candles: dado fatalmente ruim vira 'sem_dados' declarado,
    em vez de cálculo sobre lixo. Com dados limpos devolve EXATAMENTE o que a v1 devolve."""
    nome = fn.__name__.upper()

    def v2(ctx: Context):
        problemas = [p for p in validar_candles(ctx, minimo) if any(f in p for f in FATAIS)]
        if problemas:
            return missing(ctx, nome, "dados inválidos para cálculo: " + "; ".join(problemas))
        return fn(ctx)
    v2.__name__ = fn.__name__ + "_v2"
    return v2


def sentinel_v2(ctx: Context):
    base = A.sentinel(ctx)
    extras = validar_candles(ctx)
    if not extras:
        return base
    objecoes = tuple(dict.fromkeys((*base.objections, *extras)))
    return report(ctx, "SENTINEL", "; ".join(objecoes), objections=objecoes)


def seguro(fn, ctx: Context):
    nome = fn.__name__.upper().replace("_V2", "").replace("_REGRAS", "")
    try:
        return fn(ctx)
    except Exception as exc:  # noqa: BLE001
        problemas = validar_candles(ctx) if ctx.candles is not None else []
        causa = f"; dados: {', '.join(problemas)}" if problemas else ""
        return missing(ctx, nome, f"falha {type(exc).__name__}{causa}", "erro")


def oracle_regras_v2(ctx: Context):
    if not ctx.news:
        return missing(ctx, "ORACLE", "sem manchetes no período")
    obrigatorios = ("category", "title", "source", "url")       # 24-P: manchete malformada derrubava a função (KeyError)
    if any(not isinstance(i, dict) or any(not i.get(k) for k in obrigatorios) for i in ctx.news):
        return missing(ctx, "ORACLE", "manchetes malformadas (campos obrigatórios ausentes): triagem por regras recusada")
    return A.oracle(ctx)


def pulse_v2(ctx: Context):
    if not ctx.social:
        return missing(ctx, "PULSE", "índice social indisponível")
    return A.pulse(ctx)


def _exige_fonte(fn, campo_dados: str, nome: str):
    def v2(ctx: Context):
        d = getattr(ctx, campo_dados)
        if d and not d.get("source"):
            return missing(ctx, nome, "resposta da fonte sem identificação de origem (não verificável)")
        return fn(ctx)
    v2.__name__ = fn.__name__ + "_v2"
    return v2


def carteira_inconsistente(ctx: Context) -> str | None:
    faltam = [s for s in ctx.portfolio.positions if s not in ctx.quotes]
    if faltam:
        return f"posição sem cotação: {', '.join(faltam)}"
    patrimonio = ctx.portfolio.cash + sum(q * ctx.quotes[s].price for s, q in ctx.portfolio.positions.items())
    return "patrimônio zero ou negativo" if patrimonio <= 0 else None


def _carteira_valida(fn, nome: str):
    def v2(ctx: Context):
        motivo = carteira_inconsistente(ctx)
        return missing(ctx, nome, f"carteira inconsistente: {motivo}") if motivo else fn(ctx)
    v2.__name__ = fn.__name__ + "_v2"
    return v2


USAM_CANDLES = ("atlas", "vision", "trend", "volume", "levels", "einstein", "chronos", "multiverse", "neural")


def flow_v2(ctx: Context):
    """FLOW endurecido (24-P): livro com valores não numéricos, NaN, negativos ou cruzado vira 'sem_dados' honesto, nunca exceção."""
    from palacio.orchestrator.analysts import missing
    try:
        for lado in ("bids", "asks"):
            for p, q in (ctx.book or {}).get(lado, []):
                if not (math.isfinite(float(p)) and math.isfinite(float(q)) and float(p) > 0 and float(q) >= 0):
                    return missing(ctx, "FLOW", "livro de ofertas com valores inválidos")
    except (TypeError, ValueError):
        return missing(ctx, "FLOW", "livro de ofertas ilegível (valores não numéricos)")
    return A.flow(ctx)


def funcoes_v2() -> dict:
    """Mapa nome -> função endurecida (SENTINEL/ORACLE/PULSE trocados; agentes de candles envolvidos)."""
    out = {n.upper(): endurecer(getattr(A, n)) for n in USAM_CANDLES}
    out["LEVIATHAN"] = _exige_fonte(A.leviathan, "onchain", "LEVIATHAN")
    out["MACRO"] = _exige_fonte(A.macro, "macro", "MACRO")
    for n in ("guardian", "capital", "shield"):
        out[n.upper()] = _carteira_valida(getattr(A, n), n.upper())
    out["FLOW"] = flow_v2
    out["SENTINEL"] = sentinel_v2
    out["ORACLE"] = oracle_regras_v2
    out["PULSE"] = pulse_v2
    return out
