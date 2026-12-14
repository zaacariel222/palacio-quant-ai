"""Ambiente de demonstracao — Quant Research Lab, Fase 05.2 (W5).

DEMONSTRACAO — DADOS SINTETICOS, NAO E RESULTADO DE MERCADO.

Modulo separado do backend oficial: nao importa nada de
``src/palacio``, nao le o repositorio, nao usa dados do repositorio,
nao simula conexao com a Binance ao vivo, nao opera, nao usa dinheiro
real. Python puro (stdlib), sem rede, sem credenciais.

O que mostra, sobre dados sinteticos deterministicos (seed fixa,
passeio aleatorio geometrico):
1. A Quant Arena: 3 estrategias simples sobre a mesma serie sintetica
   (buy-and-hold, cruzamento de medias SMA10/30, so-WAIT), com custos
   de 0,1% de taxa + 0,05% de slippage por operacao — os mesmos custos
   da arena da Fase 05.
2. Os 8 especialistas (SHERLOCK, DARWIN, ARGUS, TEMPEST, REGIME,
   VALIDATOR, COST, JUDGE): papeis e veredictos sinteticos sobre o
   mesmo experimento.
3. O diagnostico WAIT: contagem de decisoes WAIT sinteticas por motivo.

Toda saida (texto e dicionario) carrega o rotulo explicito
``DEMONSTRACAO — DADOS SINTETICOS, NAO E RESULTADO DE MERCADO``.
Nenhum numero aqui e rentabilidade, previsao ou recomendacao.
"""

from __future__ import annotations

import math
import random
from typing import Optional

LABEL = "DEMONSTRACAO — DADOS SINTETICOS, NAO E RESULTADO DE MERCADO"

FEE_RATE = 0.001       # 0,1% por operacao (mesmo custo da arena, Fase 05)
SLIPPAGE_RATE = 0.0005  # 0,05% por operacao
INITIAL_CASH = 10_000.0  # USDT virtuais, valor de configuracao da arena

SPECIALISTS = [
    ("25 SHERLOCK", "Investigar perdas e anomalias nos registos"),
    ("26 DARWIN", "Evolucao e selecao de estrategias por walk-forward"),
    ("27 ARGUS", "Vigilancia de dados: lacunas, atraso, duplicacao"),
    ("28 TEMPEST", "Cenarios de estresse e choques"),
    ("29 REGIME", "Classificacao de regime de mercado"),
    ("30 VALIDATOR", "Validacao fora da amostra e significancia"),
    ("31 COST", "Custos: taxas, slippage, spread, IA"),
    ("32 JUDGE", "Julgamento final e recomendacao com evidencia"),
]


def generate_prices(n: int = 252, start: float = 100.0, seed: int = 42,
                    drift: float = 0.0, volatility: float = 0.02) -> list[float]:
    """Serie sintetica deterministica (passeio aleatorio geometrico).

    A mesma seed produz sempre a mesma serie. Nao e dado real, nao e
    preco de mercado, nao serve para concluir nada sobre rentabilidade.
    """
    if n < 2:
        raise ValueError("n deve ser >= 2")
    if start <= 0 or volatility < 0:
        raise ValueError("start > 0 e volatility >= 0")
    rng = random.Random(seed)
    prices = [float(start)]
    for _ in range(n - 1):
        prices.append(prices[-1] * math.exp(rng.gauss(drift, volatility)))
    return prices


def _sma(values: list[float], period: int) -> list[Optional[float]]:
    out: list[Optional[float]] = [None] * len(values)
    for i in range(period - 1, len(values)):
        out[i] = sum(values[i - period + 1:i + 1]) / period
    return out


def _run_strategy(prices: list[float], signals: list[int]) -> dict:
    """Executa sinais sinteticos (+1 comprado, 0 fora) com custos.

    ``signals[i]`` e a posicao desejada apos o fecho ``i``; a ordem
    executa no fecho seguinte (latencia de 1 periodo, como o backtest
    da Fase 05). Devolve metricas sinteticas — nao e resultado real.
    """
    cash, position = INITIAL_CASH, 0.0
    trades = 0
    equity = [INITIAL_CASH]
    for i in range(len(prices) - 1):
        desired = signals[i]
        price = prices[i + 1]
        if desired == 1 and position == 0:
            qty = cash / (price * (1 + FEE_RATE + SLIPPAGE_RATE))
            cash -= qty * price * (1 + FEE_RATE + SLIPPAGE_RATE)
            position = qty
            trades += 1
        elif desired == 0 and position > 0:
            cash += position * price * (1 - FEE_RATE - SLIPPAGE_RATE)
            position = 0.0
            trades += 1
        equity.append(cash + position * price)
    final = equity[-1]
    peak, max_dd = equity[0], 0.0
    for value in equity:
        peak = max(peak, value)
        max_dd = max(max_dd, (peak - value) / peak if peak else 0.0)
    return {
        "final_equity": round(final, 2),
        "net_return_pct": round((final / INITIAL_CASH - 1) * 100, 2),
        "trades": trades,
        "max_drawdown_pct": round(max_dd * 100, 2),
    }


def arena_demo(prices: list[float]) -> dict:
    """Tres estrategias sinteticas sobre a mesma serie sintetica."""
    n = len(prices)
    sma10, sma30 = _sma(prices, 10), _sma(prices, 30)
    trend_signals = [1 if (sma10[i] is not None and sma30[i] is not None
                           and sma10[i] > sma30[i]) else 0
                     for i in range(n)]
    return {
        "buy_and_hold": _run_strategy(prices, [1] * n),
        "sma_crossover_10_30": _run_strategy(prices, trend_signals),
        "wait_only": _run_strategy(prices, [0] * n),
    }


def specialists_demo(prices: list[float]) -> list[dict]:
    """Veredictos sinteticos dos 8 especialistas sobre a serie."""
    returns = [(prices[i + 1] / prices[i] - 1) for i in range(len(prices) - 1)]
    mean = sum(returns) / len(returns)
    var = sum((r - mean) ** 2 for r in returns) / max(len(returns) - 1, 1)
    vol = math.sqrt(var)
    n_up = sum(1 for r in returns if r > 0)
    regime = ("alta" if prices[-1] > prices[0] * 1.05 else
              "baixa" if prices[-1] < prices[0] * 0.95 else "range")
    verdicts = {
        "25 SHERLOCK": "nenhuma anomalia sintetica detetada na serie",
        "26 DARWIN": "SMA10/30 nao e selecionada: sem vantagem fora da "
                     "amostra neste experimento sintetico",
        "27 ARGUS": "serie sintetica completa: %d pontos, sem lacunas" % len(prices),
        "28 TEMPEST": "volatilidade diaria sintetica: %.2f%%" % (vol * 100),
        "29 REGIME": "regime sintetico classificado: %s" % regime,
        "30 VALIDATOR": "amostra sintetica insuficiente para afirmar "
                        "vantagem estatistica (n=%d periodos)" % len(prices),
        "31 COST": "custo de ida-e-volta sintetico: %.2f%% por operacao"
                   % ((FEE_RATE + SLIPPAGE_RATE) * 2 * 100),
        "32 JUDGE": "sem vencedor: nenhuma estrategia sintetica "
                    "demonstra vantagem; WAIT permanece valido",
    }
    return [{"name": name, "role": role,
             "verdict": verdicts[name],
             "note": "veredicto sintetico; " + LABEL}
            for name, role in SPECIALISTS]


def wait_diagnosis_demo(prices: list[float]) -> dict:
    """Diagnostico WAIT sintetico: motivos de WAIT por regra simples.

    Regras sinteticas (espelham a logica descrita na Fase 05, sem usar
    o codigo do backend): WAIT quando SMA10 <= SMA30 (sem tendencia),
    quando o volume sintetico esta abaixo da media, ou quando a
    volatilidade do dia excede o limite sintetico de 8%.
    """
    sma10, sma30 = _sma(prices, 10), _sma(prices, 30)
    rng = random.Random(7)
    volumes = [rng.uniform(0.5, 1.5) for _ in prices]
    avg_vol = sum(volumes) / len(volumes)
    reasons: dict[str, int] = {}
    total = 0
    for i in range(30, len(prices)):
        total += 1
        daily_vol = abs(prices[i] / prices[i - 1] - 1)
        if sma10[i] is not None and sma30[i] is not None \
                and sma10[i] <= sma30[i]:
            reason = "sem tendencia (SMA10 <= SMA30)"
        elif volumes[i] < avg_vol:
            reason = "volume abaixo da media"
        elif daily_vol > 0.08:
            reason = "volatilidade acima de 8%"
        else:
            continue  # nao e WAIT: ha sinal sintetico
        reasons[reason] = reasons.get(reason, 0) + 1
    waits = sum(reasons.values())
    return {
        "periods_evaluated": total,
        "wait_count": waits,
        "wait_rate_pct": round(waits / total * 100, 1) if total else None,
        "reasons": reasons,
        "note": ("WAIT sintetico por regras; nao mede o sistema oficial. "
                 + LABEL),
    }


def run_demo(seed: int = 42, n: int = 252) -> dict:
    """Corre a demonstracao completa e devolve o resultado rotulado."""
    prices = generate_prices(n=n, seed=seed)
    return {
        "label": LABEL,
        "seed": seed,
        "periods": n,
        "arena": arena_demo(prices),
        "specialists": specialists_demo(prices),
        "wait_diagnosis": wait_diagnosis_demo(prices),
        "disclaimer": (LABEL + ". Nenhum numero aqui e resultado de "
                       "mercado, rentabilidade, previsao ou recomendacao."),
    }


def render_text(result: dict) -> str:
    """Renderiza a demonstracao como texto, com o rotulo em toda saida."""
    lines = [LABEL, "",
             "Quant Arena (sintetica, seed=%s, %s periodos):"
             % (result["seed"], result["periods"])]
    for name, metrics in result["arena"].items():
        lines.append("  %-20s retorno liquido %s%% | trades %s | "
                     "drawdown max. %s%%" % (
                         name, metrics["net_return_pct"],
                         metrics["trades"], metrics["max_drawdown_pct"]))
    lines.append("")
    lines.append("8 especialistas (veredictos sinteticos):")
    for spec in result["specialists"]:
        lines.append("  %s — %s: %s" % (spec["name"], spec["role"],
                                        spec["verdict"]))
    lines.append("")
    wait = result["wait_diagnosis"]
    lines.append("Diagnostico WAIT (sintetico): %s WAIT em %s periodos "
                 "(%s%%)" % (wait["wait_count"], wait["periods_evaluated"],
                             wait["wait_rate_pct"]))
    for reason, count in sorted(wait["reasons"].items(),
                                key=lambda kv: -kv[1]):
        lines.append("  %s: %s" % (reason, count))
    lines.append("")
    lines.append(result["disclaimer"])
    lines.append(LABEL)
    return "\n".join(lines)


def main() -> int:
    print(render_text(run_demo()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
