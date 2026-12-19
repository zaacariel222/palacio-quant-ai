"""Finalização — parada de emergência de ponta a ponta e auditoria do backend.

Somente simulação: carteiras temporárias, corretora falsa, tokens de teste locais, sem rede e sem IA paga.
Nada aqui toca produção.
"""
import json
import os
import subprocess
import sys
import threading
from datetime import timedelta
from decimal import Decimal as D

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("cryptography")
from fastapi.testclient import TestClient  # noqa: E402

from conftest import ROOT, order, quote  # noqa: E402
from palacio.api.app import create_app  # noqa: E402
from palacio.auth import Auth  # noqa: E402
from palacio.exchange.testnet import TestnetClient, TestnetError  # noqa: E402
from palacio.schemas import Action, utcnow  # noqa: E402
from palacio.service import Service  # noqa: E402
from test_access import URL, bearer, client, jwks, service  # noqa: E402,F401
from test_fase10_testnet import KA, KB, SA, SB, cotacoes, decisao, fake, svc  # noqa: E402,F401
from test_service_api import env_for, fake as binance_falsa, make  # noqa: E402

PARAR = "/api/risk/emergency-stop"


def operador(session="op", sub="operador-1", aal="aal2"):
    return bearer("operador", aal=aal, session=session, sub=sub)


def fixar_preco(monkeypatch, *servicos, inicial="100"):
    preco = [inicial]
    for s in servicos:
        monkeypatch.setattr(s, "_quote", lambda symbol, candles=None: quote(preco[0], at=utcnow(), symbol=symbol)[symbol])
    return preco


@pytest.fixture
def cotado(service, monkeypatch):
    return fixar_preco(monkeypatch, service)


def conselho(servico, action=Action.BUY, qty="1"):
    now = utcnow()
    servico._replicar({"decision": order(action, qty=qty, now=now).model_dump(mode="json")}, "BTCUSDT", None,
                      quote("100", at=now), now)


def posicoes(conta):
    return conta.broker.snapshot().positions


def comprar_no_sistema(servico):
    with servico.writer():
        _, fill = servico.broker.execute(order(qty="1", now=utcnow()), quote("100", at=utcnow()), utcnow())
    assert fill


def app_de(servico):
    return TestClient(create_app(servico, token="segredo", start_worker=False,
                                 auth=Auth(servico.store, {"SUPABASE_URL": URL, "PALACIO_ACESSO_CLIENTES": "aberto"},
                                           "segredo", jwks)), raise_server_exceptions=False)


def ilegivel(servico):
    (servico.contas.pasta / ("0" * 32 + ".db")).write_bytes(b"isto nao e um banco sqlite" * 100)


# ---- quem pode ----
def test_usuario_sem_permissao_nao_para_nem_retoma(client, service):
    assert client.post(PARAR).status_code == 401
    assert client.post(PARAR, headers=bearer("visualizador")).status_code == 403
    assert client.post(PARAR, json={"liquidate": True}, headers=operador(aal="aal1")).json()["code"] == "mfa_required"
    assert not service.store.get("halt", False) and not service.store.get("liquidate", False)
    assert not [r for r in client.app.openapi()["paths"] if "resume" in r or r.endswith("/risk/retomar")]
    # parar sem liquidar não exige 2FA, de propósito
    assert client.post(PARAR, headers=operador(session="b", aal="aal1")).status_code == 200
    assert service.store.get("halt")


ESCRITA_COM_2FA = {  # método e rota que mudam estado ou gastam, e o menor papel aceito
    ("put", "/api/ai/budget"): "proprietario", ("put", "/api/ai/prices/{model}"): "proprietario",
    ("post", "/api/ai/verificar"): "proprietario", ("put", "/api/ai/agents/{agent_id}"): "administrador",
    ("post", "/api/simulations/backtest"): "operador", ("post", "/cycles/run"): "operador",
    ("put", "/api/telegram/vinculo"): "proprietario", ("delete", "/api/telegram/vinculo"): "proprietario",
    ("post", "/api/telegram/teste"): "proprietario",
}
ESCRITA_PROPRIA = {  # agem só sobre a própria sessão/conta, ou só reduzem risco (testados à parte)
    ("delete", "/api/auth/sessions/{session_id}"), ("post", "/api/auth/logout"), ("post", "/api/agents/{agent_id}/chat"),
    ("post", PARAR),
}


def test_toda_rota_que_muda_estado_esta_classificada_e_fechada(client):
    caminhos = client.app.openapi()["paths"]
    achadas = {(m, r) for r, metodos in caminhos.items() for m in metodos if m != "get"
               and not r.startswith("/api/binance-testnet/")}
    assert achadas == set(ESCRITA_COM_2FA) | ESCRITA_PROPRIA, "rota nova sem classificação de permissão"
    abaixo = {"operador": "visualizador", "administrador": "operador", "proprietario": "administrador"}
    for i, ((metodo, rota), papel) in enumerate(sorted(ESCRITA_COM_2FA.items())):
        url = rota.replace("{model}", "m").replace("{agent_id}", "trend")
        chamar = lambda h: client.request(metodo.upper(), url, headers=h, json={})
        assert client.request(metodo.upper(), url, json={}).status_code == 401, rota
        menor = bearer(abaixo[papel], session=f"m{i}", sub=f"m{i}")
        assert chamar(menor).status_code == 403, rota
    for i, (metodo, rota) in enumerate(sorted((m, r) for r, ms in caminhos.items() for m in ms
                                              if m != "get" and r.startswith("/api/binance-testnet/"))):
        assert client.request(metodo.upper(), rota).status_code == 401, rota


def test_chat_com_ia_paga_exige_2fa(client, service, monkeypatch):
    visto = []
    monkeypatch.setattr("palacio.api.app.answer", lambda *a, allow_ai: visto.append(allow_ai) or {})
    client.post("/api/agents/trend/chat", json={"message": "oi"}, headers=operador(aal="aal1", session="x"))
    client.post("/api/agents/trend/chat", json={"message": "oi"}, headers=operador(session="y"))
    assert visto == [False, True]


# ---- confirmação pelo servidor ----
def test_resposta_e_estado_confirmam_a_parada(client, service, cotado):
    h = bearer(sub="conta-a", session="sa")
    assert client.get("/api/wallet", headers=h).json()["halted"] is False
    r = client.post(PARAR, headers=operador()).json()
    assert r["halted"] is True and r["liquidating"] is False and r["carteiras_com_falha"] == 0
    assert r["trabalhador_ativo"] is False, "sem trabalhador vivo, a resposta precisa dizer"
    service.store.beat("worker")
    r = client.post(PARAR, json={"liquidate": True}, headers=operador()).json()
    assert r["trabalhador_ativo"] is True and r["liquidating"] is True and r["testnet_liquidada"] is False
    for rota in ("wallet", "portfolio"):
        assert client.get(f"/api/{rota}", headers=h).json()["halted"] is True, "a conta não opera compras: diga isso"


def test_liquidacao_pendente_nas_contas_continua_visivel(client, service, cotado, monkeypatch):
    conta = service.contas.de("conta-a")
    conselho(service)
    client.post(PARAR, json={"liquidate": True}, headers=operador())

    def sem_cotacao(symbol, candles=None):
        raise OSError("sem rede")
    monkeypatch.setattr(service, "_quote", sem_cotacao)
    service.protect()  # o sistema não tem posição e limpa o próprio pedido
    r = client.get("/api/risk", headers=operador()).json()
    assert posicoes(conta) and r["carteiras_liquidando"] == 1


def test_custo_de_ia_da_carteira_declara_que_e_do_sistema(client, cotado):
    w = client.get("/api/wallet", headers=bearer(sub="conta-a", session="sa")).json()
    assert w["carteira"] == "conta" and w["ai_cost_scope"] == "sistema"


# ---- falhas de comunicação ----
def test_backend_indisponivel_nao_responde_sucesso(service, monkeypatch):
    api = app_de(service)
    cab = operador()
    assert api.get("/api/risk", headers=cab).status_code == 200

    def fora(*a, **k):
        raise OSError("banco fora do ar")
    monkeypatch.setattr(service.store, "log", fora)  # falha no meio da transação da parada
    r = api.post(PARAR, headers=cab)
    assert r.status_code == 500 and "halted" not in r.text
    assert service.store.get("halt", False) is False, "parada pela metade não pode ficar gravada"


def test_resposta_perdida_e_pedido_repetido(client, service, cotado):
    conta = service.contas.de("conta-a")
    conselho(service)
    comprar_no_sistema(service)
    for _ in range(3):  # o operador não viu a resposta e repete
        assert client.post(PARAR, json={"liquidate": True}, headers=operador()).status_code == 200
        service.protect()
    assert not posicoes(conta) and not service.broker.snapshot().positions
    assert [f["side"] for f in conta.store.fills()] == ["BUY", "SELL"]
    assert [f["side"] for f in service.store.fills()] == ["BUY", "SELL"] and service.store.verify_audit()


@pytest.mark.parametrize("primeiro", [True, False])
def test_dois_operadores_em_processos_de_api_separados(tmp_path, target, monkeypatch, primeiro):
    """Duas instâncias (como API e trabalhador): a parada simples nunca desfaz a liquidação pedida."""
    env = {**env_for(tmp_path, target), "PALACIO_CONTAS_DIR": str(tmp_path / "contas")}
    a, b, trabalhador = (Service(env, make(tmp_path).client) for _ in range(3))
    comprar_no_sistema(trabalhador)
    fixar_preco(monkeypatch, trabalhador)
    apis = [app_de(a), app_de(b)]
    respostas, largada = {}, threading.Barrier(2)

    def parar(i):
        liquidar = (i == 0) == primeiro
        largada.wait()
        respostas[liquidar] = apis[i].post(PARAR, json={"liquidate": liquidar},
                                           headers=operador(session=f"s{i}", sub=f"op{i}"))
    fios = [threading.Thread(target=parar, args=(i,)) for i in range(2)]
    [f.start() for f in fios]
    [f.join(60) for f in fios]
    assert [respostas[k].status_code for k in (True, False)] == [200, 200]
    assert trabalhador.store.get("halt") and trabalhador.store.get("liquidate") and trabalhador.store.verify_audit()
    depois = apis[1].post(PARAR, headers=operador(session="z", sub="op1")).json()
    assert depois["liquidating"] is True, "o segundo operador precisa saber que há liquidação pendente"
    trabalhador.protect()
    assert not trabalhador.broker.snapshot().positions


# ---- reinício e persistência (processos do sistema operacional separados) ----
def cli(tmp_path, *args):
    env = {**os.environ, **env_for(tmp_path), "PYTHONPATH": str(ROOT / "src"), "REDIS_URL": "",
           "PALACIO_PUBLIC_SOURCES": "0", "PALACIO_STREAM": "0"}
    r = subprocess.run([sys.executable, "-m", "palacio", *args], env=env, cwd=tmp_path, capture_output=True,
                       timeout=90, encoding="utf-8", errors="replace")
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout[r.stdout.index("{"):])


def test_parada_por_outro_processo_persiste_e_o_stop_loss_continua(tmp_path, monkeypatch):
    s1 = make(tmp_path)
    comprar_no_sistema(s1)
    conta = s1.contas.de("conta-a")
    fixar_preco(monkeypatch, s1)
    conselho(s1)
    assert cli(tmp_path, "halt")["halted"] is True
    s2 = make(tmp_path)  # reinício
    preco = fixar_preco(monkeypatch, s2)
    assert s2.store.get("halt") is True
    nova = s2.contas.de("conta-b")  # criada depois da parada
    conselho(s2)
    assert nova.store.fills() == [], "conta criada depois da parada também não compra"
    preco[0] = "50"
    s2.protect()
    assert not s2.broker.snapshot().positions and not posicoes(s2.contas.de("conta-a"))
    assert conta.store.fills()[-1]["side"] == "SELL"


def test_retomada_diz_quais_carteiras_continuaram_paradas(tmp_path, monkeypatch):
    s1 = make(tmp_path)
    fixar_preco(monkeypatch, s1)
    s1.contas.de("conta-a")
    b = s1.contas.de("conta-b")
    conselho(s1)
    estado = b.store.get("broker")
    estado["portfolio"]["cash"] = "1"  # livro divergente
    b.store.put("broker", estado)
    ilegivel(s1)
    cli(tmp_path, "halt")
    r = cli(tmp_path, "resume")
    assert r["halted"] is False and len(r["carteiras_paradas"]) == 2
    assert sorted(r["carteiras_paradas"].values())[0].startswith(("caixa", "ilegível"))


def test_carteira_ilegivel_aparece_na_parada_no_evento_e_na_saude(client, service, cotado):
    ilegivel(service)
    assert client.post(PARAR, headers=operador()).json()["carteiras_com_falha"] == 1
    for _ in range(3):
        service.protect()
    avisos = [e for e in service.store.office_events(0, 1000) if "ilegível" in e["activity"]]
    assert len(avisos) == 1, "um aviso, não um por volta da vigilância"


def test_troca_de_processo_escritor_rele_as_carteiras_de_conta(tmp_path, monkeypatch):
    api, trabalhador = make(tmp_path), make(tmp_path)
    api.contas.de("conta-a")  # a API já tinha a carteira aberta, sem posição
    fixar_preco(monkeypatch, trabalhador)
    with trabalhador.writer():
        conselho(trabalhador)
    preco = fixar_preco(monkeypatch, api)
    preco[0] = "50"
    with api.writer() as dono:  # o trabalhador caiu e a API assumiu
        assert dono
        api.protect()
    assert not posicoes(make(tmp_path).contas.de("conta-a"))


# ---- Testnet (corretora falsa) ----
def conta_testnet(svc, user, key, secret):
    c = svc.testnet.de(user)
    c.conectar(key, secret, user)
    c.definir_automatico(True, user)
    return c


def na_chamada(svc, trecho, fazer):
    """Executa `fazer` uma vez, no meio da conversa com a corretora."""
    original, feito = svc.testnet._transport, []

    def transporte(method, url, headers, timeout):
        resposta = original(method, url, headers, timeout)
        if not feito and trecho(method, url):
            feito.append(1)
            fazer()
        return resposta
    svc.testnet._transport = transporte
    for c in svc.testnet.todas():
        c._transport = transporte


def test_parada_do_sistema_entre_contas_da_testnet(svc, fake):
    conta_testnet(svc, "conta-a", KA, SA)
    conta_testnet(svc, "conta-b", KB, SB)
    svc.contas = None
    na_chamada(svc, lambda m, u: m == "POST" and "/order" in u, svc.emergency_stop)
    svc._requote = lambda symbol, candles: (cotacoes(), utcnow())
    svc._replicar({"decision": decisao().model_dump(mode="json")}, "BTCUSDT", None, cotacoes(), utcnow())
    assert len(fake.enviadas) == 1, "a parada chegou durante a primeira conta: a segunda não compra"


def test_parada_da_conta_durante_o_envio_nao_compra(svc, fake):
    conta = conta_testnet(svc, "conta-a", KA, SA)
    na_chamada(svc, lambda m, u: "/api/v3/account" in u, lambda: conta.parada_emergencia("conta-a"))
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    assert conta.parada and fake.enviadas == []


def comprada(svc, fake):
    conta = conta_testnet(svc, "conta-a", KA, SA)
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    assert conta.carteira().positions
    return conta


def envelhecer(conta, segundos=120):
    conta.store.db.execute("UPDATE tn_ordens SET criada_em=?", ((utcnow() - timedelta(seconds=segundos)).isoformat(),))


@pytest.mark.parametrize("falha", ["antes", "rejeitar"])
def test_stop_loss_da_testnet_tenta_de_novo_depois_de_falha(svc, fake, falha):
    conta = comprada(svc, fake)
    conta.parada_emergencia("conta-a")
    fake.precos["BTCUSDT"] = D("40000")
    fake.falhar = falha
    svc.testnet.vigiar()
    assert conta.carteira().positions
    svc.testnet.vigiar()  # logo em seguida: não insiste a cada volta
    assert len(fake.enviadas) == 1
    envelhecer(conta)
    conta.reconciliar()
    svc.testnet.vigiar()
    assert not conta.carteira().positions, "a proteção não pode ficar bloqueada para sempre pela 1ª tentativa"
    assert [o["side"] for o in fake.enviadas] == ["BUY", "SELL"]


def test_base_ilegivel_da_testnet_nao_desliga_o_stop_das_outras(svc, fake):
    conta = comprada(svc, fake)
    (svc.testnet.pasta / ("0" * 32 + ".db")).write_bytes(b"isto nao e um banco sqlite" * 100)
    fake.precos["BTCUSDT"] = D("40000")
    svc.testnet.vigiar()
    assert not conta.carteira().positions
    assert svc.testnet.reconciliar_todas()["ilegiveis"] == 1


# ---- estado dos agentes ----
def test_estado_antigo_de_agente_nao_vale_como_atual(client, service):
    cab = bearer("administrador", session="adm", sub="chefe")
    assert not any(a["desatualizado"] for a in client.get("/api/agents", headers=cab).json())
    velho = (utcnow() - timedelta(hours=5)).isoformat()
    for nome, dados in service.store.agent_states().items():
        service.store.save_agent(nome, {**dados, "last_run_at": velho, "last_activity_at": velho})
    agentes = client.get("/api/agents", headers=cab).json()
    assert any(a["desatualizado"] for a in agentes)
    saude = client.get("/api/operations/health", headers=cab).json()["agentes"]
    antigos = {a["name"] for a in agentes if a["desatualizado"]}
    assert antigos == set(saude["desatualizados"]["nomes"]) and not antigos & set(saude["funcionais"]["nomes"])


def test_venda_aceita_que_a_consulta_nao_achou_nao_e_vendida_de_novo(svc, fake, monkeypatch):
    """Revisão M1: resposta perdida + consulta atrasada (-2013). Antes de reenviar, pergunta de novo."""
    conta = comprada(svc, fake)
    conta.parada_emergencia("conta-a")
    fake.precos["BTCUSDT"] = D("40000")
    original = TestnetClient.ordem

    def nao_conhece(self, symbol, cid):
        raise TestnetError(400, -2013, "ordem não existe")
    monkeypatch.setattr(TestnetClient, "ordem", nao_conhece)
    fake.falhar = "depois"
    svc.testnet.vigiar()
    envelhecer(conta)
    conta.reconciliar()
    monkeypatch.setattr(TestnetClient, "ordem", original)
    envelhecer(conta)
    svc.testnet.vigiar()
    assert [o["side"] for o in fake.enviadas] == ["BUY", "SELL"]
    assert not conta.carteira().positions


def test_recusa_repetida_espaca_as_tentativas(svc, fake):
    conta = comprada(svc, fake)
    conta.parada_emergencia("conta-a")
    fake.precos["BTCUSDT"] = D("40000")
    for _ in range(3):
        fake.falhar = "rejeitar"
        envelhecer(conta, 70)
        svc.testnet.vigiar()
    n = conta.store.db.execute("SELECT COUNT(*) FROM tn_ordens WHERE side='SELL'")[0][0]
    assert n == 2, "a 3ª tentativa espera 2 minutos, não 70 s"


def vendas(fake):
    return [o for o in fake.enviadas if o["side"] == "SELL"]


def recusar(svc, fake, conta, vezes):
    for _ in range(vezes):
        fake.falhar = "rejeitar"
        envelhecer(conta, 1000)
        svc.testnet.vigiar()


def test_parar_e_liquidar_nao_herda_a_espera_do_stop_loss(svc, fake):
    """Reauditoria R1."""
    conta = comprada(svc, fake)
    fake.precos["BTCUSDT"] = D("40000")
    recusar(svc, fake, conta, 6)
    conta.parada_emergencia("conta-a", liquidar=True)
    svc.testnet.vigiar()
    assert not conta.carteira().positions


def test_recusas_nunca_deixam_a_posicao_mais_de_dois_minutos_sem_tentar(svc, fake):
    conta = comprada(svc, fake)
    conta.parada_emergencia("conta-a")
    fake.precos["BTCUSDT"] = D("40000")
    recusar(svc, fake, conta, 6)
    assert conta.resumo()["protecao_falhando"]
    antes = len(conta.historico("testnet_decisao", 1000)) if hasattr(conta, "historico") else None
    envelhecer(conta, 121)
    svc.testnet.vigiar()
    assert not conta.carteira().positions
    svc.testnet.vigiar()
    assert not conta.resumo()["protecao_falhando"], antes


def test_consulta_que_continua_atrasada_nao_causa_venda_dupla(svc, fake, monkeypatch):
    """Reauditoria R2: o -2013 persiste na hora do reenvio; os negócios da conta denunciam a venda."""
    conta = comprada(svc, fake)
    conta.parada_emergencia("conta-a")
    fake.precos["BTCUSDT"] = D("40000")

    def nao_conhece(self, symbol, cid):
        raise TestnetError(400, -2013, "ordem não existe")
    monkeypatch.setattr(TestnetClient, "ordem", nao_conhece)
    fake.falhar = "depois"
    svc.testnet.vigiar()
    envelhecer(conta)
    conta.reconciliar()
    for _ in range(3):
        envelhecer(conta, 1000)
        svc.testnet.vigiar()
    assert len(vendas(fake)) == 1
    assert not conta.carteira().positions, "a venda achada pelos negócios é registrada na carteira"


def test_venda_manual_do_dono_nao_bloqueia_a_protecao(svc, fake):
    """Reauditoria 2, G1: venda feita fora do Palácio não pode impedir o reenvio para sempre."""
    conta = comprada(svc, fake)
    conta.parada_emergencia("conta-a")
    fake.precos["BTCUSDT"] = D("40000")
    fake.falhar = "antes"
    svc.testnet.vigiar()
    manual = dict(next(o for o in fake.enviadas if o["side"] == "BUY"), side="SELL", orderId=999999,
                  clientOrderId="manual", transactTime=10**14)
    fake.contas[KA]["ordens"].append(manual)
    envelhecer(conta)
    conta.reconciliar()
    envelhecer(conta)
    svc.testnet.vigiar()
    assert not conta.carteira().positions
