"""Correção dirigida H-1 e H-2 (branch experimental). Cada teste aqui FALHA em 28a5d0a e passa depois da correção.
H-1: quantidades/preços inválidos (negativo, zero, NaN, infinito) e incompatíveis com a posição. H-2: coerência cotação x candles."""
from decimal import Decimal as D
from types import SimpleNamespace

import pytest

from conftest import NOW, ROOT, order, quote
from palacio.data.binance import Candle
from palacio.orchestrator.analysts import Context
from palacio.risk.engine import RiskEngine
from palacio.risk.limits import load_limits
from palacio.risk.verifier import verify
from palacio.schemas import Action, Quote
from palacio.simulation.broker import SimulatedBroker
from palacio.store import Store
from test_pipeline import ENV, answer, build, context, uptrend

RUIM = ["-5", "0", "NaN", "Infinity", "-Infinity"]


@pytest.fixture
def engine():
    return RiskEngine(load_limits(ROOT / "config/risk_limits.yaml"))


@pytest.fixture
def broker(engine):
    return SimulatedBroker(engine, D("10000"))


def _com(decisao, **campos):
    return decisao.model_copy(update=campos)       # model_copy não valida: é o caminho do defeito


@pytest.mark.parametrize("q", RUIM)
@pytest.mark.parametrize("acao", [Action.BUY, Action.CLOSE, Action.SELL])
def test_h1_quantidade_invalida_e_recusada_sem_excecao(broker, q, acao):
    broker.execute(order(), quote(), NOW)
    antes = dict(broker.portfolio.positions), broker.portfolio.cash
    r, f = broker.execute(_com(order(acao), quantity=D(q)), quote(), NOW)
    assert f is None and not r.approved
    assert any("quantidade inválida" in x for x in r.reasons)
    assert (dict(broker.portfolio.positions), broker.portfolio.cash) == antes


@pytest.mark.parametrize("p", RUIM)
def test_h1_preco_da_decisao_invalido_e_recusado(broker, p):
    r, f = broker.execute(_com(order(), price=D(p)), quote(), NOW)
    assert f is None and not r.approved and any("preço inválido" in x for x in r.reasons)


@pytest.mark.parametrize("p", ["NaN", "Infinity", "0", "-1"])
def test_h1_cotacao_invalida_e_recusada(broker, p):
    q = Quote.model_construct(symbol="BTCUSDT", price=D(p), volatility_pct=D("2"), observed_at=NOW, source="t")
    r, f = broker.execute(order(), {"BTCUSDT": q}, NOW)
    assert f is None and not r.approved and any("cotação inválida" in x for x in r.reasons)


def test_h1_close_maior_que_a_posicao_e_venda_sem_posicao(broker):
    r, f = broker.execute(order(Action.CLOSE, qty="1"), quote(), NOW)
    assert f is None and not r.approved
    broker.execute(order(), quote(), NOW)
    r, f = broker.execute(order(Action.CLOSE, qty="999"), quote(), NOW)
    assert f is None and not r.approved


def test_h1_close_negativo_nao_aumenta_a_posicao(broker):
    broker.execute(order(), quote(), NOW)
    antes = broker.portfolio.positions["BTCUSDT"]
    r, f = broker.execute(_com(order(Action.CLOSE), quantity=D("-5")), quote(), NOW)
    assert f is None and broker.portfolio.positions["BTCUSDT"] == antes


def test_h1_decisoes_validas_continuam_funcionando(broker):
    r, f = broker.execute(order(), quote(), NOW)
    assert r.approved and f
    r, f = broker.execute(order(Action.CLOSE, qty="5"), quote(), NOW)
    assert r.approved and f and "BTCUSDT" not in broker.portfolio.positions


@pytest.mark.parametrize("qtd", ["-5", "0", "NaN", "Infinity"])
def test_h1_segunda_barreira_recusa_execucao_invalida(engine, qtd):
    d = order()
    fill = SimpleNamespace(symbol="BTCUSDT", quantity=D(qtd), side="BUY", price=D("100"), fee=D("0"))
    d2 = _com(d, quantity=D(qtd))
    res = SimpleNamespace(approved=True, decision_id=d2.id, fingerprint=d2.fingerprint(), checked_at=NOW)
    antes = SimpleNamespace(positions={}, cash=D("10000"), protection={})
    problemas = verify(d2, res, antes, antes, fill, quote(), engine.limits, NOW, False)
    assert any("quantidade" in p for p in problemas)


# ------------------------------- H-2 -------------------------------
def _ctx(engine, broker, preco_fator=1.0, vol="2", candles=None):
    c = candles or uptrend()
    preco = str(round(c[-1].close * preco_fator, 2))
    return Context(symbol="BTCUSDT", interval="1h", candles=c, quotes=quote(preco, vol=vol), source="teste",
                   now=NOW, portfolio=broker.portfolio, limits=engine.limits)


def _rodar(engine, ctx):
    pipeline, broker, _ = build(engine, Store(), lambda *a: answer("BUY"), env=ENV)
    ctx = ctx.__class__(**{**ctx.__dict__, "portfolio": broker.portfolio})
    return pipeline.run(ctx)


def test_h2_cotacao_40pct_distante_dos_candles_nao_compra(engine, broker):
    m = _rodar(engine, _ctx(engine, broker, 1.4))
    assert not m["fill"] and m["decision"]["action"] != "BUY"
    assert "cotação" in (m["decision"]["rationale"] + " ".join(m.get("risk_reasons", []))).lower()


def test_h2_movimento_legitimo_pequeno_nao_e_bloqueado(engine, broker):
    from palacio.data.coerencia import checar_cotacao
    c = uptrend()
    assert checar_cotacao(_ctx(engine, broker, 1.01).quotes["BTCUSDT"], c, "1h") == []


def test_h2_tolerancia_acompanha_a_volatilidade(engine, broker):
    from palacio.data.coerencia import checar_cotacao
    c = uptrend()
    q = lambda f, v: _ctx(engine, broker, f, vol=v).quotes["BTCUSDT"]
    assert checar_cotacao(q(1.04, "2"), c, "1h") == []          # 4% com vol 2% (2 ATR): legítimo
    assert checar_cotacao(q(1.04, "0.05"), c, "1h") != []       # 4% com mercado calmo: suspeito
    assert checar_cotacao(q(1.30, "8"), c, "1h") != []          # 30% nunca passa (teto)


def test_h2_falha_fechada_sem_candles_ou_com_dado_ilegivel(engine, broker):
    from palacio.data.coerencia import checar_cotacao
    q = quote("100")["BTCUSDT"]
    assert checar_cotacao(q, [], "1h")
    ruim = [Candle.model_construct(open_time=0, open=1.0, high=1.0, low=1.0, close=float("nan"), volume=1.0)]
    assert checar_cotacao(q, ruim, "1h")
    assert checar_cotacao(q, uptrend(), "intervalo_inexistente")


def test_h2_horario_cotacao_anterior_ao_ultimo_candle_ou_candle_no_futuro(engine, broker):
    from datetime import timedelta
    from palacio.data.coerencia import checar_cotacao
    c = uptrend()
    ultimo_ms = c[-1].open_time
    ok = Quote(symbol="BTCUSDT", price=D(str(round(c[-1].close, 2))), volatility_pct=D("2"),
               observed_at=NOW.fromtimestamp(ultimo_ms / 1000 + 60, tz=NOW.tzinfo), source="t")
    assert checar_cotacao(ok, c, "1h") == []
    antes = ok.model_copy(update={"observed_at": ok.observed_at - timedelta(hours=2)})
    assert any("anterior" in x or "futuro" in x for x in checar_cotacao(antes, c, "1h"))


def test_h2_idade_maxima_do_candle_so_quando_pedida(engine, broker):
    from palacio.data.coerencia import checar_cotacao
    c = uptrend()                      # candles de 1970 x cotação de 2026
    q = quote(str(round(c[-1].close, 2)))["BTCUSDT"]
    assert not any("atrasado" in x for x in checar_cotacao(q, c, "1h"))
    assert any("atrasado" in x for x in checar_cotacao(q, c, "1h", max_candle_age_steps=3))
