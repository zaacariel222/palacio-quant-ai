"""H-2: coerência entre cotação, candles, horário e volatilidade. Função pura, sem rede, sem estado.

Objetivo: impedir compra com cotação que não combina com os candles (dado falso, atrasado ou corrompido) SEM bloquear
movimentos legítimos. Por isso a tolerância não é fixa: acompanha a volatilidade (ATR% da própria cotação, ou a amplitude
realizada dos candles quando ela falta), com piso e teto. Falha fechada: dado ausente ou ilegível vira objeção.
Devolve lista de objeções (vazia = coerente). Usada só para BLOQUEAR ENTRADAS; saídas (stop/CLOSE) nunca esperam por ela.
"""
import math
from decimal import Decimal

from palacio.data.binance import INTERVAL_MS

PISO_PCT = 1.5          # mercado calmo: ainda tolera 1,5% (uma cotação ao vivo dentro do candle em curso)
TETO_PCT = 12.0         # nenhuma volatilidade justifica 12% de distância entre a cotação e o último fechamento
MULTIPLO_ATR = 4.0      # 4 ATR de distância já é movimento extremo para uma única barra
JANELA = 14


def _amplitude_pct(candles) -> float | None:
    """Amplitude média (máx-mín)/fechamento, em %, dos últimos candles, quando a cotação não traz volatilidade."""
    recentes = candles[-JANELA:]
    valores = [(c.high - c.low) / c.close * 100 for c in recentes if c.close > 0]
    return sum(valores) / len(valores) if valores else None


def tolerancia_pct(quote, candles) -> float:
    vol = None
    if quote.volatility_pct is not None and Decimal(quote.volatility_pct).is_finite():
        vol = float(quote.volatility_pct)
    if vol is None:
        vol = _amplitude_pct(candles)
    base = MULTIPLO_ATR * vol if vol is not None and math.isfinite(vol) else PISO_PCT
    return min(TETO_PCT, max(PISO_PCT, base))


def checar_cotacao(quote, candles, interval: str, max_candle_age_steps: int | None = None) -> list[str]:
    """max_candle_age_steps: idade máxima do último candle em intervalos; None = não confere (o serviço já confere a
    frescura dos candles e as fixtures de teste usam relógio sintético)."""
    if quote is None or not candles:
        return ["sem cotação ou sem candles para conferir"]
    step = INTERVAL_MS.get(interval)
    if step is None:
        return [f"intervalo desconhecido: {interval}"]
    ultimo = candles[-1]
    ref = ultimo.close
    if not (isinstance(ref, (int, float)) and math.isfinite(ref) and ref > 0):
        return ["último fechamento ilegível"]
    preco = quote.price
    if not (isinstance(preco, Decimal) and preco.is_finite() and preco > 0):
        return ["cotação ilegível"]
    objecoes = []
    tol = tolerancia_pct(quote, candles)
    desvio = abs(float(preco) / ref - 1) * 100
    if desvio > tol:
        objecoes.append(f"cotação {desvio:.1f}% distante do último fechamento (tolerância {tol:.1f}% pela volatilidade)")
    obs_ms = quote.observed_at.timestamp() * 1000
    if obs_ms < ultimo.open_time:
        objecoes.append("cotação anterior ao último candle (candle no futuro da cotação)")
    if max_candle_age_steps is not None and obs_ms - (ultimo.open_time + step) > max_candle_age_steps * step:
        objecoes.append("candle atrasado em relação à cotação")
    return objecoes
