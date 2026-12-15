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
    with pytest.raises(AIError, match="formato|teto de saída|recusou"):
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
    assert corpos[0]["output_config"]["effort"] == "low" and corpos[0]["model"] == "claude-haiku-5-5"
    assert corpos[0]["output_config"]["format"]["type"] == "json_schema"   # Fase 18: resposta estruturada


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


def _prev(store, i, agente, sinal, certo, due, simbolo="BTCUSDT"):
    store.db.execute("INSERT INTO predictions(meeting_id,agent,mode,model,symbol,interval,signal,price,created_ms,"
                     "due_ms,return_pct,correct) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                     (f"m{i}", agente, "calculo", None, simbolo, "1h", sinal, 100.0, due - 10, due,
                      1.0 if certo else -1.0, 1 if certo else 0))


def test_memoria_cientifica_detecta_deterioracao_e_erro_recorrente_sem_futuro():
    from palacio import aprendizado
    store = Store()
    for i in range(40):                                   # 20 acertos e depois 20 erros
        _prev(store, i, "TREND", "SELL", i < 20, 1000 + i)
    _prev(store, 99, "TREND", "SELL", True, 10_000)       # vence no futuro: não pode contar
    d = aprendizado.desempenho_por_agente(store, 1039)
    assert d["TREND"]["resolvidas"] == 40 and d["TREND"]["deterioracao"] is True
    assert d["TREND"]["anteriores"] == 1.0 and d["TREND"]["recentes"] == 0.0
    assert aprendizado.desempenho_por_agente(store, 1019)["TREND"]["deterioracao"] is False
    assert aprendizado.erros_recorrentes(store, 1039) == []              # 50%: não é erro recorrente
    for i in range(12):                                                 # ETH: 3 acertos em 12
        _prev(store, 200 + i, "TREND", "BUY", i < 3, 2000 + i, "ETHUSDT")
    assert aprendizado.erros_recorrentes(store, 2011) == [
        {"agente": "TREND", "ativo": "ETHUSDT", "sinal": "BUY", "casos": 12, "taxa_de_acerto": 0.25}]
    assert aprendizado.erros_recorrentes(store, 2008) == []              # antes: só 9 casos conhecidos


def test_oportunidade_perdida_fontes_e_regime():
    from palacio import aprendizado
    store = Store()
    reunioes = []
    for i in range(100):
        atr = 1.0 if i < 76 else 2.0
        reunioes.append({"id": f"m{i}", "symbol": "BTCUSDT", "at": f"2026-12-{1 + i // 24:02d}T{i % 24:02d}:00:00+00:00",
                         "decision": {"action": "WAIT"},
                         "reports": [{"agent": "ATLAS", "status": "ok", "summary": f"preço 1, ATR {atr:.2f}%"},
                                     {"agent": "ORACLE", "status": "desconectado", "summary": "fonte fora"}]})
    _prev(store, 5, "TREND", "BUY", True, 50)
    _prev(store, 6, "TREND", "BUY", False, 51)
    perdidas = aprendizado.oportunidades_perdidas(store, 10**13, reunioes)
    assert [p["reuniao"] for p in perdidas] == ["m5"]
    f = aprendizado.fontes(reunioes)
    assert f["ORACLE"]["desatualizada"] and not f["ATLAS"]["desatualizada"]
    r = aprendizado.mudanca_de_regime(reunioes)["BTCUSDT"]
    assert r["situacao"] == "volatilidade subiu" and r["razao"] == 2.0
    assert aprendizado.mudanca_de_regime(reunioes[:50])["BTCUSDT"]["situacao"] == "amostra insuficiente"


def test_conselho_recebe_alertas_de_aprendizado(engine):
    from test_fase09 import ctx
    corpos = []

    def post(url, headers, body, timeout):
        corpos.append(body["messages"][0]["content"])
        return answer("WAIT")
    pipeline, broker, _ = build(engine, Store(), post, ENV, monthly=20.0, por_evento=False)
    pipeline.run(ctx(broker, [100 + i * 0.1 for i in range(300)]))
    assert corpos and all("agentes_em_deterioracao" in c for c in corpos)


def test_fase18_resposta_cortada_nunca_e_aceita_e_deixa_evidencia(engine):
    """Reuniões 04:00 e 05:00 de 15/12: saída parou no teto. Fase 18: nem um JSON aparentemente completo é aceito
    de uma resposta cortada; o início do texto fica como evidência."""
    store = Store()
    completo = '{"summary": "Tendência neutra.", "signal": "WAIT", "objections": [], "uncertainties": []}\n\nExplicação longa'

    def corte_com_json(*a):
        return {"content": [{"type": "text", "text": completo}], "stop_reason": "max_tokens",
                "usage": {"input_tokens": 1000, "output_tokens": 700}}
    _, _, g = build(engine, store, corte_com_json, ENV, monthly=20.0)
    with pytest.raises(AIError, match="teto de saída"):
        g.ask("MAGNUS", "s", {})
    det = store.db.execute("SELECT in_tokens, out_tokens, stop_reason, estruturada FROM ai_calls_detalhe")
    assert det == [(1000, 700, "max_tokens", 1)]

    def corte_sem_json(*a):
        return {"content": [{"type": "text", "text": "Vou analisar os dados com cuidado. Primeiro"}], "stop_reason": "max_tokens",
                "usage": {"input_tokens": 1000, "output_tokens": 700}}
    _, _, g = build(engine, Store(), corte_sem_json, ENV, monthly=20.0)
    with pytest.raises(AIError, match='teto de saída.*início da resposta: "Vou analisar'):
        g.ask("MAGNUS", "s", {})


def test_fase17_instrucao_limita_o_tamanho_da_resposta():
    from palacio.ai.gateway import INSTRUCTIONS
    assert "no máximo 2 frases" in INSTRUCTIONS and "Nada fora do JSON" in INSTRUCTIONS


def test_fase18_formato_estruturado_recusado_segue_sem_ele_sem_custo_extra(engine):
    from palacio.ai.providers import AIError as Erro
    corpos = []

    def post(url, headers, body, timeout):
        corpos.append(body)
        if "format" in body["output_config"]:
            raise Erro("HTTP 400")
        return answer("WAIT")
    store = Store()
    _, _, g = build(engine, store, post, ENV, monthly=20.0)
    assert g.ask("SUPERVISOR", "s", {}).signal.value == "WAIT"
    assert len(corpos) == 2 and corpos[1]["output_config"] == {"effort": "low"}
    assert store.db.execute("SELECT status FROM ai_calls") == [("ok",)]
    assert store.db.execute("SELECT estruturada FROM ai_calls_detalhe") == [(0,)]
