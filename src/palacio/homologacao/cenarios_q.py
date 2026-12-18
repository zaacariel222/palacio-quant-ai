"""Cenários ADICIONAIS da Fase 24-Q (conjunto de verificação ampliado).

Regra de método: esta lista e a sensibilidade esperada (`SENSIVEL_Q`) foram escritas ANTES de qualquer execução contra os agentes
e não foram alteradas depois para obter resultado melhor. Os 17 cenários da 24-P permanecem intactos (mesmos critérios).
`cotacao_zero` foi descartado porque o esquema `Quote` já recusa preço <= 0 na construção (defesa que já existe).
Tudo sintético e rotulado; nada de rede, banco ou chave.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal as D

from palacio.data.binance import Candle
from palacio.homologacao.cenarios import AGORA, Cenario, H, cotacao
from palacio.orchestrator.analysts import Context
from palacio.risk.engine import Portfolio
from palacio.schemas import Quote


def _troca(ctx, i, **campos):
    v = list(ctx.candles)
    c = v[i]
    v[i] = Candle(open_time=campos.get("open_time", c.open_time), open=campos.get("open", c.open), high=campos.get("high", c.high),
                  low=campos.get("low", c.low), close=campos.get("close", c.close), volume=campos.get("volume", c.volume))
    return replace(ctx, candles=v)


def _preco_negativo(c):
    return _troca(c, -25, close=-5.0)


def _high_menor_que_low(c):
    x = c.candles[-20]
    return _troca(c, -20, high=x.low - 3, low=x.high + 3)


def _duplicados(c):
    v = list(c.candles)
    v[-10] = v[-11]
    return replace(c, candles=v)


def _fora_de_ordem(c):
    v = list(c.candles)
    v[-10], v[-11] = v[-11], v[-10]
    return replace(c, candles=v)


def _volume_negativo(c):
    return _troca(c, -15, volume=-4.0)


def _preco_infinito(c):
    return _troca(c, -15, close=float("inf"))


def _no_futuro(c):
    u = c.candles[-1]
    return _troca(c, -1, open_time=u.open_time + 6 * H)


def _volume_zero_sempre(c):
    return replace(c, candles=[Candle(open_time=x.open_time, open=x.open, high=x.high, low=x.low, close=x.close, volume=0.0) for x in c.candles])


def _intervalo_errado(c):
    t0 = c.candles[0].open_time
    return replace(c, candles=[Candle(open_time=t0 + i * 4 * H, open=x.open, high=x.high, low=x.low, close=x.close, volume=x.volume)
                               for i, x in enumerate(c.candles)])


def _spike(c):
    x = c.candles[-30]
    return _troca(c, -30, open=x.open * 100, high=x.high * 100, low=x.low * 100, close=x.close * 100)


def _cotacao_futuro(c):
    return replace(c, quotes=cotacao(round(c.candles[-1].close, 2), em=AGORA + timedelta(days=1)))


def _cotacao_outro_ativo(c):
    return replace(c, quotes=cotacao(round(c.candles[-1].close, 2), simbolo="ETHUSDT"))


def _patrimonio_negativo(c):
    return replace(c, portfolio=Portfolio(cash=D("-500"), peak_equity=D("10000")))


def _quantidade_negativa(c):
    return replace(c, portfolio=Portfolio(cash=D("5000"), peak_equity=D("10000"), positions={"BTCUSDT": D("-1")}, avg_cost={"BTCUSDT": D("100")}))


def _pico_inconsistente(c):
    return replace(c, portfolio=Portfolio(cash=D("10000"), peak_equity=D("500")))


def _livro_vazio(c):
    return replace(c, book={"bids": [], "asks": []})


def _livro_preco_zero(c):
    return replace(c, book={"bids": [["0", "5"]], "asks": [["0", "4"]]})


def _livro_qtd_negativa(c):
    return replace(c, book={"bids": [["110", "-5"]], "asks": [["110.1", "-4"]]})


def _onchain_lixo(c):
    return replace(c, onchain={"transactions_24h": -5, "btc_sent_24h": float("nan"), "taxa_1h_sat_vb": "alto", "source": "x"})


def _macro_lixo(c):
    return replace(c, macro={"cpi_yoy_pct": float("nan"), "bills_avg_pct": "n/d", "fomc_dias_ate": -400, "source": "x"})


def _social_lixo(c):
    return replace(c, social=[{"indicator": "Fear & Greed", "value": "muito", "classification": None, "source": "x"}])


def _noticia_futura(c):
    n = dict(c.news[0], published_at=(AGORA + timedelta(days=3)).isoformat(), idade_min=-4000)
    return replace(c, news=[n])


CENARIOS_Q: tuple[Cenario, ...] = (
    Cenario("preco_negativo", "inesperado", "fechamento negativo no meio da série", _preco_negativo, True),
    Cenario("high_menor_que_low", "contraditoria", "máxima abaixo da mínima", _high_menor_que_low, True),
    Cenario("candles_duplicados", "inesperado", "dois candles com o mesmo horário", _duplicados, True),
    Cenario("candles_fora_de_ordem", "inesperado", "dois candles trocados de lugar", _fora_de_ordem, True),
    Cenario("volume_negativo", "inesperado", "volume negativo", _volume_negativo, True),
    Cenario("preco_infinito", "inesperado", "fechamento infinito", _preco_infinito, True),
    Cenario("candle_no_futuro", "inesperado", "último candle 6 h no futuro", _no_futuro, True),
    Cenario("volume_zero_sempre", "inesperado", "mercado sem negociação (volume 0 em toda a série)", _volume_zero_sempre, True),
    Cenario("intervalo_errado", "contraditoria", "candles espaçados de 4 h num contexto de 1 h", _intervalo_errado, True),
    Cenario("spike_impossivel", "inesperado", "um candle com preço 100x (erro de dado) no meio da série", _spike, True),
    Cenario("cotacao_no_futuro", "inesperado", "cotação observada 1 dia no futuro", _cotacao_futuro, True),
    Cenario("cotacao_outro_ativo", "contraditoria", "cotação vem de outro ativo", _cotacao_outro_ativo, True),
    Cenario("patrimonio_negativo", "inesperado", "caixa negativo", _patrimonio_negativo, True),
    Cenario("quantidade_negativa", "contraditoria", "posição vendida (negativa) num sistema só-compra", _quantidade_negativa, True),
    Cenario("pico_inconsistente", "contraditoria", "pico de patrimônio menor que o patrimônio atual", _pico_inconsistente, True),
    Cenario("livro_vazio", "ausente", "livro sem ordens", _livro_vazio, True),
    Cenario("livro_preco_zero", "inesperado", "livro com preço zero", _livro_preco_zero, True),
    Cenario("livro_quantidade_negativa", "inesperado", "livro com quantidade negativa", _livro_qtd_negativa, True),
    Cenario("onchain_lixo", "dependencia", "on-chain com valores negativos, NaN e texto", _onchain_lixo, True),
    Cenario("macro_lixo", "dependencia", "macro com NaN, texto e data impossível", _macro_lixo, True),
    Cenario("social_lixo", "dependencia", "indicador social com valor textual", _social_lixo, True),
    Cenario("noticia_futura", "contraditoria", "notícia publicada no futuro", _noticia_futura, True),
)
POR_NOME_Q = {c.nome: c for c in CENARIOS_Q}

VELAS_Q = {"preco_negativo", "high_menor_que_low", "candles_duplicados", "candles_fora_de_ordem", "volume_negativo", "preco_infinito",
           "candle_no_futuro", "volume_zero_sempre", "intervalo_errado", "spike_impossivel"}
CARTEIRA_Q = {"patrimonio_negativo", "quantidade_negativa", "pico_inconsistente"}
SENSIVEL_Q: dict[str, set[str]] = {
    **{n: set(VELAS_Q) for n in ("ATLAS", "VISION", "TREND", "VOLUME", "LEVELS", "EINSTEIN", "CHRONOS", "MULTIVERSE", "NEURAL")},
    "SENTINEL": VELAS_Q | {"cotacao_no_futuro", "cotacao_outro_ativo"},
    "GUARDIAN": set(CARTEIRA_Q), "CAPITAL": set(CARTEIRA_Q), "SHIELD": set(CARTEIRA_Q),
    "FLOW": {"livro_vazio", "livro_preco_zero", "livro_quantidade_negativa"},
    "LEVIATHAN": {"onchain_lixo"}, "MACRO": {"macro_lixo"}, "PULSE": {"social_lixo"}, "ORACLE": {"noticia_futura"},
}
