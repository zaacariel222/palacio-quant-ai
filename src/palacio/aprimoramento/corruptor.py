"""Corruptor de candles (12 tipos) compartilhado pelo fuzz sintético (24-Q) e pela validação em dados reais (24-R)."""
from palacio.data.binance import Candle
from palacio.homologacao.cenarios import H


def corromper(kind, v, rnd):
    v = list(v)
    i = rnd.randrange(2, len(v) - 3)
    c = v[i]

    def troca(**k):
        d = dict(open_time=c.open_time, open=c.open, high=c.high, low=c.low, close=c.close, volume=c.volume)
        d.update(k)
        v[i] = Candle(**d)
    if kind == "nan":
        troca(close=float("nan"))
    elif kind == "inf":
        troca(close=float("inf"))
    elif kind == "negativo":
        troca(close=-abs(c.close))
    elif kind == "zero":
        troca(open=0.0)
    elif kind == "high_low":
        troca(high=c.low * 0.9, low=c.high * 1.1)
    elif kind == "duplicado":
        v[i] = v[i - 1]
    elif kind == "ordem":
        v[i], v[i + 1] = v[i + 1], v[i]
    elif kind == "volume_negativo":
        troca(volume=-1.0)
    elif kind == "spike_alto":
        k = rnd.uniform(5, 100)
        troca(open=c.open * k, high=c.high * k, low=c.low * k, close=c.close * k)
    elif kind == "spike_baixo":
        k = rnd.uniform(5, 50)
        troca(open=c.open / k, high=c.high / k, low=c.low / k, close=c.close / k)
    elif kind == "lacuna":
        del v[i:i + rnd.randrange(3, 30)]
    elif kind == "futuro":
        v[-1] = Candle(open_time=v[-1].open_time + rnd.randrange(3, 20) * H, open=v[-1].open, high=v[-1].high, low=v[-1].low,
                       close=v[-1].close, volume=v[-1].volume)
    return v
