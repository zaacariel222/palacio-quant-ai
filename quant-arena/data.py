"""Gerador de dados sintéticos determinísticos — Quant Arena.

AVISO: estes dados NÃO são dados reais. NÃO são dados da Binance,
não são preços de mercado e não servem para concluir nada sobre
rentabilidade real. Servem apenas para exemplo, teste e desenvolvimento
do motor da arena, com reprodutibilidade total (seed fixo).

Modelo: passeio aleatório geométrico simples, com drift e volatilidade
configuráveis, gerado com ``random.Random(seed)``. A mesma seed produz
sempre a mesma série.
"""

from __future__ import annotations

import math
import random
from typing import Sequence


DEFAULT_SEED = 42


def generate_prices(
    n: int = 252,
    start: float = 100.0,
    drift: float = 0.0,
    volatility: float = 0.02,
    seed: int = DEFAULT_SEED,
) -> list[float]:
    """Gera ``n`` preços sintéticos a partir de ``start``.

    Parâmetros:
    - drift: retorno médio por período (ex.: 0.0005).
    - volatility: desvio-padrão do retorno por período.
    - seed: seed fixo; a mesma seed gera a mesma série.
    """
    if n < 2:
        raise ValueError("n deve ser >= 2")
    if start <= 0:
        raise ValueError("start deve ser > 0")
    if volatility < 0:
        raise ValueError("volatility deve ser >= 0")
    rng = random.Random(seed)
    prices = [float(start)]
    for _ in range(n - 1):
        shock = rng.gauss(drift, volatility)
        prices.append(prices[-1] * math.exp(shock))
    return prices


def generate_regime_prices(
    n: int = 252,
    start: float = 100.0,
    seed: int = DEFAULT_SEED,
) -> list[float]:
    """Série sintética com três regimes (alta, lateral, queda) — para estresse.

    Metade da série em tendência de alta suave, um trecho lateral e um
    trecho de queda. Útil para testar robustez, não para prever mercado.
    """
    if n < 3:
        raise ValueError("n deve ser >= 3")
    rng = random.Random(seed)
    prices = [float(start)]
    third = n // 3
    for i in range(n - 1):
        if i < third:
            drift, vol = 0.002, 0.015
        elif i < 2 * third:
            drift, vol = 0.0, 0.01
        else:
            drift, vol = -0.002, 0.025
        prices.append(prices[-1] * math.exp(rng.gauss(drift, vol)))
    return prices


def generate_volumes(
    n: int = 252,
    base: float = 1000.0,
    seed: int = DEFAULT_SEED,
) -> list[float]:
    """Gera volumes sintéticos determinísticos (seed fixo).

    Volume log-normal em torno de ``base``, sem relação com preços
    reais. Serve apenas para exercitar a estratégia de volume; não
    é dado real de mercado.
    """
    if n < 1:
        raise ValueError("n deve ser >= 1")
    if base <= 0:
        raise ValueError("base deve ser > 0")
    rng = random.Random(seed)
    return [base * math.exp(rng.gauss(0.0, 0.3)) for _ in range(n)]


def split_train_test(
    prices: Sequence[float], train_fraction: float = 0.7
) -> tuple[list[float], list[float]]:
    """Divide a série em treino/teste (ordem temporal preservada, sem vazamento)."""
    if not 0.0 < train_fraction < 1.0:
        raise ValueError("train_fraction deve estar entre 0 e 1")
    cut = max(1, int(len(prices) * train_fraction))
    return list(prices[:cut]), list(prices[cut:])
