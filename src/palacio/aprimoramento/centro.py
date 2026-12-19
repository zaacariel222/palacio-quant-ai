"""24-W: centro de treinamento histórico. A decisão recebe só o passado; a ordem executa na abertura seguinte, com custo por lado."""
from __future__ import annotations

from math import sqrt
from typing import Callable

from palacio.data.binance import Candle

CUSTO_POR_LADO = 0.0015
JANELA = 300
RESERVADO = 1_797_379_200_000                        # 2026-12-16 00:00 UTC


def reproduzir(velas: list[Candle], decidir: Callable[[list[Candle]], str], inicio: int = 0, fim: int = RESERVADO, custo: float = CUSTO_POR_LADO) -> dict:
    """Só compra (sem alavancagem). `decidir` devolve BUY, SELL ou WAIT. Posição aberta no fim é fechada no último fechamento, pagando custo."""
    if any(v.open_time >= RESERVADO for v in velas):
        raise ValueError("contém o período reservado")
    caixa, posicao, entrada, pico, queda, ops, sinais = 1.0, 0.0, 0.0, 1.0, 0.0, [], {"BUY": 0, "SELL": 0, "WAIT": 0}
    idx = [i for i, v in enumerate(velas) if inicio <= v.open_time < fim]
    for i in idx[:-1]:
        s = decidir(velas[max(0, i + 1 - JANELA):i + 1])          # cópia: só velas fechadas até i
        sinais[s] += 1
        preco = velas[i + 1].open
        if s == "BUY" and not posicao:
            posicao, entrada, caixa = caixa * (1 - custo) / preco, caixa, 0.0
        elif s == "SELL" and posicao:
            caixa, posicao = posicao * preco * (1 - custo), 0.0
            ops.append(caixa / entrada - 1)
        valor = caixa or posicao * velas[i + 1].close
        pico = max(pico, valor)
        queda = min(queda, valor / pico - 1)
    if posicao:
        caixa = posicao * velas[idx[-1]].close * (1 - custo)
        ops.append(caixa / entrada - 1)
    n = len(ops)
    media = sum(ops) / n if n else 0.0
    erro = sqrt(sum((x - media) ** 2 for x in ops) / (n - 1) / n) if n > 1 else 0.0
    return {"liquido": caixa - 1, "operacoes": n, "queda_max": queda, "media_por_operacao": media,
            "ic95_media": [media - 1.96 * erro, media + 1.96 * erro], "sinais": sinais,
            "comprar_e_manter": velas[idx[-1]].close * (1 - custo) / velas[idx[0] + 1].open * (1 - custo) - 1 if len(idx) > 1 else 0.0}


def causal(decidir: Callable[[list[Candle], int], str], velas: list[Candle], t: int) -> bool:
    """`decidir(serie, t)` recebe a série INTEIRA: a decisão em t não pode mudar quando tudo depois de t é trocado."""
    futuro = [v.model_copy(update={"close": v.close * 3, "high": v.high * 3, "volume": v.volume * 50}) for v in velas[t + 1:]]
    return decidir(velas, t) == decidir([*velas[:t + 1], *futuro], t)


def wilson(acertos: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if not n:
        return 0.0, 1.0
    p, d = acertos / n, 1 + z * z / n
    centro, meia = (p + z * z / (2 * n)) / d, z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, centro - meia), min(1.0, centro + meia)
