"""Estratégias de referência da Quant Arena — Python puro, stdlib apenas.

Todas as estratégias recebem a mesma série de preços e retornam sinais
de posição alvo para cada período: 1 = comprado (100% do capital em
posição), 0 = fora do mercado (caixa). Não há alavancagem nem short
nesta versão — decisão deliberada para manter a comparação limpa.

Contrato: ``strategy(prices) -> list[int]`` com o mesmo comprimento de
``prices``. O sinal do índice ``i`` é a posição desejada *após* o
fechamento do período ``i``; a arena executa a mudança no período
seguinte, sem olhar o futuro (sem look-ahead).

Estratégias:
- buy_and_hold: compra no início e segura até o fim.
- sma_crossover (tendência): comprado quando preço > SMA curta e
  SMA curta > SMA longa.
- mean_reversion: comprado quando preço está abaixo da média (desconto),
  fora quando está acima (sobrecompra) — reversão simples por z-score.
- breakout (rompimento / Donchian): comprado quando o preço rompe a
  máxima dos últimos N períodos; fora quando rompe a mínima.
- momentum: comprado quando o preço está acima do preço de N períodos
  atrás (retorno de N períodos > 0).
- volatility: comprado quando a volatilidade realizada curta está
  abaixo da volatilidade longa (regime calmo); fora em regime volátil.
- volume: comprado quando há pico de volume com alta de preço; fora
  quando há pico de volume com queda de preço. Recebe volumes
  sintéticos opcionais; sem volumes, usa volume constante (sem sinal).
- combined (combinada): voto majoritário (2 de 3) entre tendência
  (sma_crossover), momentum e rompimento (breakout).
- wait_only: nunca opera; só caixa. É o controle nulo: qualquer
  estratégia que não supere o caixa, depois de custos, não demonstrou
  vantagem.

Nenhum parâmetro foi otimizado nos dados de teste: todos os valores
padrão (janelas 10/30/20, limiares) foram fixados antes dos
experimentos e são arbitrários — ver SCIENTIFIC_VALIDATION.md.
"""

from __future__ import annotations

import statistics
from typing import Sequence


def _sma(prices: Sequence[float], window: int, end: int) -> float | None:
    """Média simples dos últimos ``window`` preços até ``end`` (inclusivo)."""
    if end + 1 < window:
        return None
    return statistics.fmean(prices[end - window + 1 : end + 1])


def buy_and_hold(prices: Sequence[float]) -> list[int]:
    """Compra no primeiro período e segura até o fim."""
    if not prices:
        return []
    return [1] * len(prices)


def wait_only(prices: Sequence[float]) -> list[int]:
    """Nunca opera: só caixa. Controle nulo da arena."""
    return [0] * len(prices)


def sma_crossover(
    prices: Sequence[float], fast: int = 10, slow: int = 30
) -> list[int]:
    """Comprado quando SMA(fast) > SMA(slow) e preço > SMA(fast)."""
    if fast < 1 or slow <= fast:
        raise ValueError("exige 1 <= fast < slow")
    signals: list[int] = []
    for i in range(len(prices)):
        fast_sma = _sma(prices, fast, i)
        slow_sma = _sma(prices, slow, i)
        if fast_sma is None or slow_sma is None:
            signals.append(0)
        elif fast_sma > slow_sma and prices[i] > fast_sma:
            signals.append(1)
        else:
            signals.append(0)
    return signals


def mean_reversion(
    prices: Sequence[float], window: int = 20, threshold: float = 0.5
) -> list[int]:
    """Reversão à média por z-score simples.

    Comprado quando o preço está ``threshold`` desvios abaixo da média
    móvel (desconto); fora quando está ``threshold`` desvios acima.
    Entre os limiares, mantém a posição anterior (histerese) para
    reduzir giro e custos.
    """
    if window < 2:
        raise ValueError("window deve ser >= 2")
    if threshold < 0:
        raise ValueError("threshold deve ser >= 0")
    signals: list[int] = []
    position = 0
    for i in range(len(prices)):
        if i + 1 < window:
            signals.append(position)
            continue
        window_prices = prices[i - window + 1 : i + 1]
        mean = statistics.fmean(window_prices)
        sd = statistics.pstdev(window_prices)
        if sd == 0:
            signals.append(position)
            continue
        z = (prices[i] - mean) / sd
        if z < -threshold:
            position = 1
        elif z > threshold:
            position = 0
        signals.append(position)
    return signals


def _returns(prices: Sequence[float]) -> list[float]:
    return [prices[i] / prices[i - 1] - 1.0 for i in range(1, len(prices))]


def breakout(prices: Sequence[float], window: int = 20) -> list[int]:
    """Rompimento (Donchian): compra na máxima de ``window`` períodos.

    Comprado quando o preço supera a máxima dos ``window`` períodos
    anteriores; fora quando cai abaixo da mínima do mesmo período.
    Entre os extremos, mantém a posição anterior.
    """
    if window < 2:
        raise ValueError("window deve ser >= 2")
    signals: list[int] = []
    position = 0
    for i in range(len(prices)):
        if i < window:
            signals.append(position)
            continue
        lookback = prices[i - window : i]
        if prices[i] > max(lookback):
            position = 1
        elif prices[i] < min(lookback):
            position = 0
        signals.append(position)
    return signals


def momentum(prices: Sequence[float], window: int = 20) -> list[int]:
    """Momentum: comprado quando o retorno de ``window`` períodos é > 0."""
    if window < 1:
        raise ValueError("window deve ser >= 1")
    signals: list[int] = []
    for i in range(len(prices)):
        if i < window:
            signals.append(0)
        elif prices[i] > prices[i - window]:
            signals.append(1)
        else:
            signals.append(0)
    return signals


def volatility_strategy(
    prices: Sequence[float], short: int = 10, long: int = 30
) -> list[int]:
    """Volatilidade: comprado em regime calmo, fora em regime volátil.

    Regime calmo = desvio-padrão dos retornos dos últimos ``short``
    períodos menor que o dos últimos ``long`` períodos. Sem dados
    suficientes para as duas janelas, fica fora do mercado.
    """
    if short < 2 or long <= short:
        raise ValueError("exige 2 <= short < long")
    rets = _returns(prices)
    signals: list[int] = []
    for i in range(len(prices)):
        # rets[k] é o retorno do período k+1; até o período i há i retornos.
        if i < long:
            signals.append(0)
            continue
        short_vol = statistics.pstdev(rets[i - short : i])
        long_vol = statistics.pstdev(rets[i - long : i])
        signals.append(1 if short_vol < long_vol else 0)
    return signals


def volume_strategy(
    prices: Sequence[float],
    volumes: Sequence[float] | None = None,
    window: int = 20,
    multiplier: float = 1.5,
) -> list[int]:
    """Volume: pico de volume confirma a direção do preço.

    Comprado quando o volume do período supera ``multiplier`` vezes a
    média de volume dos ``window`` períodos anteriores *e* o preço
    subiu em relação ao período anterior; fora quando o mesmo pico
    de volume ocorre com queda de preço. Sem volumes informados, não
    há sinal (retorna só caixa) — volume inventado não é usado.
    """
    if window < 2:
        raise ValueError("window deve ser >= 2")
    if multiplier <= 0:
        raise ValueError("multiplier deve ser > 0")
    if volumes is None:
        return [0] * len(prices)
    if len(volumes) != len(prices):
        raise ValueError("volumes deve ter o mesmo comprimento de prices")
    signals: list[int] = []
    position = 0
    for i in range(len(prices)):
        if i < window or i == 0:
            signals.append(position)
            continue
        avg_vol = statistics.fmean(volumes[i - window : i])
        if volumes[i] > multiplier * avg_vol:
            if prices[i] > prices[i - 1]:
                position = 1
            elif prices[i] < prices[i - 1]:
                position = 0
        signals.append(position)
    return signals


def combined(prices: Sequence[float]) -> list[int]:
    """Combinada: voto majoritário (2 de 3) entre tendência, momentum
    e rompimento. Uma única família de sinal não basta para entrar."""
    trend = sma_crossover(prices)
    mom = momentum(prices)
    brk = breakout(prices)
    return [1 if (t + m + b) >= 2 else 0 for t, m, b in zip(trend, mom, brk)]


# Alias explícito: tendência = cruzamento de médias móveis.
trend_following = sma_crossover

STRATEGIES = {
    "buy_and_hold": buy_and_hold,
    "trend_following": trend_following,
    "mean_reversion": mean_reversion,
    "breakout": breakout,
    "momentum": momentum,
    "volatility": volatility_strategy,
    "volume": volume_strategy,
    "combined": combined,
    "wait_only": wait_only,
}
