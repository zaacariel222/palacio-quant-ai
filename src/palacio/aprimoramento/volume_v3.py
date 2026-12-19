"""24-X, EXPERIMENTAL: VOLUME V3 para velas de 1 h. Não é usado pela produção.

Regras determinísticas sobre velas já fechadas (só passado). O volume é comparado com a MESMA HORA do dia nos dias anteriores
(sazonalidade intradiária). Usa no máximo as últimas 300 velas, a janela que a produção entrega aos agentes
(`service._candles`), ou seja, cerca de 12 dias por hora do dia.

Cada sinal descreve uma ANOMALIA estatística. `padrao_suspeito` significa "movimento rápido com volume anormal e devolvido
logo depois" (alta e devolução, ou queda e recompra). Pode ter causa legítima (notícia, liquidação, erro da corretora).
NUNCA é manipulação comprovada: com velas não há como saber quem negociou nem por quê. Volume alto sozinho nunca basta.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import median

from palacio.data.binance import Candle

SINAIS = ("pico_anormal", "colapso", "divergencia", "liquidez_insuficiente", "padrao_suspeito", "rompimento_sem_confirmacao")
DIA = 86_400_000
JANELA = 300          # velas entregues pela produção
MINIMO = 193          # 8 dias + 1: abaixo disto não há referência por hora (abstenção)
MIN_HORAS = 5         # amostras mínimas da mesma hora
MIN_RETORNOS = 100    # retornos mínimos para o desvio


@dataclass(frozen=True)
class Parametros:
    referencia: str = "hora"   # "hora": mediana da mesma hora; "mista": média geométrica com a mediana das 168 velas anteriores
    z: float = 4.0             # excursão da vela do salto, em desvios-padrão dos retornos anteriores
    volume: float = 3.0        # volume da vela do salto >= volume x referência
    devolve: float = 0.70      # fração da excursão devolvida no fechamento atual
    atraso: int = 3            # velas entre o salto e a devolução (0 = pavio na mesma vela)
    janela: int = JANELA


# Os três candidatos, escritos antes de qualquer execução. A escolha é feita só no desenvolvimento
# (research/fase24/conclusao_24x/avaliar_volume_v3.py).
CANDIDATOS = {
    "A_hora": Parametros(),
    "B_hora_estrito": Parametros(z=5.0, volume=4.0, devolve=0.75),
    "C_mista": Parametros(referencia="mista"),
}
PADRAO = CANDIDATOS["B_hora_estrito"]  # escolhido no desenvolvimento; reprova em rompimentos legítimos (ver relatório)


class _Ref:
    """Volume de referência de cada vela da janela, calculado somente com velas anteriores a ela."""

    def __init__(self, c: list[Candle], p: Parametros):
        self.c, self.p, self.horas, self._cache = c, p, {}, {}
        for i, v in enumerate(c):
            self.horas.setdefault(v.open_time % DIA, []).append(i)

    def __call__(self, i: int) -> float | None:
        if i not in self._cache:
            iguais = [self.c[j].volume for j in self.horas[self.c[i].open_time % DIA] if j < i]
            ref = median(iguais) if len(iguais) >= MIN_HORAS else None
            if ref is not None and self.p.referencia == "mista":
                ref = math.sqrt(ref * median(v.volume for v in self.c[max(0, i - 168):i]))
            self._cache[i] = ref if ref else None  # referência zero: não há base de comparação
        return self._cache[i]

    def razao(self, i: int) -> float | None:
        ref = self(i)
        return None if ref is None else self.c[i].volume / ref


def _desvio(c: list[Candle], fim: int) -> float | None:
    """Desvio-padrão dos retornos entre os fechamentos das velas c[:fim]."""
    r = [b.close / a.close - 1 for a, b in zip(c[:fim], c[1:fim]) if a.close > 0]
    if len(r) < MIN_RETORNOS:
        return None
    m = sum(r) / len(r)
    return math.sqrt(sum((x - m) ** 2 for x in r) / len(r))


def _suspeito(c: list[Candle], ref: _Ref, p: Parametros) -> bool:
    n = len(c)
    for atraso in range(p.atraso + 1):
        s = n - 1 - atraso
        if s < 1:
            break
        razao = ref.razao(s)
        base = c[s - 1].close
        if razao is None or razao < p.volume or base <= 0:  # barato primeiro
            continue
        sigma = _desvio(c, s)
        if not sigma:
            continue
        for sentido in (1, -1):  # alta e devolução; queda e recompra
            extremo = (lambda v: v.high) if sentido > 0 else (lambda v: v.low)
            if sentido * (extremo(c[s]) / base - 1) < p.z * sigma:
                continue
            topo = sentido * max(sentido * extremo(v) for v in c[s:])
            if (topo - c[-1].close) / (topo - base) >= p.devolve:
                return True
    return False


def padrao_suspeito(candles: list[Candle], p: Parametros = PADRAO) -> bool:
    """Só o alerta `padrao_suspeito` sobre a última vela (o mesmo que `"padrao_suspeito" in sinais(...)`)."""
    c = candles[-p.janela:]
    return len(c) >= MINIMO and _suspeito(c, _Ref(c, p), p)


def sinais(candles: list[Candle], p: Parametros = PADRAO) -> set[str]:
    """Sinais sobre a última vela fechada. Usa no máximo as últimas `p.janela` (300) velas."""
    c = list(candles[-p.janela:])
    if len(c) < MINIMO:
        return set()
    n = len(c)
    ref = _Ref(c, p)
    atual = ref.razao(n - 1)
    if atual is None:
        return {"liquidez_insuficiente"}  # a mesma hora não tem volume nos dias anteriores
    out: set[str] = set()
    razoes = [ref.razao(i) for i in range(n - 20, n)]
    validas = lambda xs: [x for x in xs if x is not None]  # noqa: E731

    if atual >= 4.0:
        out.add("pico_anormal")

    recentes = validas(razoes[-6:-1])
    if recentes and atual < 0.35 * median(recentes):
        out.add("colapso")

    ultimas = validas(razoes[-5:])
    if atual < 0.3 or (ultimas and median(ultimas) < 0.4):
        out.add("liquidez_insuficiente")

    # preço anda 3 desvios (escalados para 10 velas) ou mais enquanto o volume relativo cai 30% ou mais
    sigma = _desvio(c, n - 10)
    antes, agora = validas(razoes[-20:-10]), validas(razoes[-10:])
    if sigma and antes and agora and median(antes) > 0:
        ret = c[-1].close / c[-11].close - 1
        if abs(ret) >= 3 * sigma * math.sqrt(10) and median(agora) < 0.7 * median(antes):
            out.add("divergencia")

    anteriores = c[-21:-1]
    fora = c[-1].close > max(v.high for v in anteriores) or c[-1].close < min(v.low for v in anteriores)
    if fora and atual < 1.2:
        out.add("rompimento_sem_confirmacao")

    if _suspeito(c, ref, p):
        out.add("padrao_suspeito")
    return out
