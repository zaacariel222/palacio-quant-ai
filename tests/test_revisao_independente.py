"""Regressões dos defeitos que a revisão independente de 21c72ca reproduziu (S1 a S12; o S10 é limite documentado)."""
import itertools
import json
from decimal import Decimal as D

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("cryptography")
from palacio.exchange import cli  # noqa: E402
from palacio.exchange.contas_testnet import ContasTestnet, LimitesConta  # noqa: E402
from palacio.schemas import utcnow  # noqa: E402
from palacio.vigia_trabalhador import escalar_no_servico  # noqa: E402
from test_auditoria_externa import Atrasada, cair, vendas  # noqa: E402
from test_fase10_testnet import KA, SA, cotacoes, decisao, fake, svc  # noqa: E402,F401
from test_final_parada import comprada, conta_testnet, envelhecer, restaurar, tabelas  # noqa: E402


def compras(fake):
    return [o for o in fake.enviadas if o["side"] == "BUY"]


def usar(svc, transporte):
    svc.testnet._transport = transporte
    for c in svc.testnet.todas():
        c._transport = transporte


def zerar_testnet(fake, inicio):
    fake._ids = itertools.count(inicio)
    fake.contas[KA]["ordens"] = []


def test_s1_outro_processo_comprou_enquanto_o_risco_era_avaliado(svc, fake):
    a = conta_testnet(svc, "conta-a", KA, SA)
    a.definir_limites(LimitesConta(max_open_positions=1), "conta-a")
    b = ContasTestnet(svc.testnet.pasta, svc.limits, svc.testnet.cofre, fake).de("conta-a")
    feito = []

    def transporte(method, url, headers, timeout):
        if not feito and "/api/v3/account" in url:  # B já passou pelo motor de risco
            feito.append(a.executar(decisao(), cotacoes()["BTCUSDT"], utcnow()))
        return fake(method, url, headers, timeout)

    b._transport = transporte
    b.executar(decisao(symbol="ETHUSDT", price="2500", qty="0.04"),
               cotacoes("2500", symbol="ETHUSDT")["ETHUSDT"], utcnow())
    assert len(compras(fake)) == 1 and list(a.carteira().positions) == ["BTCUSDT"]


def test_s2_uma_conta_nao_adota_a_ordem_de_outra_com_a_mesma_chave(svc, fake):
    a = conta_testnet(svc, "conta-a", KA, SA)
    b = conta_testnet(svc, "conta-b", KA, SA)
    a.executar(decisao(), cotacoes()["BTCUSDT"], utcnow())
    b.reconciliar()
    fake.precos["BTCUSDT"] = D("40000")
    b.vigiar(cotacoes("40000"), utcnow())
    assert not b.carteira().positions and not b.parada and not vendas(fake)


def test_s2_ordem_antiga_sem_dono_para_a_conta_e_tem_saida(svc, fake):
    conta = comprada(svc, fake)
    fake.contas[KA]["ordens"].append({
        "symbol": "BTCUSDT", "orderId": 999999, "clientOrderId": "pq" + "a" * 32, "status": "FILLED",
        "executedQty": "0.001", "side": "BUY",
        "fills": [{"price": "50000", "qty": "0.001", "commission": "0", "commissionAsset": "BTC", "tradeId": 500000}]})
    cair(fake)
    svc.testnet.vigiar()
    assert conta.parada and not vendas(fake)
    conta.conciliar_posicao("BTCUSDT", "conta-a", aceito_risco=True)
    svc.testnet.vigiar()
    assert len(vendas(fake)) == 1


def test_s3a_reconectar_depois_de_zerar_a_testnet_volta_a_detectar_copia(svc, fake):
    conta = comprada(svc, fake)
    cair(fake)
    svc.testnet.vigiar()
    zerar_testnet(fake, 1)
    conta.desconectar("conta-a")
    conta.conectar(KA, SA, "conta-a")
    fake.precos["BTCUSDT"] = D("50000")
    p = conta.carteira()
    p.last_buy_at.clear()
    conta._salvar(p)
    conta.executar(decisao(key="pos-reset"), cotacoes()["BTCUSDT"], utcnow())
    assert conta.carteira().positions
    copia, carteira = tabelas(conta), conta.store.get("carteira")
    antes = len(vendas(fake))
    cair(fake)
    svc.testnet.vigiar()
    restaurar(conta, copia, carteira)
    svc.testnet.vigiar()
    assert len(vendas(fake)) - antes == 1


def test_s3b_numeros_repetidos_apos_zeramento_nao_somem_com_a_compra(svc, fake):
    zerar_testnet(fake, 1000)
    conta = comprada(svc, fake)
    cair(fake)
    svc.testnet.vigiar()
    zerar_testnet(fake, 1000)
    conta.desconectar("conta-a")
    conta.conectar(KA, SA, "conta-a")
    fake.precos["BTCUSDT"] = D("50000")
    p = conta.carteira()
    p.last_buy_at.clear()
    conta._salvar(p)
    conta.executar(decisao(key="pos-reset"), cotacoes()["BTCUSDT"], utcnow())
    assert conta.carteira().positions


def test_s4_historico_que_nao_fecha_bloqueia_e_tem_saida_humana(svc, fake):
    conta = comprada(svc, fake)
    conta.store.db.execute("DELETE FROM tn_execucoes")
    cair(fake)
    svc.testnet.vigiar()
    assert conta.parada and not vendas(fake)
    with pytest.raises(ValueError, match="risco"):
        conta.conciliar_posicao("BTCUSDT", "conta-a")
    conta.conciliar_posicao("BTCUSDT", "conta-a", aceito_risco=True)
    svc.testnet.vigiar()
    assert len(vendas(fake)) == 1 and not conta.carteira().positions


def test_s5_parada_do_sistema_no_meio_da_replicacao_nao_compra_na_carteira_da_conta(svc, monkeypatch):
    conta = svc.contas.de("conta-a")
    original = svc.contas._ajustar

    def ajustar(*a):
        d = original(*a)
        svc.emergency_stop("teste")
        return d

    monkeypatch.setattr(svc.contas, "_ajustar", ajustar)
    svc.contas.replicar(decisao(qty="0.01"), cotacoes(), utcnow(), D("10000"), lambda: svc.store.get("halt", False))
    assert not conta.broker.snapshot().positions


def test_s6_liquidacao_que_chega_durante_a_retomada_permanece(svc, monkeypatch):
    conta = svc.contas.de("conta-a")
    svc.emergency_stop("antes")
    original = svc.contas.retomar

    def retomar():
        svc.emergency_stop("nova", True)
        return original()

    monkeypatch.setattr(svc.contas, "retomar", retomar)
    with pytest.raises(RuntimeError, match="nova parada"):
        svc.resume()
    assert svc.store.get("halt") and conta.store.get("liquidate")


def test_s7_retomar_nao_apaga_a_parada_do_vigia(svc, monkeypatch):
    import threading
    svc.emergency_stop("antes")

    def reconcile():
        escalar_no_servico(svc)("trabalhador travado")
        for t in threading.enumerate():
            if t.name == "escalada":
                t.join()
        return None

    monkeypatch.setattr(svc.broker, "reconcile", reconcile)
    with pytest.raises(RuntimeError, match="nova parada"):
        svc.resume()
    assert svc.store.get("halt")


def test_s8_liberada_e_procurada_mesmo_sem_marco(svc, fake):
    conta = conta_testnet(svc, "conta-a", KA, SA)
    conta.store.db.execute("DELETE FROM state WHERE key LIKE 'marco_%'")
    atraso = Atrasada(fake, saldo=True)
    usar(svc, atraso)
    fake.falhar = "depois"
    conta.executar(decisao(key="c1"), cotacoes()["BTCUSDT"], utcnow())
    envelhecer(conta)
    conta.reconciliar()
    conta.liberar_reenvio("BTCUSDT", "conta-a", aceito_risco=True)
    conta.store.db.execute("DELETE FROM state WHERE key LIKE 'marco_%'")
    atraso.ativa = False
    conta.store.put("halt", False)
    p = conta.carteira()
    p.last_buy_at.clear()
    conta._salvar(p)
    conta.executar(decisao(key="c2"), cotacoes()["BTCUSDT"], utcnow())
    assert len(compras(fake)) == 1 and conta.parada


def test_s9_cli_com_pasta_errada_considera_parado(tmp_path):
    (tmp_path / "vazia").mkdir()
    assert cli._parada_do_sistema({"PALACIO_DATA": str(tmp_path / "vazia")})() is True
    assert not (tmp_path / "vazia" / "palacio.db").exists()


def test_s11_historico_cortado_pede_os_negocios_da_ordem(svc, fake):
    conta = comprada(svc, fake)
    fills = [{"price": "50000", "qty": "0.001", "commission": "0", "commissionAsset": "BTC", "tradeId": 500000 + i}
             for i in range(3)]
    fake.contas[KA]["ordens"].append({"symbol": "BTCUSDT", "orderId": 999999, "status": "FILLED", "side": "BUY",
                                      "clientOrderId": conta.ordens()[0]["client_id"][:9] + "b" * 27,
                                      "executedQty": "0.003", "fills": fills})

    def janela(method, url, headers, timeout):
        status, corpo = fake(method, url, headers, timeout)
        if "/api/v3/myTrades" in url and "orderId=" not in url:
            corpo = json.dumps(json.loads(corpo)[-2:]).encode()
        return status, corpo

    usar(svc, janela)
    conta.reconciliar()
    assert any(o["order_id"] == 999999 for o in conta.ordens())


def test_s12_busca_de_execucoes_por_ordem_usa_indice(svc, fake):
    conta = comprada(svc, fake)
    plano = conta.store.db.execute("EXPLAIN QUERY PLAN SELECT qty FROM tn_execucoes WHERE client_id=?", ("x",))
    assert "tn_execucoes_ordem" in plano[0][-1]
