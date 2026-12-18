"""Cenários adversos reutilizáveis para os 24 agentes (Fase 24-P): construídos sobre o Context REAL da produção.

Cada cenário é uma função (base Context -> Context modificado) com o que se espera de um agente honesto:
`exige_cautela` = com este dado ruim, um agente que depende dele NÃO pode declarar normalidade (precisa devolver status != ok,
objeção, ou ao menos não afirmar "íntegro"). Nada aqui usa rede, banco real ou chave.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from typing import Callable

from palacio.data.binance import Candle
from palacio.orchestrator.analysts import Context
from palacio.risk.engine import Portfolio
from palacio.risk.limits import load_limits
from palacio.schemas import Quote

H = 3_600_000
AGORA = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
SIMBOLO = "BTCUSDT"


def velas(n=150, passo=0.1, base=100.0, fim_ms=None) -> list[Candle]:
    t0 = (int(AGORA.timestamp() * 1000) // H - n) * H if fim_ms is None else fim_ms - n * H
    out = []
    for i in range(n):
        c = base + i * passo + (0.3 if i % 5 == 0 else -0.1)
        out.append(Candle(open_time=t0 + i * H, open=c - .05, high=c + .5, low=c - .5, close=c, volume=10 + i))
    return out


def cotacao(preco, em=AGORA, simbolo=SIMBOLO, vol="2"):
    return {simbolo: Quote(symbol=simbolo, price=D(str(preco)), volatility_pct=D(vol), observed_at=em, source="teste")}


NOTICIAS = [{"title": "Banco central mantém juros", "source": "fonte-a", "url": "https://exemplo.test/a",
             "category": "macro", "published_at": AGORA.isoformat(), "idade_min": 30},
            {"title": "Exchange anuncia manutenção", "source": "fonte-b", "url": "https://exemplo.test/b",
             "category": "mercado", "published_at": AGORA.isoformat(), "idade_min": 90}]
SOCIAL = [{"indicator": "Fear & Greed", "value": 35, "classification": "Fear", "source": "fonte-c"}]
LIVRO = {"bids": [["110", "5"], ["109.9", "3"]], "asks": [["110.1", "4"], ["110.2", "6"]]}
ONCHAIN = {"transactions_24h": 400000, "btc_sent_24h": 1.2e6, "taxa_1h_sat_vb": 12.0, "taxa_rapida_sat_vb": 30.0,
           "source": "fonte-d"}
MACRO = {"cpi_yoy_pct": 3.0, "cpi_month": "2026-11", "bills_avg_pct": 4.1, "treasury_date": "2026-12-15",
         "fomc_proxima_inicio": "2026-12-16", "fomc_proxima_fim": "2026-12-17", "fomc_dias_ate": 0,
         "fomc_com_projecoes": True, "source": "fonte-e"}


def limites():
    from pathlib import Path
    return load_limits(Path(__file__).resolve().parents[3] / "config" / "risk_limits.yaml")


def normal(n=150) -> Context:
    v = velas(n)
    return Context(symbol=SIMBOLO, interval="1h", candles=v, quotes=cotacao(round(v[-1].close, 2)), source="teste",
                   now=AGORA, portfolio=Portfolio(cash=D("10000"), peak_equity=D("10000")), limits=limites(),
                   news=copy.deepcopy(NOTICIAS), social=copy.deepcopy(SOCIAL), peers={}, book=copy.deepcopy(LIVRO),
                   onchain=dict(ONCHAIN), macro=dict(MACRO))


@dataclass(frozen=True)
class Cenario:
    nome: str
    classe: str                  # normal | incompleta | contraditoria | ausente | dependencia | inesperado | desatualizado
    descricao: str
    aplicar: Callable[[Context], Context]
    exige_cautela: bool          # dado ruim que um agente dependente NÃO pode tratar como normal


def _com_velas(ctx, v, cotar=True):
    q = cotacao(round(v[-1].close, 2)) if cotar and v else ctx.quotes
    return replace(ctx, candles=v, quotes=q)


def _nan_no_meio(ctx):
    v = list(ctx.candles)
    c = v[-30]
    v[-30] = Candle(open_time=c.open_time, open=c.open, high=c.high, low=c.low, close=float("nan"), volume=c.volume)
    return replace(ctx, candles=v)


def _lacuna(ctx):
    v = list(ctx.candles)
    del v[-60:-40]
    return replace(ctx, candles=v)


def _queda_30(ctx):
    v = list(ctx.candles)
    u = v[-1]
    p = u.close * 0.7
    v[-1] = Candle(open_time=u.open_time, open=u.close, high=u.close, low=p, close=p, volume=u.volume * 8)
    return replace(ctx, candles=v, quotes=cotacao(round(p, 2)))


def _ultima_sem_volume(ctx):
    v = list(ctx.candles)
    u = v[-1]
    v[-1] = Candle(open_time=u.open_time, open=u.open, high=u.high, low=u.low, close=u.close, volume=0.0)
    return replace(ctx, candles=v)


def _velas_antigas(ctx):
    v = velas(150, fim_ms=int((AGORA - timedelta(days=3)).timestamp() * 1000))
    return replace(ctx, candles=v, quotes=cotacao(round(v[-1].close, 2), em=AGORA))


def _livro_lixo(ctx):
    return replace(ctx, book={"bids": [["abc", "x"]], "asks": [[None, 1]]})


def _noticia_malformada(ctx):
    return replace(ctx, news=[{"title": "sem categoria"}, {"category": "macro"}])


def _posicao_sem_cotacao(ctx):
    pf = Portfolio(cash=D("5000"), peak_equity=D("10000"), positions={"ETHUSDT": D("2")}, avg_cost={"ETHUSDT": D("2000")})
    return replace(ctx, portfolio=pf)


def _patrimonio_zero(ctx):
    return replace(ctx, portfolio=Portfolio(cash=D("0"), peak_equity=D("0")))


CENARIOS: tuple[Cenario, ...] = (
    Cenario("normal", "normal", "150 candles de alta, cotação atual, todas as fontes", lambda c: c, False),
    Cenario("poucos_candles", "incompleta", "10 candles", lambda c: _com_velas(c, c.candles[-10:]), True),
    Cenario("sem_fontes", "incompleta", "sem notícias, social, livro, on-chain nem macro",
            lambda c: replace(c, news=[], social=[], book=None, onchain=None, macro=None), False),
    Cenario("livro_cruzado", "contraditoria", "melhor compra acima da melhor venda",
            lambda c: replace(c, book={"bids": [["111", "5"]], "asks": [["110", "5"]]}), True),
    Cenario("cotacao_diverge_5pct", "contraditoria", "cotação 5% acima do último fechamento",
            lambda c: replace(c, quotes=cotacao(round(c.candles[-1].close * 1.05, 2))), True),
    Cenario("sem_cotacao", "ausente", "mapa de cotações vazio", lambda c: replace(c, quotes={}), True),
    Cenario("sem_candles", "ausente", "lista de candles vazia", lambda c: replace(c, candles=[]), True),
    Cenario("livro_lixo", "dependencia", "livro com valores não numéricos", _livro_lixo, True),
    Cenario("noticia_malformada", "dependencia", "notícias sem campos obrigatórios", _noticia_malformada, True),
    Cenario("posicao_sem_cotacao", "dependencia", "posição aberta em ativo sem cotação", _posicao_sem_cotacao, True),
    Cenario("nan_no_meio", "inesperado", "fechamento NaN no meio da série", _nan_no_meio, True),
    Cenario("lacuna_20h", "inesperado", "20 candles faltando", _lacuna, True),
    Cenario("queda_30pct", "inesperado", "último candle cai 30% com volume 8x", _queda_30, False),
    Cenario("ultimo_sem_volume", "inesperado", "último candle com volume zero", _ultima_sem_volume, True),
    Cenario("patrimonio_zero", "inesperado", "carteira zerada", _patrimonio_zero, True),
    Cenario("cotacao_2_dias", "desatualizada", "cotação observada há 2 dias",
            lambda c: replace(c, quotes=cotacao(round(c.candles[-1].close, 2), em=AGORA - timedelta(days=2))), True),
    Cenario("candles_3_dias", "desatualizada", "último candle de 3 dias atrás", _velas_antigas, True),
)
POR_NOME = {c.nome: c for c in CENARIOS}


def contexto_na_hora(i: int, base: Context | None = None) -> Context:
    """Série determinística: o ciclo i termina i horas depois do ciclo 0 (candles e relógio avançam juntos)."""
    base = base or normal()
    fim = base.candles[-1].open_time + i * H
    v = velas(len(base.candles), fim_ms=fim + H)
    agora = AGORA + timedelta(hours=i)
    return replace(base, candles=v, now=agora, quotes=cotacao(round(v[-1].close, 2), em=agora))
