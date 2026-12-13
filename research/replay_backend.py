"""Replay do backend em modo de regras (PALACIO_RULES_FALLBACK=1) sobre candles reais da Binance.

Usa as funções de produção sem alterá-las: os analistas trend, volume, sentinel e guardian
(orchestrator/analysts.py), a decisão por regras de Pipeline.decide, o RiskEngine.check com
config/risk_limits.yaml e a mesma conta de preço, taxa e custo médio de SimulatedBroker._project.
O stop/alvo (SimulatedBroker.protect) é avaliado com a máxima/mínima do candle seguinte;
se os dois forem atingidos no mesmo candle, conta o stop. Sem IA: nenhuma chamada externa.

Modo padrão (sem PALACIO_RULES_FALLBACK) nunca opera: o MAGNUS fica "desconectado" e a ação é WAIT.

Uso: python research/replay_backend.py <BTCUSDT_1h.csv> <ETHUSDT_1h.csv> <saida.json> [--teste-final]
"""
import copy
import json
import sys
from datetime import datetime, timedelta, timezone
from decimal import ROUND_DOWN, Decimal
from pathlib import Path

from palacio.data.binance import Candle
from palacio.orchestrator.analysts import Context, guardian, sentinel, trend, volume
from palacio.risk.engine import Portfolio, RiskEngine
from palacio.risk.limits import load_limits
from palacio.quant.indicators import atr
from palacio.schemas import Action, Decision, Kind, Quote

ROOT = Path(__file__).resolve().parents[1]
HOUR = 3_600_000
WINDOW = 300  # service._candles carrega 300 candles
FEE, SLIP = Decimal("0.001"), Decimal("0.0005")  # SimulatedBroker: fee_pct 0.1, slippage_pct 0.05
SEGMENTS = {
    "desenvolvimento": (datetime(2022, 1, 1, tzinfo=timezone.utc), datetime(2024, 7, 1, tzinfo=timezone.utc)),
    "validacao": (datetime(2024, 7, 1, tzinfo=timezone.utc), datetime(2025, 7, 1, tzinfo=timezone.utc)),
}
FINAL = {"teste_final": (datetime(2025, 7, 1, tzinfo=timezone.utc), datetime(2026, 12, 12, tzinfo=timezone.utc))}


def load(path):
    rows = Path(path).read_text("utf-8").strip().splitlines()[1:]
    out = []
    for line in rows:
        t, o, h, l, c, v = line.split(",")
        out.append(Candle(open_time=int(t), open=float(o), high=float(h), low=float(l), close=float(c), volume=float(v)))
    return out


def at(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)


def quote(symbol, window, price, now):
    closes = [c.close for c in window]
    tr = atr([c.high for c in window], [c.low for c in window], closes)
    vol = Decimal(str(round(tr / closes[-1] * 100, 4))) if tr is not None else None
    return Quote(symbol=symbol, price=Decimal(str(price)), volatility_pct=vol, observed_at=now, source="replay")


def fill(p: Portfolio, symbol, side, qty, reference: Decimal, now):
    """Mesma conta de SimulatedBroker._project."""
    buying = side == "BUY"
    price = reference * (1 + SLIP if buying else 1 - SLIP)
    fee = qty * price * FEE
    held, realized = p.positions.get(symbol, Decimal(0)), None
    if buying:
        total = qty * price + fee
        p.cash -= total
        p.avg_cost[symbol] = (held * p.avg_cost.get(symbol, Decimal(0)) + total) / (held + qty)
        p.positions[symbol] = held + qty
        p.last_buy_at[symbol] = now
    else:
        proceeds = qty * price - fee
        p.cash += proceeds
        realized = proceeds - qty * p.avg_cost[symbol]
        if realized < 0:
            p.consecutive_losses += 1
            p.last_loss_at = now
        else:
            p.consecutive_losses = 0
        for table in (p.positions, p.avg_cost):
            table.pop(symbol, None)
    return price, fee, realized


def replay(symbol, candles, start, end, limits, mode="regras"):
    engine = RiskEngine(limits)
    p = Portfolio(cash=Decimal(10000), peak_equity=Decimal(10000), day_start_equity=Decimal(10000))
    first = next(i for i, c in enumerate(candles) if at(c.open_time) >= start)
    last = next((i for i, c in enumerate(candles) if at(c.open_time) >= end), len(candles)) - 1
    trades, equity, decisions, vetoes = [], [], {}, {}
    open_trade = None

    def exit_(i, ref, reason, now):
        nonlocal open_trade
        qty = p.positions[symbol]
        cost = p.avg_cost[symbol]
        price, fee, realized = fill(p, symbol, "SELL", qty, Decimal(str(ref)), now)
        gross = (Decimal(str(ref)) - open_trade["ref"]) * qty
        trades.append({**{k: v for k, v in open_trade.items() if k != "ref"}, "saida": now.isoformat()[:16],
                       "motivo_saida": reason, "preco_saida_ref": float(ref), "preco_saida_exec": float(price),
                       "bruto": float(gross), "taxas": float(open_trade["taxa_entrada"] + float(fee)),
                       "liquido": float(realized), "liquido_pct": float(realized / (qty * cost) * 100)})
        open_trade = None

    for i in range(first, last + 1):
        bar = candles[i]
        now = at(bar.open_time + HOUR)
        # proteção automática durante o candle (níveis sobre o custo médio, que já inclui a taxa)
        if symbol in p.positions and i > first:
            cost = p.avg_cost[symbol]
            stop = cost * (1 - limits.stop_loss_pct / 100)
            take = cost * (1 + limits.take_profit_pct / 100)
            o, h, l = (Decimal(str(x)) for x in (bar.open, bar.high, bar.low))
            mid = at(bar.open_time + HOUR // 2)
            if o <= stop:
                exit_(i, o, "stop (abertura além do stop)", at(bar.open_time))
            elif o >= take:
                exit_(i, o, "alvo", at(bar.open_time))
            elif l <= stop:
                exit_(i, stop, "stop", mid)
            elif h >= take:
                exit_(i, take, "alvo", mid)
        window = candles[i - WINDOW + 1:i + 1]
        q = quote(symbol, window, bar.close, now)
        quotes = {symbol: q}
        # mark(): referência diária e pico
        eq = p.cash + sum(qty * q.price for qty in p.positions.values())
        if p.day != now.date():
            p.day, p.day_start_equity = now.date(), eq
        p.peak_equity = max(p.peak_equity, eq)
        held = p.positions.get(symbol)
        if mode == "padrao":
            action = Action.WAIT  # MAGNUS desconectado
            objections = ()
        else:
            ctx = Context(symbol=symbol, interval="1h", candles=window, quotes=quotes, source="replay",
                          now=now, portfolio=p, limits=limits)
            reps = {f.__name__: f(ctx) for f in (trend, volume, sentinel, guardian)}
            objections = tuple(o for r in reps.values() for o in r.objections)
            signal = reps["trend"].signal
            action = (Action.CLOSE if held and signal is Action.SELL
                      else Action.BUY if not held and signal is Action.BUY and not objections
                      else Action.HOLD if held else Action.WAIT)
            if action is Action.BUY and reps["sentinel"].objections:
                action = Action.WAIT
        decisions[str(action)] = decisions.get(str(action), 0) + 1
        if action is Action.BUY:
            qty = (p.cash * limits.max_position_pct / 100 / 2 / q.price).quantize(Decimal("0.000001"), rounding=ROUND_DOWN)
            facts = tuple(e for r in reps.values() for e in r.evidence if e.kind is Kind.FACT)
            d = Decision(action=action, symbol=symbol, quantity=qty, price=q.price, rationale="regras",
                         evidence=facts, created_at=now, valid_until=now + timedelta(seconds=180))
            r = engine.check(d, p, quotes, now, (FEE + SLIP) * 100)
            if not r.approved:
                for why in r.reasons:
                    vetoes[why] = vetoes.get(why, 0) + 1
            else:
                price, fee, _ = fill(p, symbol, "BUY", qty, q.price, now)
                open_trade = {"entrada": now.isoformat()[:16], "preco_entrada_ref": float(q.price),
                              "preco_entrada_exec": float(price), "quantidade": float(qty),
                              "valor": float(qty * q.price), "taxa_entrada": float(fee), "ref": q.price,
                              "tendencia_sma10_30": "alta", "objecoes_na_entrada": list(objections)}
        elif action is Action.CLOSE and held:
            exit_(i, bar.close, "decisão CLOSE (TREND virou)", now)
        eq = p.cash + sum(qty * q.price for qty in p.positions.values())
        p.peak_equity = max(p.peak_equity, eq)
        equity.append((now.isoformat()[:16], float(eq)))
    if symbol in p.positions:
        exit_(last, Decimal(str(candles[last].close)), "fim do período", at(candles[last].open_time + HOUR))
        equity[-1] = (equity[-1][0], float(p.cash))
    return trades, equity, decisions, vetoes


def summary(trades, equity):
    nets = [t["liquido"] for t in trades]
    wins = [x for x in nets if x > 0]
    losses = [x for x in nets if x <= 0]
    peak, dd = 10000.0, 0.0
    for _, e in equity:
        peak = max(peak, e)
        dd = max(dd, (peak - e) / peak)
    final = equity[-1][1] if equity else 10000.0
    exits = {}
    for t in trades:
        exits[t["motivo_saida"]] = exits.get(t["motivo_saida"], 0) + 1
    return {
        "operacoes": len(trades), "patrimonio_final": final, "resultado_liquido": final - 10000,
        "resultado_bruto": sum(t["bruto"] for t in trades), "taxas": sum(t["taxas"] for t in trades),
        "acerto_pct": len(wins) / len(nets) * 100 if nets else None,
        "expectativa_por_operacao": sum(nets) / len(nets) if nets else None,
        "fator_de_lucro": sum(wins) / -sum(losses) if losses and sum(losses) < 0 else None,
        "drawdown_maximo_pct": dd * 100, "saidas": exits,
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    btc, eth, out = sys.argv[1:4]
    segs = FINAL if "--teste-final" in sys.argv else SEGMENTS
    limits = load_limits(ROOT / "config" / "risk_limits.yaml")
    data = {"BTCUSDT": load(btc), "ETHUSDT": load(eth)}
    result = {"limites": json.loads(limits.model_dump_json()), "segmentos": {}}
    for name, (start, end) in segs.items():
        result["segmentos"][name] = {}
        for symbol, candles in data.items():
            row = {}
            for mode in ("padrao", "regras"):
                trades, equity, decisions, vetoes = replay(symbol, candles, start, end, limits, mode)
                row[mode] = {"resumo": summary(trades, equity), "decisoes": decisions, "vetos_do_risco": vetoes,
                             "operacoes": trades if mode == "regras" else []}
            result["segmentos"][name][symbol] = row
            print(name, symbol, json.dumps(row["regras"]["resumo"], ensure_ascii=False), flush=True)
    Path(out).write_text(json.dumps(result, ensure_ascii=False, indent=1, default=str) + "\n", "utf-8")


if __name__ == "__main__":
    main()
