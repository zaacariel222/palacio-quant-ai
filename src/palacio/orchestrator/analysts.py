"""Agentes que trabalham com cálculo (sem IA). Cada função devolve um AgentReport."""
import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

from palacio.backtest.engine import run_backtest, sma_cross
from palacio.data.binance import Candle, find_gaps
from palacio.quant.indicators import adx, atr, bollinger, fibonacci, macd, obv, rsi, sma, vwap
from palacio.quant.monte_carlo import market_scenarios, monte_carlo
from palacio.quant.neural import MIN_CANDLES, logistic_baseline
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
    peers: dict[str, dict[int, float]] = field(default_factory=dict)  # símbolo -> {open_time: fechamento}
    book: dict | None = None  # {"bids": [[preço, qtd]], "asks": [...]}
    onchain: dict | None = None
    macro: dict | None = None
    refresh: Callable | None = None  # () -> (cotações atuais, agora); usado antes de executar


def report(ctx: Context, agent: str, summary: str, signal=Action.WAIT, kind=Kind.FACT, source=None, **kw):
    evidence = Evidence(statement=summary, source=source or ctx.source, observed_at=ctx.now, kind=kind)
    return AgentReport(agent=agent, summary=summary, signal=signal, evidence=(evidence,),
                       created_at=ctx.now, **kw)


def missing(ctx, agent, why, status="sem_dados"):
    return AgentReport(agent=agent, summary=why, status=status, uncertainties=(why,),
                       created_at=ctx.now)


_MEMO: dict = {}
_MEMO_MAX = 32


def _memo(nome, ctx, calcular):
    """Economia (Missão 4): cálculo PURO e determinístico (semente fixa) sobre os mesmos candles não se repete.
    Chave = nome + intervalo + todos os campos de todos os candles (candle revisado = chave nova = recalcula).
    Nenhuma decisão muda: devolve exatamente o que `calcular()` devolveria."""
    chave = (nome, ctx.interval, tuple((c.open_time, c.open, c.high, c.low, c.close, c.volume) for c in ctx.candles))
    if chave in _MEMO:
        return _MEMO[chave]
    valor = calcular()
    if len(_MEMO) >= _MEMO_MAX:
        _MEMO.pop(next(iter(_MEMO)), None)
    _MEMO[chave] = valor
    return valor


def _backtest_sma(ctx):
    return _memo("bt_sma10_30", ctx, lambda: run_backtest(ctx.candles, sma_cross(10, 30), ctx.interval))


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
    text = (f"{ctx.symbol}: preço {closes[-1]}, variação em 24 candles "
            f"{change:.2f}%, ATR {spread / closes[-1] * 100:.2f}%")
    mine = {c.open_time: c.close for c in ctx.candles}
    for symbol, series in ctx.peers.items():
        value = _correlation(mine, series)
        if value is not None:
            text += f", correlação com {symbol} {value:.2f}"
    quality = data_quality(ctx)
    text += (f". Qualidade: {quality['lacunas']} lacuna(s), {quality['volume_zero']} candle(s) sem volume, "
             f"{quality['ohlc_incoerente']} incoerente(s)")
    problems = tuple(f"{k}: {v}" for k, v in quality.items() if v and k != "candles")
    return report(ctx, "ATLAS", text, uncertainties=problems)


def data_quality(ctx) -> dict:
    """Consolidação e qualidade dos dados de mercado recebidos (ATLAS). Só conta; quem protege é o SENTINEL."""
    candles = ctx.candles
    return {"candles": len(candles), "lacunas": len(find_gaps(candles, ctx.interval)),
            "volume_zero": sum(1 for c in candles if c.volume == 0),
            "ohlc_incoerente": sum(1 for c in candles if c.high < max(c.open, c.close) or c.low > min(c.open, c.close)
                                   or c.low <= 0)}


def _correlation(a: dict, b: dict) -> float | None:
    times = sorted(set(a) & set(b))
    pairs = [(a[t] / a[p] - 1, b[t] / b[p] - 1) for p, t in zip(times, times[1:])]
    if len(pairs) < 30:
        return None
    x, y = zip(*pairs)
    mx, my = sum(x) / len(x), sum(y) / len(y)
    norm = math.sqrt(sum((v - mx) ** 2 for v in x) * sum((v - my) ** 2 for v in y))
    return sum((i - mx) * (j - my) for i, j in zip(x, y)) / norm if norm else None


def vision(ctx):
    if len(ctx.candles) < 2:
        return missing(ctx, "VISION", "sem candles suficientes")
    prev, last = ctx.candles[-2:]
    pattern = "sem padrão reconhecido"
    if prev.close < prev.open and last.close > prev.open and last.open <= prev.close:
        pattern = "engolfo de alta"
    elif prev.close > prev.open and last.close < prev.open and last.open >= prev.close:
        pattern = "engolfo de baixa"
    closes = _closes(ctx)
    momentum, strength = macd(closes), rsi(closes)
    if momentum and strength is not None:
        pattern += f"; RSI {strength:.1f}; histograma MACD {momentum['histogram']:.4f}"
    bands = bollinger(closes)
    if bands:
        pattern += f"; Bollinger {bands['lower']:.4f}-{bands['upper']:.4f}"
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
    text = f"SMA10={fast:.4f} SMA30={slow:.4f}"
    strength = adx([c.high for c in ctx.candles], [c.low for c in ctx.candles], closes)
    if strength is not None:
        text += f" ADX={strength:.1f}"
    return report(ctx, "TREND", text, signal, objections=note)


def volume(ctx):
    average = sma([c.volume for c in ctx.candles[:-1]], 20)
    if not average:
        return missing(ctx, "VOLUME", "sem histórico de volume")
    ratio = ctx.candles[-1].volume / average
    note = ("volume abaixo da média",) if ratio < 1 else ()
    volumes = [c.volume for c in ctx.candles]
    text = f"volume {ratio:.2f}x a média de 20; OBV {obv(_closes(ctx), volumes):.2f}"
    average_price = vwap([c.high for c in ctx.candles], [c.low for c in ctx.candles], _closes(ctx), volumes)
    if average_price:
        text += f"; VWAP(24) {average_price:.4f}"
    return report(ctx, "VOLUME", text, objections=note)


def levels(ctx):
    if len(ctx.candles) < 21:
        return missing(ctx, "LEVELS", "menos de 21 candles")
    window = ctx.candles[-21:-1]
    high, low = max(c.high for c in window), min(c.low for c in window)
    close = ctx.candles[-1].close
    state = "rompimento" if close > high else "perda de suporte" if close < low else "dentro da faixa"
    levels_618 = fibonacci(high, low)["0.618"]
    return report(ctx, "LEVELS", f"suporte {low}, resistência {high}, Fibonacci 61,8% {levels_618:.4f}: {state}")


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
    m = _backtest_sma(ctx).metrics
    return report(ctx, "CHRONOS", f"SMA 10/30 na janela: retorno {m['return_pct']:.2f}% vs comprar e "
                  f"manter {m['buy_hold_return_pct']:.2f}%, {m['trades']} operações",
                  kind=Kind.HYPOTHESIS, uncertainties=("dentro da amostra; não prevê o futuro",))


def multiverse(ctx):
    trades = _backtest_sma(ctx).trades if len(ctx.candles) >= 100 else []
    if len(trades) < 10:
        if len(ctx.candles) < 50:
            return missing(ctx, "MULTIVERSE", "histórico insuficiente")
        s = _memo("mc_cenarios", ctx, lambda: market_scenarios(_closes(ctx)))
        return report(ctx, "MULTIVERSE", f"cenários de preço em 24 candles: p1 {s['p1']:.2f}%, p99 "
                      f"{s['p99']:.2f}%, prob. de queda {s['probability_of_loss']:.1%}",
                      kind=Kind.PREDICTION, uncertainties=(s["assumptions"]["limitations"],))
    r = _memo("mc_trades", ctx, lambda: monte_carlo([t.return_pct for t in trades], simulations=10_000, seed=0))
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
    d = ctx.onchain
    if not d:
        return missing(ctx, "LEVIATHAN", "fonte on-chain indisponível")
    parts = []
    if "transactions_24h" in d:
        parts.append(f"rede Bitcoin em 24h: {d['transactions_24h']} transações, {d['btc_sent_24h']:.0f} BTC movimentados")
    if "taxa_1h_sat_vb" in d:
        parts.append(f"taxa para 1 h {d['taxa_1h_sat_vb']:.0f} sat/vB (rápida {d['taxa_rapida_sat_vb']:.0f})")
    return report(ctx, "LEVIATHAN", "; ".join(parts), source=d["source"], mode="regras",
                  uncertainties=("fluxo de corretoras exige fonte paga; não estimado",
                                 "dado descritivo: transações on-chain não melhoraram previsões na Fase 06.2"))


def macro(ctx):
    d = ctx.macro
    if not d:
        return missing(ctx, "MACRO", "fonte macroeconômica indisponível")
    parts = []
    if "cpi_yoy_pct" in d:
        parts.append(f"inflação dos EUA em 12 meses {d['cpi_yoy_pct']}% ({d['cpi_month']})")
    if "bills_avg_pct" in d:
        parts.append(f"juro médio das Treasury Bills {d['bills_avg_pct']}% ({d['treasury_date']})")
    if "fomc_proxima_inicio" in d:
        parts.append(f"próxima reunião do FOMC {d['fomc_proxima_inicio']} a {d['fomc_proxima_fim']} "
                     f"(em {d['fomc_dias_ate']} dia(s){', com projeções' if d['fomc_com_projecoes'] else ''})")
    return report(ctx, "MACRO", "; ".join(parts) or "indicadores parciais", source=d["source"], mode="regras",
                  uncertainties=("inflação mensal; calendário cobre só o FOMC (sem CPI/emprego)",))


def flow(ctx):
    if not ctx.book or not ctx.book.get("bids") or not ctx.book.get("asks"):
        return missing(ctx, "FLOW", "livro de ofertas indisponível")
    bids = [(float(p), float(q)) for p, q in ctx.book["bids"]]
    asks = [(float(p), float(q)) for p, q in ctx.book["asks"]]
    best_bid, best_ask = max(p for p, _ in bids), min(p for p, _ in asks)
    bid_volume, ask_volume = sum(q for _, q in bids), sum(q for _, q in asks)
    if best_bid <= 0 or best_ask < best_bid or bid_volume + ask_volume <= 0:
        return missing(ctx, "FLOW", "livro de ofertas inconsistente")
    spread = (best_ask - best_bid) / best_bid * 100
    imbalance = (bid_volume - ask_volume) / (bid_volume + ask_volume)
    return report(ctx, "FLOW", f"spread {spread:.4f}%, desequilíbrio do livro {imbalance:+.2f}")


def neural(ctx):
    if len(ctx.candles) < MIN_CANDLES:
        return missing(ctx, "NEURAL", f"menos de {MIN_CANDLES} candles")
    r = _memo("neural", ctx, lambda: logistic_baseline(_closes(ctx)))
    edge = r["test_accuracy"] > r["majority_baseline_accuracy"]
    return report(ctx, "NEURAL", f"logística: acerto no teste {r['test_accuracy']:.1%} (base "
                  f"{r['majority_baseline_accuracy']:.1%}), prob. de alta {r['next_up_probability']:.1%}",
                  kind=Kind.PREDICTION, uncertainties=(
                      "não calibrada" if edge else "não supera a referência; não usar",
                      "modelos experimentais da Fase 06.2 rejeitados (Holm 1,0); sem autoridade na decisão"))


def oracle(ctx):
    """Triagem por regras, usada quando há manchetes mas nenhuma IA conectada."""
    counts: dict[str, int] = {}
    for item in ctx.news:
        counts[item["category"]] = counts.get(item["category"], 0) + 1
    latest = ctx.news[0]
    text = (f"{len(ctx.news)} manchetes em 24h ({', '.join(f'{k}: {v}' for k, v in counts.items())}); "
            f"mais recente ({latest['source']}): {latest['title']}")
    return report(ctx, "ORACLE", text, source=latest["url"], mode="regras",
                  uncertainties=("triagem por palavras-chave, sem interpretação de conteúdo",))


def pulse(ctx):
    d = ctx.social[0]
    return report(ctx, "PULSE", f"{d['indicator']}: {d['value']}/100 ({d['classification']})",
                  source=d["source"], mode="regras",
                  uncertainties=("um único índice agregado; redes sociais não são lidas",
                                 "sem poder preditivo para 7 dias em 2018–2026 (Fase 06, p de Holm 0,986)"))


ANALYSTS = (atlas, leviathan, macro, vision, trend, volume, flow, levels, einstein, chronos,
            multiverse, neural, guardian, capital, shield, sentinel)
