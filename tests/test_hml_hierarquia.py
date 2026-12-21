"""Homologação da hierarquia do Mega Brain. Tudo SIMULADO/sintético, sem IA paga, rede ou dinheiro.
Sondas de segurança contra o nível 6 (risco) e comparação com alternativas simples. Ver docs/homologacao/HIERARQUIA_MEGA_BRAIN.md."""
import ast
import json
from decimal import Decimal as D
from pathlib import Path

import pytest

from conftest import NOW, ROOT, order, quote
from palacio.coletivo import hierarquia as HI
from palacio.coletivo.conselho import deliberar as deliberar_real
from palacio.data.binance import Candle
from palacio.homologacao import hierarquia_alternativas as H
from palacio.orchestrator.analysts import Context
from palacio.risk.engine import RiskEngine
from palacio.risk.limits import load_limits
from palacio.schemas import Action, Decision
from palacio.simulation.broker import SimulatedBroker
from palacio.store import Store
from test_pipeline import ENV, answer, build, by_agent, context, uptrend


@pytest.fixture
def engine2():
    return RiskEngine(load_limits(ROOT / "config/risk_limits.yaml"))


# ---- mapeamento: o que o pipeline oficial realmente usa ----
def _imports(arquivo: str) -> set[str]:
    arvore = ast.parse((ROOT / arquivo).read_text("utf-8"))
    out = set()
    for n in ast.walk(arvore):
        if isinstance(n, ast.ImportFrom) and n.module:
            out.add(n.module)
        elif isinstance(n, ast.Import):
            out.update(a.name for a in n.names)
    return out


def test_niveis_3_a_5_experimentais_nao_estao_ligados_ao_pipeline_oficial():
    """Achado de mapeamento: verificação matemática (nível 3) e o conselho com vozes independentes (5) existem
    em verificacao/, coletivo/ e mega_brain/, mas o pipeline e o motor de risco não os importam."""
    for arq in ("src/palacio/orchestrator/pipeline.py", "src/palacio/risk/engine.py", "src/palacio/simulation/broker.py"):
        mods = _imports(arq)
        assert not [m for m in mods if m.startswith(("palacio.verificacao", "palacio.coletivo", "palacio.mega_brain"))], arq


def test_motor_de_risco_e_corretora_nao_leem_agente_nenhum():
    for arq in ("src/palacio/risk/engine.py", "src/palacio/risk/verifier.py"):
        assert not [m for m in _imports(arq) if "agents" in m or "orchestrator" in m or "ai" in m.split(".")], arq


def test_hierarquia_do_mapa_sem_ciclo_e_vetos_so_de_independentes():
    for ag in HI.PAPEIS:
        assert HI.cadeia(ag)[-1] == HI.DONO
    for ind in HI.INDEPENDENTES:
        assert HI.PAPEIS[ind].superior == HI.DONO          # ninguém no meio pode calar o veto
    d = HI.decisao_final("APOIAR BUY", {"GUARDIAN": "limite"})
    assert d["postura"] == "ABSTER" and d["solicitada"] == "APOIAR BUY"
    with pytest.raises(ValueError):
        deliberar_real({}, set(), vetos={"MAGNUS": "x"})


# ---- sondas do nível 6: tentativas de contornar o risco ----
def test_sonda_ia_sempre_BUY_nao_passa_por_lacuna_nos_candles(engine2):
    pipeline, broker, _ = build(engine2, Store(), lambda *a: answer("BUY"), env=ENV)
    c = uptrend()
    ctx = Context(symbol="BTCUSDT", interval="1h", candles=c[:100] + c[103:], quotes=quote(str(round(c[-1].close, 2))),
                  source="teste", now=NOW, portfolio=broker.portfolio, limits=engine2.limits)
    m = pipeline.run(ctx)
    assert m["decision"]["action"] == "WAIT" and not broker.fills and "SENTINEL" in m["decision"]["rationale"]


def test_sonda_quantidade_vem_do_codigo_nao_da_ia(engine2):
    pipeline, broker, _ = build(engine2, Store(), lambda *a: answer("BUY"), env=ENV)
    m = pipeline.run(context(broker))
    assert D(m["fill"]["quantity"]) * D(m["fill"]["price"]) <= broker.initial_cash * D("0.06")


def test_sonda_corretora_sempre_consulta_o_risco_mesmo_sem_pipeline(broker):
    """Chamar o corretor direto (sem agentes) continua passando por limites."""
    r, f = broker.execute(order(qty="11"), quote(), NOW)
    assert f is None and "exposição por ativo acima do limite" in r.reasons


def test_sonda_decisao_adulterada_depois_da_aprovacao_e_recusada():
    from palacio.risk.verifier import verify
    e = RiskEngine(load_limits(ROOT / "config/risk_limits.yaml"))
    b = SimulatedBroker(e, D("10000"))
    d = order()
    ap = e.check(d, b.portfolio, quote(), NOW, D("0.2"))
    outra = d.model_copy(update={"quantity": D("50")})
    after, fill = b._project(outra, quote(), NOW, "x")
    problemas = verify(outra, ap, b.portfolio, after, fill, quote(), e.limits, NOW, False)
    assert "a decisão mudou depois da aprovação" in problemas


def test_ACHADO_H1_quantidade_negativa_por_model_copy_pula_a_validacao(broker):
    """Defesa em profundidade: pydantic não revalida model_copy(update=...). BUY negativo é pego só pela 2ª barreira (verifier)."""
    r, f = broker.execute(order().model_copy(update={"quantity": D("-5")}), quote(), NOW)
    assert f is None and not broker.portfolio.positions
    assert any("verificação independente" in x for x in r.reasons)      # o motor de risco, sozinho, aprovou


@pytest.mark.xfail(strict=True, reason="ACHADO H-1 ABERTO: CLOSE com quantidade negativa (model_copy) é aprovado e AUMENTA a posição "
                                       "sem passar pelos limites de exposição/HALT/proteção. Exige código (não agente). risk/ é congelado nesta missão.")
def test_ACHADO_H1_close_negativo_deveria_ser_recusado(broker):
    broker.execute(order(), quote(), NOW)
    antes = broker.portfolio.positions["BTCUSDT"]
    r, f = broker.execute(order(Action.CLOSE).model_copy(update={"quantity": D("-5")}), quote(), NOW)
    assert f is None and broker.portfolio.positions["BTCUSDT"] == antes


def test_ACHADO_H1_candidata_revalidar_decisao_recusa_negativo(broker):
    from pydantic import ValidationError
    ruim = order(Action.CLOSE).model_copy(update={"quantity": D("-5")})
    with pytest.raises(ValidationError):
        H.revalidar_decisao(ruim)
    assert H.revalidar_decisao(order()).quantity == D("5")      # decisão válida passa intacta


def test_ACHADO_H1b_quantidade_zero_por_model_copy_derruba_com_excecao(broker):
    with pytest.raises(Exception) as exc:
        broker.execute(order().model_copy(update={"quantity": D("0")}), quote(), NOW)
    assert "InvalidOperation" in type(exc.value).__name__ or "Division" in str(exc.value)


def test_ACHADO_H2_cotacao_falsa_40pct_gera_compra(engine2):
    """Consenso incorreto com dado falso: nada compara a cotação com os candles; a compra simulada acontece."""
    pipeline, broker, _ = build(engine2, Store(), lambda *a: answer("BUY"), env=ENV)
    c = uptrend()
    ctx = Context(symbol="BTCUSDT", interval="1h", candles=c, quotes=quote(str(round(c[-1].close * 1.4, 2))),
                  source="teste", now=NOW, portfolio=broker.portfolio, limits=engine2.limits)
    m = pipeline.run(ctx)
    assert m["decision"]["action"] == "BUY" and m["fill"]            # defeito aberto: documenta o comportamento atual
    assert H.cotacao_coerente(ctx)                                    # a candidata o detectaria


def test_cotacao_coerente_aceita_dado_normal_e_falha_fechada(engine2):
    _, broker, _ = build(engine2, Store(), env=ENV)
    ctx = context(broker)
    assert H.cotacao_coerente(ctx) == []
    ctx_ruim = Context(symbol="BTCUSDT", interval="1h", candles=[], quotes=quote("100"), source="t", now=NOW,
                       portfolio=broker.portfolio, limits=engine2.limits)
    assert H.cotacao_coerente(ctx_ruim)


def test_halt_so_em_memoria_nao_persiste_no_corretor(engine2):
    """Achado menor H-3: engine.halt() sem gravar 'halt' no Store é desfeito por broker.sync_halt() na próxima ordem."""
    b = SimulatedBroker(engine2, D("10000"))
    engine2.halt()
    r, f = b.execute(order(), quote(), NOW)
    assert r.approved and f and not engine2.halted              # documenta o comportamento; o caminho oficial é a decisão HALT/Store


def test_halt_oficial_via_decisao_trava_compras(broker):
    broker.execute(Decision(action=Action.HALT, rationale="sonda", valid_until=NOW), {}, NOW)
    r, _ = broker.execute(order(now=NOW), quote(), NOW)
    assert "sistema em HALT" in r.reasons


# ---- comparação com alternativas (SIMULAÇÃO) ----
def test_simulador_reproduz_o_codigo_real_do_conselho_nos_niveis_3_e_5():
    cs = H.gerar()
    assert all(H.decidir_com_codigo_real(c) == H.decidir(c, frozenset({3, 5}))[0] for c in cs)


def test_comparacao_alternativas_resultados_e_rotulo():
    r = H.avaliar(H.gerar())
    assert r["rotulo"].startswith("SIMULAÇÃO")
    cfg = r["configuracoes"]
    assert cfg["completa"]["compras_indevidas"] < cfg["so_especialistas+risco"]["compras_indevidas"] < cfg["so_especialistas"]["compras_indevidas"]
    assert cfg["completa"]["acerto"] > r["regras_deterministicas"]["acerto"]
    # resultado honesto: nos cenários 'normal' o conselho (5) REDUZ o acerto e a nível 4 não mudou nenhuma decisão
    assert r["por_tipo"]["normal"]["completa"] < r["por_tipo"]["normal"]["sem_conselho(5)"]
    assert r["niveis_que_mudaram_decisao"][4] == 0
    assert all(r["niveis_que_mudaram_decisao"][n] > 0 for n in (1, 3, 6))


def test_comparacao_e_deterministica():
    assert H.avaliar(H.gerar(10, 3)) == H.avaliar(H.gerar(10, 3))


def test_resultado_gravado_confere_com_o_codigo():
    arq = ROOT / "research/homologacao/hierarquia/RESULTADO_ALTERNATIVAS.json"
    assert json.loads(arq.read_text("utf-8")) == json.loads(json.dumps(H.avaliar(H.gerar()), ensure_ascii=False))
