"""Fase 12: administração da IA sem cobrança, teto mensal do painel, custo e latência por agente."""
import pytest

from conftest import ROOT
from palacio.ai.gateway import Gateway
from palacio.ai.providers import PROVIDERS, AIError, Provider
from palacio.schemas import utcnow
from palacio.store import Store
from test_fase09 import ENV, answer, build


def gateway(store, env=None, post=None, get=None, monthly=20.0):
    providers = {n: Provider(n, env or {}, post or (lambda *a: pytest.fail("chamou o modelo")),
                             get or (lambda *a: pytest.fail("chamou a rede"))) for n in PROVIDERS}
    return Gateway(ROOT / "config/models.yaml", store, providers, max_daily_usd=0.66, max_monthly_usd=monthly)


def test_verificacao_sem_chave_nao_acessa_a_rede():
    r = gateway(Store()).check_provider("claude")
    assert r == {"provedor": "claude", "ok": False, "motivo": "chave ausente no servidor", "latencia_ms": None}


def test_verificacao_usa_so_a_lista_de_modelos_gratuita():
    chamadas = []

    def get(url, headers, timeout):
        chamadas.append((url, headers["anthropic-version"]))
        return {"data": [{"id": "claude-haiku-5-5"}]}
    r = gateway(Store(), ENV, get=get).check_provider("claude")
    assert r["ok"] and r["latencia_ms"] is not None
    assert chamadas == [("https://api.anthropic.com/v1/models?limit=1", "2023-06-01")]

    def recusa(url, headers, timeout):
        raise AIError("HTTP 401 (chave recusada)")
    r = gateway(Store(), ENV, get=recusa).check_provider("claude")
    assert not r["ok"] and "recusada" in r["motivo"]


def test_teto_mensal_do_painel_nunca_passa_o_do_servidor(engine):
    store = Store()
    _, _, g = build(engine, store, lambda *a: answer("WAIT"), ENV, monthly=20.0)
    assert g.monthly_ceiling == 20.0                                      # padrão do painel = US$ 20
    store.put("ai_config", {"budget": {"paid_calls_authorized": True, "daily_cost_usd": 2.0, "monthly_cost_usd": 50}})
    assert g.monthly_ceiling == 20.0                                      # servidor manda
    store.put("ai_config", {"budget": {"paid_calls_authorized": True, "daily_cost_usd": 2.0, "monthly_cost_usd": 0}})
    assert g.why_disconnected("MAGNUS").endswith("orçamento mensal zerado no painel")
    store.put("ai_config", {"budget": {"paid_calls_authorized": True, "daily_cost_usd": 2.0,
                                       "monthly_cost_usd": 0.005}})
    with pytest.raises(AIError, match="mensal"):                          # 1000+100 tokens Sonnet ≈ US$ 0,003 + reserva
        for _ in range(3):
            g.ask("MAGNUS", "s", {})


def test_relatorio_mensal_por_agente_com_falhas_e_latencia():
    store = Store()
    g = gateway(store)
    agora = utcnow()
    for agente, status, custo, lat in (("MAGNUS", "ok", 0.01, 900), ("MAGNUS", "ok", 0.02, 1100),
                                       ("MAGNUS", "falha", 0.0, 30000), ("SUPERVISOR", "formato_invalido", 0.001, 500)):
        store.db.execute("INSERT INTO ai_calls(at,day,agent,provider,model,tokens,cost_usd,latency_ms,status) "
                         "VALUES (?,?,?,?,?,?,?,?,?)", (agora.isoformat(), agora.date().isoformat(), agente,
                                                        "claude", "m", 100, custo, lat, status))
    r = g.month_report()
    m = r["por_agente"]["MAGNUS"]
    assert (m["chamadas"], m["ok"], m["falhas"]) == (3, 2, 1)
    assert m["latencia_media_ms"] == 1000 and m["taxa_de_falha"] == pytest.approx(1 / 3, abs=1e-4)
    assert r["por_agente"]["SUPERVISOR"]["formato_invalido"] == 1
    assert r["custo_usd"] == pytest.approx(0.031) and r["teto_mensal_usd"] == 20.0


def test_recusa_ou_corte_do_modelo_registra_o_custo_e_nao_vira_decisao(engine):
    store = Store()

    def corte(*a):
        return {"content": [], "stop_reason": "max_tokens", "usage": {"input_tokens": 1000, "output_tokens": 700}}
    _, _, g = build(engine, store, corte, ENV, monthly=20.0)
    with pytest.raises(AIError, match="formato"):
        g.ask("MAGNUS", "s", {})
    linha = store.db.execute("SELECT status, tokens, cost_usd FROM ai_calls")[0]
    assert linha[0] == "formato_invalido" and linha[1] == 1700 and linha[2] > 0


def test_chamada_ao_modelo_pede_esforco_baixo(engine):
    corpos = []

    def post(url, headers, body, timeout):
        corpos.append(body)
        return answer("WAIT")
    _, _, g = build(engine, Store(), post, ENV, monthly=20.0)
    g.ask("SUPERVISOR", "s", {})
    assert corpos[0]["output_config"] == {"effort": "low"} and corpos[0]["model"] == "claude-haiku-5-5"


def test_dossie_da_decisao_tem_todos_os_campos_e_conta_o_processamento(engine):
    from conftest import NOW
    from test_fase09 import ctx
    from palacio.orchestrator import dossie
    pipeline, broker, _ = build(engine, Store(), lambda *a: answer("WAIT"), ENV, monthly=20.0)
    m = pipeline.run(ctx(broker, [100 + i * 0.1 for i in range(300)]))
    d = m["dossie"]
    assert set(d) >= {"contexto", "evidencias_favoraveis", "evidencias_contrarias", "qualidade_dos_dados", "risco",
                      "custos_estimados", "exposicao", "motivo", "contribuicoes", "processamento"}
    p = d["processamento"]
    assert p["esperados"] == 24 and p["recebidos"] == 24 and p["pendentes"] == 0
    assert p["analisados"] + p["descartados"] == p["recebidos"]
    assert set(d["contribuicoes"]) >= {"TREND", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS", "AUDITOR"}
    assert d["acao"] == m["decision"]["action"] and d["motivo"] == m["decision"]["rationale"]
    assert dossie.resultado_posterior([]) == {"situacao": "sem previsão registrada"}
    assert dossie.resultado_posterior([{"agent": "TREND", "signal": "SELL", "return_pct": None, "correct": None}])["situacao"] == "pendente"
    r = dossie.resultado_posterior([{"agent": "TREND", "signal": "SELL", "return_pct": -1.2, "correct": 1}])
    assert r["acertos"] == 1 and r["situacao"] == "resolvido"
