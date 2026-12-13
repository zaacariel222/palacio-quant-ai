"""Agentes que trabalham com cálculo (sem IA). Cada função devolve um AgentReport."""
import math
from dataclasses import dataclass, field
from datetime import datetime

from palacio.backtest.engine import run_backtest, sma_cross
from palacio.data.binance import Candle, find_gaps
from palacio.quant.indicators import atr, rsi, sma
from palacio.quant.monte_carlo import monte_carlo
from palacio.risk.engine import Portfolio
from palacio.risk.limits import RiskLimits
from palacio.schemas import Action, AgentReport, Evidence, Kind, Quote


@dataclass
class Context:
    symbol: str
    interval: str
    candles: list[Candle]
    quotes: dict[str, Quote]
    source: str
    now: datetime
    portfolio: Portfolio
    limits: RiskLimits
    news: list[dict] = field(default_factory=list)
    social: list[dict] = field(default_factory=list)


def report(ctx: Context, agent: str, summary: str, signal=Action.WAIT, kind=Kind.FACT, **kw):
    evidence = Evidence(statement=summary, source=ctx.source, observed_at=ctx.now, kind=kind)
    return AgentReport(agent=agent, summary=summary, signal=signal, evidence=(evidence,),
                       created_at=ctx.now, **kw)


def missing(ctx, agent, why, status="sem_dados"):
    return AgentReport(agent=agent, summary=why, status=status, uncertainties=(why,),
                       created_at=ctx.now)


def _closes(ctx):
    return [c.close for c in ctx.candles]


def _returns(ctx):
    closes = _closes(ctx)
    return [b / a - 1 for a, b in zip(closes, closes[1:])]


def atlas(ctx):
    closes = _closes(ctx)
    if len(closes) < 25:
        return missing(ctx, "ATLAS", "menos de 25 candles")
    change = (closes[-1] / closes[-25] - 1) * 100
    spread = atr([c.high for c in ctx.candles], [c.low for c in ctx.candles], closes)
    return report(ctx, "ATLAS", f"{ctx.symbol}: preço {closes[-1]}, variação em 24 candles "
                  f"{change:.2f}%, ATR {spread / closes[-1] * 100:.2f}%")


def vision(ctx):
    if len(ctx.candles) < 2:
        return missing(ctx, "VISION", "sem candles suficientes")
    prev, last = ctx.candles[-2:]
    pattern = "sem padrão reconhecido"
    if prev.close < prev.open and last.close > prev.open and last.open <= prev.close:
        pattern = "engolfo de alta"
    elif prev.close > prev.open and last.close < prev.open and last.open >= prev.close:
        pattern = "engolfo de baixa"
    return report(ctx, "VISION", pattern)


def trend(ctx):
    closes = _closes(ctx)
    fast, slow = sma(closes, 10), sma(closes, 30)
    if slow is None:
        return missing(ctx, "TREND", "menos de 30 candles")
    signal = Action.BUY if fast > slow else Action.SELL if fast < slow else Action.WAIT
    long = sma(closes, 100)
    note = () if long is None or (closes[-1] >= long) == (signal is Action.BUY) else (
        "tendência curta diverge da média de 100",)
    return report(ctx, "TREND", f"SMA10={fast:.4f} SMA30={slow:.4f}", signal, objections=note)


def volume(ctx):
    average = sma([c.volume for c in ctx.candles[:-1]], 20)
    if not average:
        return missing(ctx, "VOLUME", "sem histórico de volume")
    ratio = ctx.candles[-1].volume / average
    note = ("volume abaixo da média",) if ratio < 1 else ()
    return report(ctx, "VOLUME", f"volume {ratio:.2f}x a média de 20", objections=note)


def levels(ctx):
    if len(ctx.candles) < 21:
        return missing(ctx, "LEVELS", "menos de 21 candles")
    window = ctx.candles[-21:-1]
    high, low = max(c.high for c in window), min(c.low for c in window)
    close = ctx.candles[-1].close
    state = "rompimento" if close > high else "perda de suporte" if close < low else "dentro da faixa"
    return report(ctx, "LEVELS", f"suporte {low}, resistência {high}: {state}")


def einstein(ctx):
    r = _returns(ctx)
    if len(r) < 30:
        return missing(ctx, "EINSTEIN", "menos de 30 retornos")
    mean = sum(r) / len(r)
    std = math.sqrt(sum((x - mean) ** 2 for x in r) / (len(r) - 1))
    if std == 0:
        return missing(ctx, "EINSTEIN", "retornos sem variação")
    t = mean / (std / math.sqrt(len(r)))
    verdict = "não significativo" if abs(t) < 1.96 else "significativo a ~5% (supondo independência)"
    return report(ctx, "EINSTEIN", f"retorno médio {mean * 100:.4f}%, t={t:.2f}: {verdict}")


def chronos(ctx):
    if len(ctx.candles) < 100:
        return missing(ctx, "CHRONOS", "menos de 100 candles")
    m = run_backtest(ctx.candles, sma_cross(10, 30), ctx.interval).metrics
    return report(ctx, "CHRONOS", f"SMA 10/30 na janela: retorno {m['return_pct']:.2f}% vs comprar e "
                  f"manter {m['buy_hold_return_pct']:.2f}%, {m['trades']} operações",
                  kind=Kind.HYPOTHESIS, uncertainties=("dentro da amostra; não prevê o futuro",))


def multiverse(ctx):
    trades = run_backtest(ctx.candles, sma_cross(10, 30), ctx.interval).trades if len(ctx.candles) >= 100 else []
    if len(trades) < 10:
        return missing(ctx, "MULTIVERSE", f"apenas {len(trades)} operações; mínimo de 10")
    r = monte_carlo([t.return_pct for t in trades], simulations=10_000, seed=0)
    return report(ctx, "MULTIVERSE", f"prob. estimada de perda {r['probability_of_loss']:.1%}; "
                  f"p5 {r['final_return_pct']['p5']:.2f}%; drawdown p95 {r['max_drawdown_pct']['p95']:.2f}%",
                  kind=Kind.PREDICTION, uncertainties=(r["assumptions"]["limitations"],))


def _equity(ctx):
    return ctx.portfolio.cash + sum(q * ctx.quotes[s].price for s, q in ctx.portfolio.positions.items())


def guardian(ctx):
    equity, peak = _equity(ctx), ctx.portfolio.peak_equity
    drawdown = (peak - equity) / peak * 100 if peak > equity else 0
    note = ("drawdown no limite",) if drawdown >= ctx.limits.max_drawdown_pct else ()
    return report(ctx, "GUARDIAN", f"patrimônio {equity:.2f}, drawdown {drawdown:.2f}%", objections=note)


def capital(ctx):
    exposure = (_equity(ctx) - ctx.portfolio.cash) / _equity(ctx) * 100
    return report(ctx, "CAPITAL", f"exposição {exposure:.2f}% em {len(ctx.portfolio.positions)} ativo(s)")


def shield(ctx):
    held = ctx.portfolio.positions.get(ctx.symbol)
    if not held:
        return report(ctx, "SHIELD", f"sem posição em {ctx.symbol}")
    pnl = (ctx.quotes[ctx.symbol].price / ctx.portfolio.avg_cost[ctx.symbol] - 1) * 100
    return report(ctx, "SHIELD", f"posição em {ctx.symbol}: {pnl:.2f}% sobre o custo")


def sentinel(ctx):
    problems = []
    if find_gaps(ctx.candles[-200:], ctx.interval):
        problems.append("lacunas nos candles")
    for symbol, quote in ctx.quotes.items():
        if (ctx.now - quote.observed_at).total_seconds() > ctx.limits.max_data_age_seconds:
            problems.append(f"cotação de {symbol} atrasada")
    return report(ctx, "SENTINEL", "; ".join(problems) or "dados íntegros",
                  objections=tuple(problems))


def leviathan(ctx):
    return missing(ctx, "LEVIATHAN", "fonte on-chain não integrada", "nao_implementado")


def macro(ctx):
    return missing(ctx, "MACRO", "fonte macroeconômica não integrada", "nao_implementado")


def flow(ctx):
    return missing(ctx, "FLOW", "livro de ofertas não integrado", "nao_implementado")


def neural(ctx):
    return missing(ctx, "NEURAL", "nenhum modelo preditivo treinado e validado", "nao_implementado")


ANALYSTS = (atlas, leviathan, macro, vision, trend, volume, flow, levels, einstein, chronos,
            multiverse, neural, guardian, capital, shield, sentinel)
