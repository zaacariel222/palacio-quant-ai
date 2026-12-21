"""Fase 10 — Binance Spot TESTNET por conta, de ponta a ponta, contra uma corretora falsa (sem rede).

Cobre: trava de host/rotas (dinheiro real bloqueado), cofre cifrado e isolado por conta, 2FA nas rotas sensíveis,
isolamento entre duas contas, execução automática da decisão do conselho com o motor de risco de cada conta,
duplicidade, resultado incerto, limite diário, parada de emergência, liquidação, reconciliação e monitoramento.
"""
import json
from datetime import timedelta
from decimal import Decimal as D

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("cryptography")
from fastapi.testclient import TestClient  # noqa: E402

from fake_testnet import FakeTestnet  # noqa: E402
from palacio.api.app import create_app  # noqa: E402
from palacio.auth import Auth  # noqa: E402
from palacio.contas import chave  # noqa: E402
from palacio.exchange.cofre import Cofre, CofreIndisponivel, nova_chave  # noqa: E402
from palacio.exchange.contas_testnet import ContasTestnet, LimitesConta, client_id, mais_frouxos  # noqa: E402
from palacio.exchange.testnet import DinheiroRealBloqueado, TestnetClient, checar_destino  # noqa: E402
from palacio.schemas import Action, Decision, Evidence, Kind, Quote, utcnow  # noqa: E402
from test_access import URL, bearer, jwks  # noqa: E402
from test_service_api import make  # noqa: E402

KA, SA = "A" * 64, "a1" * 32
KB, SB = "B" * 64, "b2" * 32


def decisao(action=Action.BUY, qty="0.02", price="50000", symbol="BTCUSDT", key=None):
    now = utcnow()
    ev = Evidence(statement="cotação", source="teste", observed_at=now, kind=Kind.FACT)
    return Decision(action=action, symbol=symbol, quantity=D(qty), price=D(price), rationale="conselho (teste)",
                    evidence=(ev,), created_at=now, valid_until=now + timedelta(seconds=120), dedupe_key=key)


def cotacoes(price="50000", vol="2", symbol="BTCUSDT"):
    return {symbol: Quote(symbol=symbol, price=D(price), volatility_pct=D(vol), observed_at=utcnow(), source="publico")}


@pytest.fixture
def fake():
    f = FakeTestnet()
    f.nova_conta(KA, SA)
    f.nova_conta(KB, SB)
    return f


@pytest.fixture
def svc(tmp_path, fake):
    service = make(tmp_path)
    service.testnet = ContasTestnet(tmp_path / "contas" / "testnet", service.limits, Cofre(nova_chave()), fake)
    return service


@pytest.fixture
def api(svc):
    return TestClient(create_app(svc, token="segredo", start_worker=False,
                                 auth=Auth(svc.store, {"SUPABASE_URL": URL, "PALACIO_ACESSO_CLIENTES": "aberto"},
                                           "segredo", jwks)))


A = dict(sub="conta-a", session="sa")
B = dict(sub="conta-b", session="sb")


def h(conta, aal="aal2"):
    return bearer(role="visualizador", aal=aal, **conta)


def conectar(api, conta, key, secret):
    r = api.put("/api/binance-testnet/credenciais", headers=h(conta), json={"api_key": key, "api_secret": secret})
    assert r.status_code == 200, r.text
    return r.json()


def ligar(api, conta, key, secret):
    conectar(api, conta, key, secret)
    assert api.put("/api/binance-testnet/automatico", headers=h(conta), json={"ativo": True}).json()["automatico"]


# ---------------- dinheiro real bloqueado ----------------
@pytest.mark.parametrize("url", [
    "https://api.binance.com/api/v3/order", "https://api1.binance.com/api/v3/time",
    "http://testnet.binance.vision/api/v3/time", "https://testnet.binance.vision:8443/api/v3/time",
    "https://user:pw@testnet.binance.vision/api/v3/time", "https://testnet.binance.vision.evil.com/api/v3/time",
    "https://testnet.binance.vision/sapi/v1/capital/withdraw/apply", "https://127.0.0.1/api/v3/order"])
def test_qualquer_destino_fora_da_testnet_e_recusado(url):
    with pytest.raises(DinheiroRealBloqueado):
        checar_destino(url)


def test_cliente_nao_aceita_host_real_nem_rota_fora_da_lista(fake):
    with pytest.raises(DinheiroRealBloqueado):
        TestnetClient(KA, SA, transport=fake, base_url="https://api.binance.com")
    c = TestnetClient(KA, SA, transport=fake)
    with pytest.raises(DinheiroRealBloqueado):
        c._request("POST", "/sapi/v1/capital/withdraw/apply", {"coin": "BTC"})
    with pytest.raises(DinheiroRealBloqueado):
        c._request("GET", "/api/v3/depth", {"symbol": "BTCUSDT"})
    assert not any(hasattr(c, n) for n in ("sacar", "withdraw", "transferir", "transfer"))
    assert SA not in repr(c) and KA not in repr(c)
    assert fake.chamadas == []  # nada saiu do processo


# ---------------- cofre ----------------
def test_cofre_cifra_isola_por_conta_e_falha_fechado():
    cofre = Cofre(nova_chave())
    blob = cofre.cifrar("conta-a", {"api_key": KA, "api_secret": SA})
    assert SA not in blob and KA not in blob
    assert cofre.decifrar("conta-a", blob)["api_secret"] == SA
    with pytest.raises(CofreIndisponivel):
        cofre.decifrar("conta-b", blob)  # ciphertext copiado para outra conta não abre
    with pytest.raises(CofreIndisponivel):
        Cofre(nova_chave()).decifrar("conta-a", blob)  # outra chave mestra
    for ruim in ("", "nao-base64!", "QUJD"):
        with pytest.raises(CofreIndisponivel):
            Cofre(ruim)


def test_sem_chave_mestra_o_recurso_fica_indisponivel(tmp_path, svc):
    svc.testnet = ContasTestnet.do_ambiente(tmp_path / "t2", svc.limits, {})
    api = TestClient(create_app(svc, token="segredo", start_worker=False,
                                auth=Auth(svc.store, {"SUPABASE_URL": URL, "PALACIO_ACESSO_CLIENTES": "aberto"}, "segredo", jwks)))
    r = api.get("/api/binance-testnet/status", headers=h(A))
    assert r.status_code == 503 and r.json()["code"] == "testnet_indisponivel"


# ---------------- conexão, 2FA e isolamento ----------------
def test_conectar_exige_2fa_e_conta_pessoal(api, fake):
    corpo = {"api_key": KA, "api_secret": SA}
    r = api.put("/api/binance-testnet/credenciais", headers=h(A, aal="aal1"), json=corpo)
    assert r.status_code == 403 and r.json()["code"] == "mfa_required"
    r = api.put("/api/binance-testnet/credenciais", headers={"authorization": "Bearer segredo"}, json=corpo)
    assert r.status_code == 403 and r.json()["code"] == "conta_pessoal_obrigatoria"
    assert api.get("/api/binance-testnet/status", headers={"authorization": "Bearer segredo"}).status_code == 403
    assert fake.chamadas == []


def test_chave_invalida_e_formato_ruim(api):
    r = api.put("/api/binance-testnet/credenciais", headers=h(A), json={"api_key": "Z" * 64, "api_secret": SA})
    assert r.status_code == 400 and r.json()["code"] == "credencial_invalida"
    r = api.put("/api/binance-testnet/credenciais", headers=h(A), json={"api_key": "x" * 20 + "!@#", "api_secret": SA})
    assert r.status_code == 422 and r.json()["code"] == "credencial_formato"
    r = api.put("/api/binance-testnet/credenciais", headers=h(A), json={"api_key": "curta", "api_secret": "s3gr3d0-que-nao-volta"})
    assert r.status_code == 422 and "s3gr3d0-que-nao-volta" not in r.text  # erro de validação não ecoa o segredo


def test_credencial_cifrada_mascarada_e_nunca_devolvida(api, svc, tmp_path):
    s = conectar(api, A, KA, SA)
    assert s["conectada"] and s["chave_mascarada"] == "…" + KA[-4:] and s["saque_reportado_pela_corretora"] is False
    textos = [api.get(f"/api/binance-testnet/{r}", headers=h(A)).text
              for r in ("status", "saldo", "posicoes", "ordens", "execucoes", "historico")]
    assert all(SA not in t and KA not in t for t in textos)
    arquivo = tmp_path / "contas" / "testnet" / f"{chave('conta-a')}.db"
    assert arquivo.exists() and "conta-a" not in arquivo.name
    bruto = b"".join(p.read_bytes() for p in arquivo.parent.glob("*"))
    assert SA.encode() not in bruto and KA.encode() not in bruto


def test_duas_contas_isoladas_de_ponta_a_ponta(api, svc, fake):
    ligar(api, A, KA, SA)
    conectar(api, B, KB, SB)                              # B conectada, mas sem execução automática
    out = svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    assert [r["resultado"] for r in out] == ["enviada"]
    assert len(fake.contas[KA]["ordens"]) == 1 and fake.contas[KB]["ordens"] == []
    oa = api.get("/api/binance-testnet/ordens", headers=h(A)).json()
    ob = api.get("/api/binance-testnet/ordens", headers=h(B)).json()
    assert len(oa) == 1 and oa[0]["status"] == "executada" and ob == []
    pa = api.get("/api/binance-testnet/posicoes", headers=h(A)).json()
    pb = api.get("/api/binance-testnet/posicoes", headers=h(B)).json()
    assert pa["posicoes"][0]["symbol"] == "BTCUSDT" and pb["posicoes"] == []
    # B liga a execução: a próxima decisão vale para as duas, cada uma no próprio saldo e com o próprio risco
    assert api.put("/api/binance-testnet/automatico", headers=h(B), json={"ativo": True}).status_code == 200
    out = svc.testnet.replicar(decisao(symbol="ETHUSDT", price="2500", qty="0.2"), cotacoes("2500", symbol="ETHUSDT"),
                               utcnow(), D("10000"))
    assert sorted(r["resultado"] for r in out) == ["enviada", "enviada"]
    assert len(fake.contas[KB]["ordens"]) == 1 and len(fake.contas[KA]["ordens"]) == 2
    # a credencial de A, copiada para o arquivo de B, não decifra
    ca, cb = svc.testnet.de("conta-a"), svc.testnet.de("conta-b")
    cb.store.put("credencial", ca.store.get("credencial"))
    with pytest.raises(CofreIndisponivel):
        cb.cliente()


def test_ativar_automatico_exige_2fa_mas_desligar_nao(api):
    conectar(api, A, KA, SA)
    assert api.put("/api/binance-testnet/automatico", headers=h(A, "aal1"), json={"ativo": True}).status_code == 403
    assert api.put("/api/binance-testnet/automatico", headers=h(A), json={"ativo": True}).json()["automatico"]
    assert api.put("/api/binance-testnet/automatico", headers=h(A, "aal1"), json={"ativo": False}).json()["automatico"] is False


# ---------------- risco ----------------
def test_motor_de_risco_da_conta_decide_e_limites_so_ficam_mais_restritos(api, svc, fake):
    ligar(api, A, KA, SA)
    r = api.put("/api/binance-testnet/limites", headers=h(A), json={"max_position_pct": 20})
    assert r.status_code == 422 and r.json()["code"] == "limite_mais_frouxo"
    r = api.put("/api/binance-testnet/limites", headers=h(A), json={"min_seconds_between_buys": 10})
    assert r.status_code == 422
    r = api.put("/api/binance-testnet/limites", headers=h(A), json={"allowed_symbols": ["SOLUSDT"]})
    assert r.status_code == 422
    assert api.put("/api/binance-testnet/limites", headers=h(A, "aal1"), json={"max_position_pct": 5}).status_code == 403
    s = api.put("/api/binance-testnet/limites", headers=h(A),
                json={"max_position_pct": 1, "capital_usdt": 1000, "allowed_symbols": ["ETHUSDT"]}).json()
    assert s["limites"]["max_position_pct"] == "1" and s["limites"]["allowed_symbols"] == ["ETHUSDT"]
    out = svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))   # BTC fora da lista desta conta
    assert out[0]["resultado"] == "recusada" and out[0]["motivos"] == ["símbolo não autorizado"]
    assert fake.enviadas == []
    # ETH: dimensionada pelo limite individual de 1% do capital (≈ 10 USDT), não pelos 10% oficiais
    out = svc.testnet.replicar(decisao(symbol="ETHUSDT", price="2500", qty="0.4"), cotacoes("2500", symbol="ETHUSDT"),
                               utcnow(), D("10000"))
    assert out[0]["resultado"] == "enviada" and D(fake.enviadas[0]["cummulativeQuoteQty"]) <= 10
    assert mais_frouxos(svc.limits, LimitesConta(max_daily_loss_pct=D(2), cooldown_minutes=300)) == []


def test_preco_da_decisao_distante_da_testnet_e_recusado(api, svc, fake):
    ligar(api, A, KA, SA)
    fake.precos["BTCUSDT"] = D("52000")  # Testnet 4% acima do preço da decisão
    out = svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    assert "preço da decisão distante da cotação atual" in out[0]["motivos"] and fake.enviadas == []


def test_abaixo_do_minimo_da_corretora_nao_envia(api, svc, fake):
    ligar(api, A, KA, SA)
    out = svc.testnet.replicar(decisao(qty="0.00001"), cotacoes(), utcnow(), D("10000"))
    assert out[0]["resultado"] == "recusada" and fake.enviadas == []


# ---------------- duplicidade e resultado incerto ----------------
def test_mesma_decisao_nunca_vira_duas_ordens(api, svc, fake):
    ligar(api, A, KA, SA)
    d = decisao(key="candle:BTCUSDT:1")
    svc.testnet.replicar(d, cotacoes(), utcnow(), D("10000"))
    svc.testnet.replicar(d, cotacoes(), utcnow(), D("10000"))                   # repetição da mesma decisão
    svc.testnet.replicar(decisao(key="candle:BTCUSDT:1"), cotacoes(), utcnow(), D("10000"))  # outra id, mesma chave
    assert len(fake.enviadas) == 1
    # a Binance aceitaria o mesmo clientOrderId de novo (a ordem anterior já executou): a trava local é que impede
    cid = client_id(chave("conta-a"), "candle:BTCUSDT:1")
    status, _ = fake("POST", f"https://testnet.binance.vision/api/v3/order?{_assinado(cid)}", {"X-MBX-APIKEY": KA}, 5)
    assert status == 200
    hist = api.get("/api/binance-testnet/historico", headers=h(A)).json()
    assert hist["trilha_integra"] and [e["motivos"] for e in hist["eventos"]][:2] == [["ordem duplicada"]] * 2


def _assinado(cid):
    import hashlib
    import hmac
    import time
    from urllib.parse import urlencode
    q = urlencode({"symbol": "BTCUSDT", "side": "SELL", "type": "MARKET", "quantity": "0.0001",
                   "newClientOrderId": cid, "recvWindow": 5000, "timestamp": int(time.time() * 1000)})
    return q + "&signature=" + hmac.new(SA.encode(), q.encode(), hashlib.sha256).hexdigest()


def test_tempo_esgotado_depois_de_processar_e_resolvido_pela_consulta(api, svc, fake):
    ligar(api, A, KA, SA)
    fake.falhar = "depois"
    out = svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    assert out[0]["resultado"] == "incerta" and out[0]["status"] == "executada"
    conta = svc.testnet.de("conta-a")
    assert list(conta.carteira().positions) == ["BTCUSDT"] and len(fake.enviadas) == 1
    assert conta.reconciliar()["ok"]


def test_tempo_esgotado_antes_bloqueia_ate_reconciliar(api, svc, fake):
    ligar(api, A, KA, SA)
    fake.falhar = "antes"
    out = svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    assert out[0]["resultado"] == "incerta" and out[0]["status"] == "incerta"   # ainda não se sabe (idade < 60 s)
    out = svc.testnet.replicar(decisao(symbol="ETHUSDT", price="2500", qty="0.2"),
                               cotacoes("2500", symbol="ETHUSDT"), utcnow(), D("10000"))
    assert out[0]["motivos"] == ["há ordem com resultado pendente de reconciliação"] and fake.enviadas == []
    conta = svc.testnet.de("conta-a")
    r = conta.reconciliar(idade_min=0)
    # resultado desconhecido não é "conferido": a conta para e pede conciliação
    assert not r["ok"] and conta.parada and conta.resumo()["a_conciliar"]
    assert conta.ordens()[0]["status"] == "nao_enviada" and not conta.carteira().positions


def test_rejeicao_da_corretora_fica_registrada(api, svc, fake):
    ligar(api, A, KA, SA)
    fake.falhar = "rejeitar"
    out = svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    assert out[0]["resultado"] == "rejeitada_pela_corretora"
    assert svc.testnet.de("conta-a").ordens()[0]["status"] == "rejeitada"


# ---------------- proteção, limite diário e parada ----------------
def test_stop_loss_e_limite_diario_param_a_conta(api, svc, fake):
    ligar(api, A, KA, SA)
    api.put("/api/binance-testnet/limites", headers=h(A), json={"max_daily_loss_pct": "0.1"})
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    conta = svc.testnet.de("conta-a")
    svc.testnet.vigiar()                                   # marca o início do dia
    fake.precos["BTCUSDT"] = D("47000")                    # -6%: stop-loss e perda diária acima de 0,1%
    svc.testnet.vigiar()
    assert conta.parada and "limite diário" in conta.resumo()["motivo_parada"]
    assert not conta.carteira().positions and conta.ordens()[0]["origem"] == "stop_loss"
    fake.precos["BTCUSDT"] = D("50000")
    out = svc.testnet.replicar(decisao(key="nova"), cotacoes(), utcnow(), D("10000"))
    assert out[0]["resultado"] == "recusada" and "conta parada" in out[0]["motivos"][0]


def test_parada_de_emergencia_sem_2fa_e_liquidacao_com_2fa(api, svc, fake):
    ligar(api, A, KA, SA)
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    r = api.post("/api/binance-testnet/parada-emergencia", headers=h(A, "aal1"))
    assert r.status_code == 200 and r.json()["parada"]
    assert api.post("/api/binance-testnet/parada-emergencia", headers=h(A, "aal1"),
                    json={"liquidar": True}).status_code == 403
    assert api.post("/api/binance-testnet/parada-emergencia", headers=h(A), json={"liquidar": True}).json()["liquidar"]
    svc.testnet.vigiar()                                   # o trabalhador executa a liquidação
    conta = svc.testnet.de("conta-a")
    assert not conta.carteira().positions and conta.ordens()[0]["origem"] == "liquidacao"
    assert fake.contas[KB]["ordens"] == []                 # a outra conta não foi tocada
    assert api.post("/api/binance-testnet/retomar", headers=h(A, "aal1")).status_code == 403
    assert api.post("/api/binance-testnet/retomar", headers=h(A)).json()["parada"] is False


def test_parada_cancela_ordens_abertas_do_palacio(api, svc, fake):
    conectar(api, A, KA, SA)
    conta = svc.testnet.de("conta-a")
    fake.ordem_aberta_estranha(KA, cid="pq" + "1" * 32)
    fake.ordem_aberta_estranha(KA, cid="manual-do-usuario")
    r = conta.parada_emergencia("teste")
    assert r["canceladas"] == ["pq" + "1" * 32]
    assert {o["clientOrderId"]: o["status"] for o in fake.contas[KA]["ordens"]}["manual-do-usuario"] == "NEW"


# ---------------- reconciliação ----------------
def test_reconciliacao_detecta_divergencia_e_para_so_aquela_conta(api, svc, fake):
    ligar(api, A, KA, SA)
    ligar(api, B, KB, SB)
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    assert svc.testnet.reconciliar_todas()["divergentes"] == 0
    fake.contas[KA]["saldo"]["BTC"] = D("0")              # ex.: a Testnet foi reiniciada
    r = svc.testnet.reconciliar_todas()
    assert r == {"contas": 2, "paradas": 1, "divergentes": 1, "pendentes": 0, "automaticas": 2}
    a, b = svc.testnet.de("conta-a"), svc.testnet.de("conta-b")
    assert a.parada and "divergência" in a.resumo()["motivo_parada"] and not b.parada
    r = api.post("/api/binance-testnet/retomar", headers=h(A))
    assert r.status_code == 409 and r.json()["code"] == "retomada_bloqueada"


def test_ordem_desconhecida_na_corretora_e_divergencia(api, svc, fake):
    conectar(api, A, KA, SA)
    fake.ordem_aberta_estranha(KA)
    r = api.post("/api/binance-testnet/reconciliar", headers=h(A)).json()
    assert not r["ok"] and "sem registro local" in r["problemas"][0]


def test_rede_fora_nao_para_a_conta_mas_fica_registrado(api, svc, fake):
    conectar(api, A, KA, SA)
    fake.fora_do_ar = True
    r = svc.testnet.de("conta-a").reconciliar()
    assert not r["ok"] and not svc.testnet.de("conta-a").parada


def test_carteira_adulterada_e_detectada(api, svc, fake):
    ligar(api, A, KA, SA)
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    conta = svc.testnet.de("conta-a")
    c = conta.store.get("carteira")
    c["cash"] = "999999"
    conta.store.put("carteira", c)
    assert "carteira gerida não confere" in conta.reconciliar()["problemas"][-1] and conta.parada


# ---------------- trabalhador, monitoramento e métricas ----------------
def test_ciclo_do_trabalhador_replica_e_monitora(api, svc, fake, monkeypatch):
    ligar(api, A, KA, SA)
    monkeypatch.setattr(svc, "_requote", lambda *a: (cotacoes(), utcnow()))  # cotação do ciclo (com volatilidade)
    meeting = {"decision": json.loads(decisao().model_dump_json())}
    svc._replicar(meeting, "BTCUSDT", None, cotacoes(), utcnow())
    assert len(fake.enviadas) == 1
    r = svc.vigiar_testnet(reconciliar=True)
    assert r["contas"] == 1 and r["divergentes"] == 0
    assert svc.store.services()["testnet"]["status"] == "ok"
    monkeypatch.setenv("PALACIO_METRICS", "1")
    texto = api.get("/metrics").text
    assert "palacio_testnet_contas 1" in texto and "palacio_testnet_divergentes 0" in texto
    assert "conta-a" not in texto


def test_desconectar_exige_2fa_e_sem_posicoes(api, svc):
    ligar(api, A, KA, SA)
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    assert api.delete("/api/binance-testnet/credenciais", headers=h(A, "aal1")).status_code == 403
    r = api.delete("/api/binance-testnet/credenciais", headers=h(A))
    assert r.status_code == 409 and r.json()["code"] == "posicoes_abertas"


# ---------------- CLI do servidor (evidência controlada) ----------------
def test_ordem_de_teste_controlada_e_rotulada(api, svc, fake, monkeypatch):
    from palacio.exchange import cli
    conectar(api, A, KA, SA)
    monkeypatch.setattr(cli, "_volatilidade", lambda s: D("2"))
    out = cli.ordem_teste(svc.testnet, "conta-a", "BTCUSDT", D("20"), "BUY")
    assert out["rotulo"].startswith("ORDEM DE TESTE CONTROLADA") and out["resultado"]["teste_controlado"]
    assert out["resultado"]["origem"] == "teste_controlado" and out["ordem"]["status"] == "executada"
    assert out["reconciliacao"]["ok"] and out["execucoes"]
    fecha = cli.ordem_teste(svc.testnet, "conta-a", "BTCUSDT", D("20"), "CLOSE")
    assert fecha["ordem"]["side"] == "SELL" and not svc.testnet.de("conta-a").carteira().positions


def test_cli_nao_aceita_chave_por_argumento():
    import argparse
    from palacio.exchange.cli import adicionar_comandos
    p = argparse.ArgumentParser()
    adicionar_comandos(p.add_subparsers(dest="command"))
    with pytest.raises(SystemExit):
        p.parse_args(["testnet-conectar", "--conta", "x", "--api-key", KA])


def test_fase122_validacao_tecnica_completa_e_rotulada(api, svc, monkeypatch):
    from palacio.exchange import cli
    conectar(api, A, KA, SA)
    monkeypatch.setattr(cli, "_volatilidade", lambda s: D("2"))
    out = cli.validar(svc.testnet, "conta-a", "BTCUSDT", D("20"))
    nomes = {e["etapa"]: e["ok"] for e in out["etapas"]}
    assert out["ok"], [e for e in out["etapas"] if not e["ok"]]
    for etapa in ("consulta de saldo", "compra controlada", "reconciliação após compra", "carteira atualizada",
                  "histórico de ordens e execuções", "proteção contra duplicação", "parada de emergência bloqueia compras",
                  "venda controlada (permitida mesmo parada: reduz risco)", "reconciliação após venda"):
        assert nomes[etapa], etapa
    conta = svc.testnet.de("conta-a")
    assert not conta.parada and not conta.carteira().positions          # deixa a conta como encontrou


def test_fase15_taxa_no_ativo_deixa_residuo_que_nao_bloqueia_a_conta(api, svc, fake, monkeypatch):
    """Produção (15/12): taxa de 0,1% cobrada em BTC; a venda arredondada ao lote deixou 0,00000956 BTC como
    'posição', que bloquearia novas compras. O resíduo não negociável sai da posição gerida; a validação passa."""
    from palacio.exchange import cli
    fake.comissao = D("0.001")
    conectar(api, A, KA, SA)
    monkeypatch.setattr(cli, "_volatilidade", lambda s: D("2"))
    out = cli.validar(svc.testnet, "conta-a", "BTCUSDT", D("20"))
    assert out["ok"], [e for e in out["etapas"] if not e["ok"]]
    conta = svc.testnet.de("conta-a")
    assert not conta.carteira().positions and not conta.parada
    assert conta.reconciliar(idade_min=0)["ok"]


def test_fase15_carteira_gravada_com_residuo_e_corrigida_sem_parar_a_conta(api, svc, fake, monkeypatch):
    from palacio.exchange import cli
    fake.comissao = D("0.001")
    conectar(api, A, KA, SA)
    monkeypatch.setattr(cli, "_volatilidade", lambda s: D("2"))
    assert cli.validar(svc.testnet, "conta-a", "BTCUSDT", D("20"))["ok"]
    conta = svc.testnet.de("conta-a")
    p = conta.carteira()                       # simula a carteira gravada pela regra antiga (resíduo como posição)
    p.positions["BTCUSDT"] = D("0.00000956")
    p.avg_cost["BTCUSDT"] = D("50000")
    conta._salvar(p)
    r = conta.reconciliar(idade_min=0)
    assert r["ok"] and any("resíduo não negociável" in x for x in r["resolvidas"]) and not conta.parada
    assert not conta.carteira().positions


def test_circuit_breaker_de_perdas_seguidas_na_conta(api, svc, fake, monkeypatch):
    """Fase 21: três stop-loss seguidos na conta da Testnet bloqueiam novas compras durante o resfriamento
    (regra de código, sem agente), sem parar a conta nem atingir o limite diário."""
    import palacio.exchange.contas_testnet as ct
    relogio = [utcnow()]
    monkeypatch.setattr(ct, "utcnow", lambda: relogio[0])     # o relógio da conta avança junto com o teste
    ligar(api, A, KA, SA)
    conta = svc.testnet.de("conta-a")

    def compra(i):
        quando = relogio[0]
        ev = Evidence(statement="cotação", source="teste", observed_at=quando, kind=Kind.FACT)
        d = Decision(action=Action.BUY, symbol="BTCUSDT", quantity=D("0.02"), price=D("50000"),
                     rationale="conselho (teste)", evidence=(ev,), created_at=quando,
                     valid_until=quando + timedelta(seconds=120), dedupe_key=f"perda-{i}")
        q = {"BTCUSDT": Quote(symbol="BTCUSDT", price=D("50000"), volatility_pct=D("2"), observed_at=quando,
                              source="publico")}
        return svc.testnet.replicar(d, q, quando, D("10000"))[0]

    svc.testnet.vigiar()                                     # início do dia
    for i in range(3):
        fake.precos["BTCUSDT"] = D("50000")
        r = compra(i)
        assert r["resultado"] != "recusada", r
        fake.precos["BTCUSDT"] = D("47000")                  # -6%: abaixo do stop-loss de 3%
        svc.testnet.vigiar()
        assert not conta.carteira().positions
        relogio[0] += timedelta(minutes=10)                  # respeita o intervalo mínimo entre compras
    assert conta.carteira().consecutive_losses == 3
    assert not conta.parada                                  # três perdas pequenas não atingem a perda diária de 3%
    fake.precos["BTCUSDT"] = D("50000")
    quarta = compra(3)
    assert quarta["resultado"] == "recusada"
    assert any("circuit breaker" in m for m in quarta["motivos"]), quarta
    relogio[0] += timedelta(minutes=241)                     # passado o resfriamento de 240 min, volta a comprar
    assert compra(4)["resultado"] != "recusada"


def test_D9_ordens_mais_recente_primeiro_mesmo_com_relogio_sem_resolucao(api, svc, fake, monkeypatch):
    """D-9: duas ordens com o MESMO instante (relógio de baixa resolução) saíam em ordem indefinida e o teste do stop-loss
    oscilava. Causa: ORDER BY criada_em sem desempate. Correção: criada_em estritamente crescente por processo."""
    from palacio.exchange import contas_testnet as ct
    congelado = utcnow()
    monkeypatch.setattr(ct, "utcnow", lambda: congelado)         # relógio parado: todas as leituras iguais
    ligar(api, A, KA, SA)
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    conta = svc.testnet.de("conta-a")
    svc.testnet.vigiar()
    fake.precos["BTCUSDT"] = D("47000")
    svc.testnet.vigiar()
    ordens = conta.ordens()
    assert [o["origem"] for o in ordens][:2] == ["stop_loss", "conselho"]
    assert len({o["criada_em"] for o in ordens}) == len(ordens)   # instantes distintos


def test_D9_instante_unico_nao_vaza_relogio_congelado_no_futuro():
    from datetime import datetime, timedelta, timezone
    from palacio.exchange import contas_testnet as CT
    CT._ULTIMO_INSTANTE[0] = datetime.now(timezone.utc) + timedelta(days=400)     # resto de um teste com relógio congelado
    depois = datetime.fromisoformat(CT._instante_unico())
    assert depois < datetime.now(timezone.utc) + timedelta(seconds=5)
