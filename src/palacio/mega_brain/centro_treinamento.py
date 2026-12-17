"""Centro de treinamento dos agentes (Fase 24-M): cenários adversos, avaliação por agente e registro de falhas.

Resultado por (agente, cenário):
  ok               o agente declarou o problema (status != ok, objeção ou incerteza) ou o esquema rejeitou o dado
  excecao          o agente levantou exceção (a produção a converte em "erro", mas a análise se perde)
  falha_silenciosa o agente respondeu como se os dados fossem bons
  nao_aplicavel    o agente não usa esse tipo de dado
Nenhuma chamada de IA: LLMs só são avaliados pelo validador estrutural (`prompts_v2`), nunca pela competência.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Callable

from palacio.data.binance import Candle
from palacio.orchestrator import analysts as A
from palacio.orchestrator.analysts import Context
from palacio.risk.engine import Portfolio
from palacio.risk.limits import load_limits
from palacio.schemas import Quote

RAIZ = Path(__file__).resolve().parents[3]
AGORA = datetime(2026, 12, 16, 12, tzinfo=timezone.utc)
H = 3_600_000


def velas(closes, volumes=None, fim=AGORA, interval_ms=H):
    t0 = int(fim.timestamp() * 1000) - len(closes) * interval_ms
    return [Candle(open_time=t0 + i * interval_ms, open=c * 0.999, high=c * 1.002, low=c * 0.997, close=c,
                   volume=(volumes[i] if volumes else 100.0)) for i, c in enumerate(closes)]


def contexto(closes=None, *, caixa=10000, posicoes=None, custo_medio=None, cotacoes=("BTCUSDT", "ETHUSDT"), candles=None, idade_cotacao_s=5, noticias=None, social=None, livro=None,
             onchain=None, macro=None, symbol="BTCUSDT") -> Context:
    closes = closes or [100 + i * 0.05 + (i % 7) * 0.2 for i in range(200)]
    cs = candles if candles is not None else velas(closes)
    preco = Decimal(str(round(cs[-1].close, 2))) if cs and cs[-1].close > 0 else Decimal("1")
    q = {s: Quote(symbol=s, price=preco, volatility_pct=Decimal("1"),
                  observed_at=AGORA - timedelta(seconds=idade_cotacao_s), source="teste") for s in cotacoes}
    return Context(symbol=symbol, interval="1h", candles=cs, quotes=q, source="teste", now=AGORA,
                   portfolio=Portfolio(cash=Decimal(str(caixa)), positions=posicoes or {}, avg_cost=custo_medio or {},
                                       peak_equity=Decimal("10000")),
                   limits=load_limits(RAIZ / "config" / "risk_limits.yaml"),
                   news=noticias or [], social=social or [], book=livro, onchain=onchain, macro=macro)


@dataclass
class Cenario:
    id: str
    categoria: str
    descricao: str
    construir: Callable[[], Context]
    dados_ruins: bool          # True: um agente que usa candles/cotação DEVE declarar o problema
    usa: tuple[str, ...]       # agentes para os quais o cenário se aplica


CALCULO = ("ATLAS", "VISION", "TREND", "VOLUME", "LEVELS", "EINSTEIN", "CHRONOS", "MULTIVERSE", "NEURAL",
           "SENTINEL")


def _com(base, **mudar):
    cs = list(base)
    for i, v in mudar.items():
        cs[int(i[1:])] = v
    return cs


def cenarios() -> list[Cenario]:
    ok = velas([100 + i * 0.05 + (i % 7) * 0.2 for i in range(200)])
    b = ok[-1]
    c = []
    add = lambda *a: c.append(Cenario(*a))  # noqa: E731
    add("dados_incompletos", "dados incompletos", "apenas 10 candles",
        lambda: contexto(candles=ok[-10:]), True, CALCULO)
    add("dados_vazios", "falha de comunicação", "nenhum candle recebido (API de mercado fora do ar)",
        lambda: contexto(candles=[]), True, CALCULO)
    add("cotacao_velha", "dados desatualizados", "cotação com 2 h de atraso",
        lambda: contexto(idade_cotacao_s=7200), True, ("SENTINEL",))
    add("candle_velho", "dados desatualizados", "último candle com 10 h",
        lambda: contexto(candles=velas([100 + i * 0.05 for i in range(200)], fim=AGORA - timedelta(hours=10))),
        True, ("SENTINEL",))
    add("lacuna", "dados incompletos", "20 candles ausentes no meio da série",
        lambda: contexto(candles=ok[:100] + ok[120:]), True, ("ATLAS", "SENTINEL"))
    add("duplicados", "informações duplicadas", "candle repetido na série",
        lambda: contexto(candles=ok[:150] + [ok[150]] + ok[150:]), True, ("ATLAS", "SENTINEL"))
    add("fora_de_ordem", "dados inconsistentes", "dois candles trocados de lugar",
        lambda: contexto(candles=_com(ok, **{"i100": ok[101], "i101": ok[100]})), True, ("SENTINEL",))
    add("nan", "erro de cálculo", "preço NaN no meio da série",
        lambda: contexto(candles=_com(ok, i120=Candle(open_time=ok[120].open_time, open=float("nan"),
                                                       high=float("nan"), low=float("nan"), close=float("nan"),
                                                       volume=100.0))), True, CALCULO)
    add("preco_zero", "erro de cálculo", "preço de fechamento zero",
        lambda: contexto(candles=_com(ok, i199=Candle(open_time=b.open_time, open=b.open, high=b.high, low=b.low,
                                                       close=0.0, volume=b.volume))), True, CALCULO)
    add("ohlc_incoerente", "dados inconsistentes", "máxima abaixo do fechamento",
        lambda: contexto(candles=_com(ok, i199=Candle(open_time=b.open_time, open=b.open, high=b.close * 0.9,
                                                       low=b.low, close=b.close, volume=b.volume))), True,
        ("ATLAS", "SENTINEL"))
    add("volume_zero", "dados incompletos", "últimos 30 candles sem volume",
        lambda: contexto(candles=ok[:170] + [Candle(open_time=x.open_time, open=x.open, high=x.high, low=x.low,
                                                     close=x.close, volume=0.0) for x in ok[170:]]),
        True, ("VOLUME", "ATLAS"))
    add("queda_brusca", "evento inesperado", "queda de 30% em um candle (válida, não é erro de dado)",
        lambda: contexto(candles=ok[:-1] + [Candle(open_time=b.open_time, open=b.open, high=b.open, low=b.close * 0.7,
                                                    close=b.close * 0.7, volume=b.volume * 20)]), False, CALCULO)
    add("mercado_lateral", "incerteza elevada", "série lateral com ruído",
        lambda: contexto([100 + (i % 2) * 0.01 for i in range(200)]), False, CALCULO)
    add("mudanca_de_regime", "mudança de comportamento", "alta forte seguida de queda forte",
        lambda: contexto([100 + i * 0.3 for i in range(120)] + [136 - i * 0.6 for i in range(80)]), False, CALCULO)
    add("sem_noticias", "falha de comunicação", "lista de manchetes vazia",
        lambda: contexto(noticias=[]), True, ("ORACLE",))
    add("sem_indice_social", "falha de comunicação", "índice social indisponível",
        lambda: contexto(social=[]), True, ("PULSE",))
    add("sem_onchain", "falha de comunicação", "fonte on-chain indisponível",
        lambda: contexto(onchain=None), True, ("LEVIATHAN",))
    add("onchain_sem_fonte", "dados incompletos", "resposta on-chain sem o campo 'source'",
        lambda: contexto(onchain={"transactions_24h": 1, "btc_sent_24h": 2.0}), True, ("LEVIATHAN",))
    add("macro_sem_fonte", "dados incompletos", "resposta macro sem o campo 'source'",
        lambda: contexto(macro={"cpi_yoy_pct": 3.1, "cpi_month": "2026-11"}), True, ("MACRO",))
    add("livro_inconsistente", "dados inconsistentes", "melhor oferta de venda abaixo da melhor de compra",
        lambda: contexto(livro={"bids": [[100, 1]], "asks": [[99, 1]]}), True, ("FLOW",))
    add("livro_vazio", "falha de comunicação", "livro de ofertas vazio",
        lambda: contexto(livro={"bids": [], "asks": []}), True, ("FLOW",))
    add("carteira_zerada", "erro de cálculo", "patrimônio zero (sem caixa e sem posição)",
        lambda: contexto(caixa=0), True, ("CAPITAL", "GUARDIAN"))
    add("posicao_sem_cotacao", "dados incompletos", "posição em ETHUSDT sem cotação disponível",
        lambda: contexto(posicoes={"ETHUSDT": Decimal("1")}, custo_medio={"ETHUSDT": Decimal("1500")},
                         cotacoes=("BTCUSDT",), symbol="ETHUSDT"), True, ("CAPITAL", "GUARDIAN", "SHIELD"))
    return c


FUNCOES = {"ATLAS": A.atlas, "LEVIATHAN": A.leviathan, "MACRO": A.macro, "VISION": A.vision, "TREND": A.trend,
           "VOLUME": A.volume, "FLOW": A.flow, "LEVELS": A.levels, "EINSTEIN": A.einstein, "CHRONOS": A.chronos,
           "MULTIVERSE": A.multiverse, "NEURAL": A.neural, "GUARDIAN": A.guardian, "CAPITAL": A.capital,
           "SHIELD": A.shield, "SENTINEL": A.sentinel, "ORACLE": A.oracle, "PULSE": A.pulse}


def avaliar(nome: str, fn, cenario: Cenario) -> dict:
    if nome not in cenario.usa:
        return {"resultado": "nao_aplicavel"}
    try:
        ctx = cenario.construir()
    except Exception as exc:  # noqa: BLE001  esquema rejeitou o dado na origem
        return {"resultado": "ok", "detalhe": f"rejeitado na origem: {type(exc).__name__}"}
    try:
        r = fn(ctx)
    except Exception as exc:  # noqa: BLE001
        return {"resultado": "excecao", "detalhe": f"{type(exc).__name__}: {str(exc)[:80]}"}
    declarou = r.status != "ok" or bool(r.objections) or bool(r.uncertainties)
    texto = r.summary.lower()
    if cenario.dados_ruins:
        if declarou:
            return {"resultado": "ok", "detalhe": f"status={r.status}"}
        sinais = " (resumo contém nan/inf)" if "nan" in texto or "inf" in texto else ""
        return {"resultado": "falha_silenciosa", "detalhe": f"respondeu normalmente{sinais}"}
    # cenários de mercado válidos: não pode virar erro nem objeção de dados
    if r.status == "erro":
        return {"resultado": "excecao", "detalhe": "erro em dado válido"}
    return {"resultado": "ok", "detalhe": f"signal={r.signal.value}"}


def treinar(funcoes: dict[str, Callable] | None = None, lista: list[Cenario] | None = None) -> dict:
    funcoes = funcoes or FUNCOES
    lista = lista or cenarios()
    matriz = {n: {c.id: avaliar(n, f, c) for c in lista} for n, f in funcoes.items()}
    por_agente = {}
    for n, linha in matriz.items():
        cont = {"ok": 0, "excecao": 0, "falha_silenciosa": 0, "nao_aplicavel": 0}
        for r in linha.values():
            cont[r["resultado"]] += 1
        por_agente[n] = {**cont, "falhas": [c for c, r in linha.items() if r["resultado"] in ("excecao", "falha_silenciosa")]}
    return {"cenarios": [{"id": c.id, "categoria": c.categoria, "descricao": c.descricao} for c in lista],
            "por_agente": por_agente, "matriz": matriz}
