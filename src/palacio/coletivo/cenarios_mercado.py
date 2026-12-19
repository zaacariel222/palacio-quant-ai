"""24-V: biblioteca de situações de mercado. O rótulo de cada janela usa SOMENTE a própria janela (nada posterior a ela).

Rótulos são regras fixas sobre o passado: medem reconhecimento, NÃO previsão. Nenhum dado a partir de 2026-12-16 é aceito.
"""
from __future__ import annotations

import csv
import random
from pathlib import Path
from statistics import median, pstdev

from palacio.data.binance import Candle

DIA = 86_400_000
RESERVADO = 1_797_379_200_000                       # 2026-12-16 00:00 UTC
CORTE = 1_704_067_200_000                           # 2024-01-01: antes = desenvolvimento, depois = validação
TAMANHO, JANELA, ESPACO = 120, 60, 30
NATURAIS = ("tendencia_alta", "tendencia_baixa", "lateralizacao", "crise", "volatilidade_extrema",
            "rompimento_verdadeiro", "rompimento_falso", "reversao", "baixa_liquidez")
SIMULADAS = ("manipulacao_simulada", "baixa_liquidez_simulada", "lacunas_simuladas")


def ler(arquivo: Path) -> list[Candle]:
    with Path(arquivo).open() as f:
        velas = [Candle(open_time=int(x[0]), open=float(x[1]), high=float(x[2]), low=float(x[3]), close=float(x[4]), volume=float(x[5])) for x in csv.reader(f)]
    if any(v.open_time >= RESERVADO for v in velas):
        raise ValueError(f"{arquivo}: contém o período reservado")
    return velas


def _ret(c, i, j):
    return c[j].close / c[i].close - 1


def rotulos(w: list[Candle]) -> set[str]:
    r = set()
    fechos = [v.close for v in w[-JANELA - 1:]]
    ret = fechos[-1] / fechos[0] - 1
    caminho = sum(abs(b - a) for a, b in zip(fechos, fechos[1:]))
    eficiencia = abs(fechos[-1] - fechos[0]) / caminho if caminho else 0.0
    if ret >= 0.30 and eficiencia >= 0.30:
        r.add("tendencia_alta")
    if ret <= -0.25 and eficiencia >= 0.30:
        r.add("tendencia_baixa")
    if abs(ret) <= 0.05 and eficiencia <= 0.08:
        r.add("lateralizacao")
    if w[-1].close / max(v.close for v in w[-30:]) - 1 <= -0.35:
        r.add("crise")
    if pstdev([_ret(w, i - 1, i) for i in range(len(w) - 10, len(w))]) >= 0.09:
        r.add("volatilidade_extrema")
    if w[-1].close > 1.01 * max(v.high for v in w[-21:-1]):
        r.add("rompimento_verdadeiro")
    nivel = max(v.high for v in w[-23:-3])
    if w[-3].close > nivel and w[-1].close < nivel:
        r.add("rompimento_falso")
    antes, fim = _ret(w, len(w) - JANELA, len(w) - 11), _ret(w, len(w) - 11, len(w) - 1)
    if (antes >= 0.30 and fim <= -0.15) or (antes <= -0.25 and fim >= 0.15):
        r.add("reversao")
    if w[-1].volume < 0.3 * median(v.volume for v in w[-21:-1]):
        r.add("baixa_liquidez")
    return r


def biblioteca(dados: dict[str, list[Candle]], particao: str, por_rotulo: int = 60) -> dict[str, list[list[Candle]]]:
    """Janelas sem sobreposição próxima (mesmo ativo e rótulo a >= 30 dias), escolha determinística."""
    achados: dict[str, list] = {k: [] for k in NATURAIS}
    for ativo, velas in sorted(dados.items()):
        ultimo: dict = {}
        for i in range(TAMANHO, len(velas) + 1):
            fim = velas[i - 1].open_time
            if (fim < CORTE) != (particao == "desenvolvimento"):
                continue
            w = velas[i - TAMANHO:i]
            for k in rotulos(w):
                if fim - ultimo.get(k, -10**15) >= ESPACO * DIA:
                    ultimo[k] = fim
                    achados[k].append((ativo, fim, w))
    r = random.Random(f"24v-{particao}")
    return {k: [w for *_, w in sorted(r.sample(v, min(por_rotulo, len(v))), key=lambda x: (x[0], x[1]))] for k, v in achados.items()}


def _vela(v: Candle, **muda) -> Candle:
    return v.model_copy(update=muda)


def manipulacao(w: list[Candle]) -> list[Candle]:
    """Pico de +40% com volume 15x e, no dia seguinte, volta ao ponto de partida com volume 10x. Simulação, não um caso real."""
    base = w[-3].close
    typ = median(v.volume for v in w[-23:-3])
    pico = _vela(w[-2], open=base, high=base * 1.42, low=base * 0.99, close=base * 1.40, volume=typ * 15)
    queda = _vela(w[-1], open=base * 1.40, high=base * 1.41, low=base * 0.97, close=base, volume=typ * 10)
    return [*w[:-2], pico, queda]


def baixa_liquidez(w: list[Candle]) -> list[Candle]:
    return [*w[:-5], *(_vela(v, volume=v.volume * 0.1) for v in w[-5:])]


def lacunas(w: list[Candle]) -> list[Candle]:
    return [v for i, v in enumerate(w) if i not in (len(w) - 10, len(w) - 9, len(w) - 4)]


def anonimizar(w: list[Candle]) -> list[list[float]]:
    """Para agentes de IA: sem datas nem ativo, preços com o primeiro fechamento = 100 e volume relativo à mediana (impede lembrar o que veio depois)."""
    p, vm = 100 / w[0].close, median(v.volume for v in w) or 1.0
    return [[round(v.open * p, 2), round(v.high * p, 2), round(v.low * p, 2), round(v.close * p, 2), round(v.volume / vm, 2)] for v in w]
