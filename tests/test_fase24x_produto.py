"""Fase 24-X — produto: parada de emergência nas carteiras de conta, contrato tela x API e cópia externa.

Somente simulação, com carteiras temporárias e tokens de teste locais.
"""
from pathlib import Path

import pytest

pytest.importorskip("fastapi")

from conftest import ROOT, order, quote  # noqa: E402
from palacio.api.app import create_app  # noqa: E402
from palacio.schemas import Action, utcnow  # noqa: E402
from test_access import URL, bearer, client, jwks, service  # noqa: E402,F401


@pytest.fixture
def cotado(service, monkeypatch):
    """Cotação atual fixa, sem rede; `preco[0]` muda o mercado."""
    preco = ["100"]
    monkeypatch.setattr(service, "_quote", lambda s, candles=None: quote(preco[0], at=utcnow(), symbol=s)[s])
    return preco


def _conselho(service, action=Action.BUY, qty="1"):
    now = utcnow()
    decisao = order(action, qty=qty, now=now)
    service._replicar({"decision": decisao.model_dump(mode="json")}, "BTCUSDT", None,
                      quote("100", at=now), now)


def _posicoes(conta):
    return conta.broker.snapshot().positions


def test_parada_do_sistema_impede_compra_nas_carteiras_de_conta(service, cotado):
    conta = service.contas.de("conta-a")
    service.emergency_stop("teste")
    _conselho(service)
    assert not _posicoes(conta) and conta.store.fills() == []
    service.resume()
    _conselho(service)
    assert _posicoes(conta), "depois da retomada a carteira volta a seguir o conselho"


def test_parada_com_liquidacao_fecha_as_carteiras_de_conta(service, cotado):
    a, vazia = service.contas.de("conta-a"), None
    _conselho(service)
    vazia = service.contas.de("conta-b")
    assert _posicoes(a) and not _posicoes(vazia)
    service.emergency_stop("teste", liquidate=True)
    service.protect()  # o sistema não tem posição: as contas precisam ser encerradas mesmo assim
    assert not _posicoes(a)
    assert a.store.fills()[-1]["side"] == "SELL"
    service.resume()
    for conta in (a, vazia):  # nenhum pedido de liquidação sobra para vender a próxima compra
        assert not conta.store.get("liquidate", False)


def test_stop_loss_da_conta_roda_sem_posicao_no_sistema(service, cotado):
    conta = service.contas.de("conta-a")
    _conselho(service)
    assert _posicoes(conta) and not service.broker.snapshot().positions
    cotado[0] = "50"
    service.protect()
    assert not _posicoes(conta)


def test_retomada_libera_conta_parada_por_decisao_halt(service, cotado):
    conta = service.contas.de("conta-a")
    _conselho(service, Action.HALT)
    assert conta.store.get("halt", False)
    service.resume()
    _conselho(service)
    assert _posicoes(conta)


# ---- contrato tela x API: rotas que o frontend instalado na VPS chama (conferidas em 19/12/2026) ----
ROTAS_DO_FRONTEND = """
GET /health
GET /api/auth/me
GET /api/auth/sessions
DELETE /api/auth/sessions/{session_id}
POST /api/auth/logout
GET /api/office
GET /api/costs
GET /api/ai/config
PUT /api/ai/budget
PUT /api/ai/agents/{agent_id}
GET /api/ai/admin
GET /api/ai/historico
POST /api/ai/verificar
GET /api/wallet
GET /api/orders
GET /api/history
GET /api/performance
GET /api/portfolio/returns
GET /api/risk
POST /api/risk/emergency-stop
GET /api/meetings
GET /api/decisions
GET /api/memory/{agent_id}
GET /api/audit
GET /api/news
GET /api/macro
GET /api/central
GET /api/relatorio-diario
GET /api/relatorio-manha
GET /api/operations/health
GET /api/agents/{agent_id}/card
GET /api/agents/{agent_id}/history
POST /api/agents/{agent_id}/chat
GET /api/strategies
GET /api/simulations
POST /api/simulations/backtest
GET /api/evaluation/{window}
GET /api/telegram
PUT /api/telegram/vinculo
DELETE /api/telegram/vinculo
POST /api/telegram/teste
GET /api/binance-testnet/status
GET /api/binance-testnet/posicoes
"""


def test_toda_rota_chamada_pelo_frontend_existe_na_api(service):
    caminhos = create_app(service, token="segredo", start_worker=False).openapi()["paths"]
    faltando = [linha for linha in ROTAS_DO_FRONTEND.split("\n") if linha
                and linha.split()[0].lower() not in caminhos.get(linha.split()[1], {})]
    assert faltando == []


def test_campos_que_as_telas_leem_existem_na_resposta(client, service, cotado):
    h = bearer(sub="conta-a", session="sa")
    client.get("/api/wallet", headers=h)
    _conselho(service)

    def get(rota):
        resposta = client.get(f"/api/{rota}", headers=h)
        assert resposta.status_code == 200, rota
        return resposta.json()

    assert {"initial_balance", "cash", "equity", "committed_capital", "realized_pnl", "unrealized_pnl", "total_pnl",
            "daily_pnl", "fees_paid", "ai_cost_usd", "drawdown_pct", "trades", "open_positions", "halted"} <= set(get("wallet"))
    assert {"created_at", "action", "symbol", "quantity", "price", "status", "reasons", "origin"} <= set(get("orders")[0])
    assert get("orders")[0]["status"] == "executada"  # a tela "Ordens" do frontend espera "filled" (defeito dele)
    assert {"created_at", "side", "symbol", "quantity", "price", "fee", "slippage", "realized_pnl"} <= set(get("history")[0])
    assert {"inicial", "acumulada_pct", "dia_pct", "semana_pct", "mes_pct", "pontos_na_curva", "primeiro_ponto",
            "taxas_pagas", "derrapagem_paga", "custo_ia_usd"} <= set(get("portfolio/returns"))
    assert {"limits", "halted"} <= set(get("risk"))
    assert {"seq", "agents"} <= set(get("office"))
    assert isinstance(get("memory/coletiva")["entries"], list)
    for agente in service.agents.values():  # o frontend chama pelo nome em minúsculas
        assert client.get(f"/api/agents/{agente.codename.lower()}/card", headers=h).status_code == 200


# ---- cópia externa ----
def test_copia_externa_envia_script_sem_retorno_de_carro():
    """Em checkout Windows o .ps1 é CRLF; sem a limpeza, o bash do servidor recebe '\\r' e o backup falha."""
    texto = (Path(ROOT) / "infra" / "puxar_backups.ps1").read_text("utf-8")
    assert '$remoto = $remoto -replace "`r", ""' in texto


# ---- achados da auditoria final: G1, M1, M2, M3 ----
def test_banco_de_conta_ilegivel_nao_impede_as_outras_protecoes(service, cotado):
    conta = service.contas.de("conta-a")
    _conselho(service)
    (service.contas.pasta / "0000estragado.db").write_bytes(b"isto nao e um banco" * 50)
    service.emergency_stop("teste", liquidate=True)
    service.protect()
    assert not _posicoes(conta)


def test_retomada_nao_libera_carteira_com_livro_divergente_e_segue_as_outras(service, cotado, monkeypatch):
    a, b = service.contas.de("conta-a"), service.contas.de("conta-b")
    for c in (a, b):
        c.store.put("halt", True)
    monkeypatch.setattr(a.broker, "reconcile", lambda: "livro divergente")
    service.resume()
    assert a.store.get("halt") and not b.store.get("halt")


def test_parada_durante_a_recotacao_nao_compra(service, cotado, monkeypatch):
    conta = service.contas.de("conta-a")

    def recotar(symbol, candles):
        service.emergency_stop("teste")
        return quote("100", at=utcnow()), utcnow()
    monkeypatch.setattr(service, "_requote", recotar)
    _conselho(service)
    assert not _posicoes(conta)
