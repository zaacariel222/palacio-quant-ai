"""Fase 06.4 — carteira virtual por conta: cada conta vê só a própria carteira, ordens e histórico.

Antes desta correção o backend tinha uma carteira única: duas contas viam a mesma carteira e o mesmo histórico
(bloqueio da beta multiusuário, registrado em docs/fase-06-4). Somente simulação; tokens de teste locais.
"""
from decimal import Decimal as D

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from conftest import NOW, order, quote  # noqa: E402
from palacio.api.app import create_app  # noqa: E402
from palacio.auth import Auth  # noqa: E402
from palacio.chat import facts  # noqa: E402
from palacio.schemas import Action, utcnow  # noqa: E402
from test_access import URL, bearer, client, jwks, service  # noqa: E402,F401

ROTAS = ("wallet", "orders", "history", "portfolio", "performance", "portfolio/returns")


def _como(client, sub, session, role="visualizador", **q):
    h = bearer(role=role, sub=sub, session=session)
    return {r: client.get(f"/api/{r}", headers=h, params=q).json() for r in ROTAS}


def _compra_do_conselho(service):
    """Conta A já existe; o conselho decide BUY; a decisão é replicada e o risco de cada conta decide."""
    return service.contas.replicar(order(qty="1", price="100"), quote("100"), NOW, D("10000"))


def test_cada_conta_ve_somente_a_propria_carteira(client, service):
    _como(client, "conta-a", "sa")                       # cria a carteira da conta A
    assert _compra_do_conselho(service) == 1             # só A existia: só A executa
    a, b = _como(client, "conta-a", "sa"), _como(client, "conta-b", "sb")
    assert a != b
    assert len(a["orders"]) == 1 and len(a["history"]) == 1 and a["wallet"]["open_positions"]
    assert a["wallet"]["carteira"] == "conta"
    assert b["orders"] == [] and b["history"] == [] and b["wallet"]["open_positions"] == []
    assert b["wallet"]["cash"] == 10000.0 and b["wallet"]["trades"] == 0
    # a carteira do sistema (conselho) não vaza para nenhuma das duas
    sistema = client.get("/api/wallet", headers={"authorization": "Bearer segredo"}).json()
    assert sistema["carteira"] == "sistema" and sistema != a["wallet"]


def test_rotas_de_compatibilidade_tambem_isolam(client, service):
    _como(client, "conta-a", "sa")
    _compra_do_conselho(service)
    ha, hb = bearer(sub="conta-a", session="sa"), bearer(sub="conta-b", session="sb")
    assert client.get("/portfolio", headers=ha).json()["positions"]
    assert client.get("/portfolio", headers=hb).json()["positions"] == []
    assert client.get("/wallet", headers=hb).json()["trades"] == 0


def test_carteira_do_sistema_so_para_administrador(client):
    assert client.get("/api/wallet", headers=bearer(sub="c", session="s"), params={"conta": "sistema"}).status_code == 403
    adm = client.get("/api/wallet", headers=bearer(role="administrador", sub="adm", session="s2"), params={"conta": "sistema"})
    assert adm.status_code == 200 and adm.json()["carteira"] == "sistema"


def test_protecao_roda_em_cada_carteira_de_conta(client, service):
    _como(client, "conta-a", "sa")
    _compra_do_conselho(service)
    conta = service.contas.de("conta-a")
    assert conta.broker.snapshot().positions
    service.contas.proteger(lambda s: quote("50", at=utcnow())[s])  # queda forte com cotação atual: stop-loss da conta A
    assert not conta.broker.snapshot().positions
    origens = [f["origin"] for f in conta.store.fills()]
    assert origens[-1] in ("stop_loss", "liquidacao")


def test_venda_do_conselho_nao_vende_a_descoberto_na_conta(client, service):
    _como(client, "conta-b", "sb")
    assert service.contas.replicar(order(Action.SELL, qty="1"), quote("100"), NOW, D("10000")) == 0
    assert service.contas.de("conta-b").store.orders() == []


def test_conversa_ve_so_a_carteira_de_quem_pergunta(client, service):
    _como(client, "conta-a", "sa")
    _compra_do_conselho(service)
    assert facts(service, "ATLAS", "conta-a")["carteira"]["trades"] == 1
    assert facts(service, "ATLAS", "conta-b")["carteira"]["trades"] == 0


def test_sem_carteira_por_conta_falha_fechado(client, service):
    service.contas = None                                 # ex.: PostgreSQL, ainda sem carteira por conta
    r = client.get("/api/wallet", headers=bearer(sub="conta-a", session="sa"))
    assert r.status_code == 503 and "fechado" in r.json()["detail"]


def test_acesso_de_clientes_fechado_por_padrao(service):
    fechado = TestClient(create_app(service, token="segredo", start_worker=False,
                                    auth=Auth(service.store, {"SUPABASE_URL": URL}, "segredo", jwks)))
    r = fechado.get("/api/auth/me", headers=bearer(sub="cliente", session="s1"))
    assert r.status_code == 403 and r.json()["code"] == "clientes_fechado"
    assert fechado.get("/api/auth/me", headers=bearer(role="operador", sub="op", session="s2")).status_code == 200


def test_carteira_por_conta_tambem_com_postgresql(tmp_path, target):
    """Implantação (VPS): banco principal PostgreSQL + carteiras por conta no volume compartilhado."""
    from palacio.service import Service
    from palacio.data.binance import BinanceClient
    from test_service_api import env_for, fake
    sem = Service(env_for(tmp_path, target), BinanceClient(fake, sleep=lambda s: None))
    if "://" in target:
        assert sem.contas is None                      # sem diretório: falha fechada, nunca a carteira de todos
    com = Service({**env_for(tmp_path, target), "PALACIO_CONTAS_DIR": str(tmp_path / "contas")},
                  BinanceClient(fake, sleep=lambda s: None))
    assert com.contas is not None
    com.contas.de("conta-a")
    assert com.contas.replicar(order(qty="1", price="100"), quote("100"), NOW, D("10000")) == 1
    assert com.wallet(com.conta_de("conta-a"))["trades"] == 1
    assert com.wallet(com.conta_de("conta-b"))["trades"] == 0
    assert com.wallet()["carteira"] == "sistema" and com.wallet()["trades"] == 0


def test_compose_compartilha_e_faz_backup_das_carteiras_por_conta():
    from conftest import ROOT
    compose = (ROOT / "docker-compose.yml").read_text("utf-8")
    assert "PALACIO_CONTAS_DIR: /app/data/contas" in compose and "palacio.backup_contas" in compose


def test_limites_do_vps_cobrem_todos_os_servicos():
    import yaml
    from conftest import ROOT
    base = yaml.safe_load((ROOT / "docker-compose.yml").read_text("utf-8"))["services"]
    vps = yaml.safe_load((ROOT / "infra/docker-compose.vps.yml").read_text("utf-8"))["services"]
    assert set(base) <= set(vps) and set(vps) - set(base) <= {"telegram"} and all("mem_limit" in s for s in vps.values())


def test_fase09_duas_contas_operando_ao_mesmo_tempo_ficam_isoladas(client, service):
    """Fase 09: operações sintéticas controladas nas duas contas, com tamanhos diferentes, em ambiente temporário."""
    _como(client, "conta-a", "sa"), _como(client, "conta-b", "sb")
    a_store, b_store = service.contas.de("conta-a"), service.contas.de("conta-b")
    a_store.broker.execute(order(qty="2", price="100"), quote("100"), NOW)
    b_store.broker.execute(order(qty="5", price="100"), quote("100"), NOW)
    a, b = _como(client, "conta-a", "sa"), _como(client, "conta-b", "sb")
    assert [o["quantity"] for o in a["orders"]] != [o["quantity"] for o in b["orders"]]
    assert len(a["orders"]) == len(b["orders"]) == 1
    assert a["wallet"]["cash"] != b["wallet"]["cash"]          # cada caixa reflete só a própria compra
    # parâmetro de outra conta na URL não muda nada: a conta vem só do token
    assert _como(client, "conta-a", "sa", conta="conta-b", user_id="conta-b") == a


def test_fase094_curva_e_rentabilidade_por_conta(client, service):
    """Cada conta tem a própria curva de patrimônio e rentabilidade; períodos sem histórico ficam nulos."""
    _como(client, "conta-a", "sa"), _como(client, "conta-b", "sb")
    service.contas.de("conta-a").broker.execute(order(qty="2", price="100"), quote("100"), NOW)
    service._patrimonio_contas()
    a, b = _como(client, "conta-a", "sa"), _como(client, "conta-b", "sb")
    assert len(a["performance"]) == len(b["performance"]) == 1
    assert a["performance"][0]["equity"] != b["performance"][0]["equity"] or a["performance"][0]["cash"] != b["performance"][0]["cash"]
    r = a["portfolio/returns"]
    assert r["carteira"] == "conta" and r["pontos_na_curva"] == 1 and r["acumulada_pct"] is not None
    assert r["semana_pct"] is None and r["mes_pct"] is None      # sem ponto há 7/30 dias: nulo, nunca estimado
    assert r["taxas_pagas"] > 0 and b["portfolio/returns"]["taxas_pagas"] == 0
