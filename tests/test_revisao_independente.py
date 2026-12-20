"""Regressões dos defeitos que a revisão independente de 21c72ca reproduziu (S1 a S12; o S10 é limite documentado)."""
import importlib.util
import itertools
import json
import sqlite3
from decimal import Decimal as D
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("cryptography")
from palacio.exchange import cli  # noqa: E402
from conftest import ROOT  # noqa: E402
from palacio.exchange.contas_testnet import ContasTestnet, LimitesConta, _id_antigo, client_id  # noqa: E402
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


@pytest.mark.usefixtures("comportamento_anterior")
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


@pytest.mark.usefixtures("comportamento_anterior")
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


@pytest.mark.usefixtures("comportamento_anterior")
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


# ---- segunda rodada da revisão (commit f17a719) ----
def como_antes(conta):
    """Regrava os identificadores no formato anterior (sem a marca da conta), como um banco já usado."""
    for cid, dedupe in conta.store.db.execute("SELECT client_id, dedupe FROM tn_ordens"):
        n, chave = 0, dedupe
        while client_id(conta.conta, chave) != cid:
            n += 1
            chave = f"{dedupe}#{n}"
        velho = _id_antigo(conta.conta, chave)
        conta.store.db.execute("UPDATE tn_ordens SET client_id=? WHERE client_id=?", (velho, cid))
        conta.store.db.execute("UPDATE tn_execucoes SET client_id=? WHERE client_id=?", (velho, cid))


@pytest.mark.parametrize("liquidar", [False, True])
def test_n1_saida_recusada_antes_da_atualizacao_continua_sendo_tentada(svc, fake, liquidar):
    conta = comprada(svc, fake)
    cair(fake)
    fake.falhar = "rejeitar"
    svc.testnet.vigiar()
    como_antes(conta)
    envelhecer(conta, 1000)
    if liquidar:
        conta.parada_emergencia("conta-a", liquidar=True)
    antes = len(vendas(fake))
    svc.testnet.vigiar()
    assert len(vendas(fake)) == antes + 1 and not conta.carteira().positions


def test_n2_reverter_o_banco_permite_gravar_como_a_versao_anterior(svc, fake):
    conta = comprada(svc, fake)
    caminho = Path(conta.store.db.url)
    spec = importlib.util.spec_from_file_location("reverter", ROOT / "infra" / "reverter_execucoes.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    antes = conta.execucoes()
    assert mod.reverter(caminho) == "revertido" and mod.reverter(caminho) == "nada a fazer"
    nova = sqlite3.connect(caminho)  # a versão antiga sobe com os processos reiniciados
    nova.execute("INSERT INTO tn_execucoes(trade_id,client_id,symbol) VALUES (1,'x','y') "
                 "ON CONFLICT(trade_id) DO NOTHING")  # o SQL das versões anteriores
    assert nova.execute("SELECT COUNT(*) FROM tn_execucoes").fetchone()[0] == len(antes) + 1
    nova.close()


def test_n3_conciliar_importa_o_que_a_corretora_mostra_e_nao_vende_de_novo(svc, fake):
    conta = comprada(svc, fake)
    copia, carteira = tabelas(conta), conta.store.get("carteira")
    cair(fake)
    svc.testnet.vigiar()
    restaurar(conta, copia, carteira)
    with pytest.raises(ValueError, match="não há o que conciliar"):
        conta.conciliar_posicao("BTCUSDT", "conta-a", aceito_risco=True)
    svc.testnet.vigiar()
    assert len(vendas(fake)) == 1 and not conta.carteira().positions


def test_n4_conciliar_fecha_o_caixa_e_a_conta_retoma(svc, fake):
    conta = comprada(svc, fake)
    cair(fake)
    svc.testnet.vigiar()
    conta.store.db.execute("DELETE FROM tn_execucoes WHERE side='SELL'")
    assert not conta.reconciliar()["ok"]
    conta.conciliar_posicao("BTCUSDT", "conta-a", aceito_risco=True)
    conta.retomar("conta-a")
    assert not conta.parada and conta.reconciliar()["ok"]


def test_n5_testnet_zerada_sem_execucoes_locais_reinicia_o_marco(svc, fake):
    fake.contas[KA]["ordens"].append({
        "symbol": "BTCUSDT", "orderId": 5000, "clientOrderId": "manual", "status": "FILLED", "executedQty": "0.001",
        "side": "BUY", "fills": [{"price": "50000", "qty": "0.001", "commission": "0", "commissionAsset": "BTC",
                                  "tradeId": 5000}]})
    conta = conta_testnet(svc, "conta-a", KA, SA)
    zerar_testnet(fake, 1)
    conta.desconectar("conta-a")
    conta.conectar(KA, SA, "conta-a")
    assert conta.store.get("marco_BTCUSDT") == 0


def test_n7_n8_retomada_recusada_devolve_a_parada_e_a_liquidacao_das_carteiras(svc, monkeypatch):
    conta = svc.contas.de("conta-a")
    svc.emergency_stop("antes")
    conta.store.put("halt", True)
    original = svc.contas.retomar

    def retomar():
        svc.emergency_stop("nova", True)
        r = original()
        svc.store.put("liquidate", False)  # o trabalhador já consumiu o pedido do sistema
        return r

    monkeypatch.setattr(svc.contas, "retomar", retomar)
    with pytest.raises(RuntimeError, match="nova parada"):
        svc.resume()
    assert conta.store.get("halt") is True and conta.store.get("liquidate") is True


# ---- terceira rodada da revisão (commit 414acf9) ----
def carregar_reversor():
    spec = importlib.util.spec_from_file_location("reverter", ROOT / "infra" / "reverter_execucoes.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_r2_reversor_nao_diz_sucesso_em_pasta_errada(svc, fake, tmp_path):
    mod = carregar_reversor()
    conta = comprada(svc, fake)
    pasta = Path(conta.store.db.url).parent
    assert mod.principal(tmp_path / "nao-existe") == 1
    (tmp_path / "vazia").mkdir()
    assert mod.principal(tmp_path / "vazia") == 1
    assert mod.principal(pasta.parent) == 1  # pasta `contas` em vez de `contas/testnet`
    assert mod.principal(pasta) == 0


def test_p5_reversor_avisa_sobre_conciliacao_de_caixa(svc, fake):
    conta = comprada(svc, fake)
    conta.store.put("ajuste_caixa", "-12.5")
    assert carregar_reversor().principal(Path(conta.store.db.url).parent) == 1


def test_p1_conciliar_importa_a_venda_que_vem_depois_de_uma_ordem_antiga(svc, fake):
    conta = comprada(svc, fake)
    copia, carteira = tabelas(conta), conta.store.get("carteira")
    fake.contas[KA]["ordens"].append({  # ordem antiga sem dono, anterior à venda que ficou fora da cópia
        "symbol": "BTCUSDT", "orderId": 9, "clientOrderId": "pq" + "c" * 32, "status": "FILLED",
        "executedQty": "0.001", "side": "BUY",
        "fills": [{"price": "50000", "qty": "0.001", "commission": "0", "commissionAsset": "BTC", "tradeId": 500000}]})
    fake._ids = itertools.count(600000)
    fake.falhar = None
    cair(fake)
    conta.store.put("marco_BTCUSDT", 10**7)  # o trabalhador não vê a ordem antiga e vende
    svc.testnet.vigiar()
    restaurar(conta, copia, carteira)
    conta.store.put("marco_BTCUSDT", 0)
    antes = len(vendas(fake))
    try:
        conta.conciliar_posicao("BTCUSDT", "conta-a", aceito_risco=True)
    except ValueError:
        pass
    svc.testnet.vigiar()
    assert len(vendas(fake)) == antes and not conta.carteira().positions


# ---- quarta rodada da revisão (commit 4c556cd) ----
def ordem_externa(fake, n, cid, lado, qty):
    fake.contas[KA]["ordens"].append({
        "symbol": "BTCUSDT", "orderId": n, "clientOrderId": cid, "status": "FILLED", "executedQty": str(qty),
        "side": lado, "fills": [{"price": "50000", "qty": str(qty), "commission": "0", "commissionAsset": "BTC",
                                 "tradeId": n}]})


def depois_da_copia(svc, fake, lado_novo, antiga, nova, antiga_primeiro=True):
    """Fora da cópia restaurada: uma venda no formato antigo e uma ordem desta conta no formato atual."""
    conta = comprada(svc, fake)
    q = conta.carteira().positions["BTCUSDT"]
    copia, carteira = tabelas(conta), conta.store.get("carteira")
    n_antiga, n_nova = (5000, 5001) if antiga_primeiro else (5001, 5000)
    ordem_externa(fake, n_antiga, "pq" + "a" * 32, "SELL", antiga(q))
    ordem_externa(fake, n_nova, client_id(conta.conta, "depois-da-copia"), lado_novo, nova(q))
    fake.contas[KA]["ordens"].sort(key=lambda o: o["orderId"])
    restaurar(conta, copia, carteira)
    return conta, q


@pytest.mark.parametrize("antiga_primeiro", [True, False])
def test_q1_ordem_importada_nao_faz_a_antiga_ser_esquecida(svc, fake, antiga_primeiro):
    conta, q = depois_da_copia(svc, fake, "BUY", lambda q: q, lambda q: D("0.001"), antiga_primeiro)
    cair(fake)
    for _ in range(3):
        svc.testnet.vigiar()
    assert conta.parada and not vendas(fake)


@pytest.mark.parametrize("antiga_primeiro", [True, False])
def test_q2_conciliar_desconta_a_venda_antiga_em_qualquer_ordem(svc, fake, antiga_primeiro):
    conta, q = depois_da_copia(svc, fake, "SELL", lambda q: D("0.001"), lambda q: q - D("0.001"), antiga_primeiro)
    conta.conciliar_posicao("BTCUSDT", "conta-a", aceito_risco=True)
    assert not conta.carteira().positions
    cair(fake)
    svc.testnet.vigiar()
    assert not vendas(fake)


def test_q2_conciliacao_interrompida_nao_esquece_a_venda_antiga(svc, fake, monkeypatch):
    conta, q = depois_da_copia(svc, fake, "SELL", lambda q: D("0.001"), lambda q: q - D("0.001"))
    original = conta._saldo
    monkeypatch.setattr(conta, "_saldo", lambda *a: None)  # falha depois de importar
    with pytest.raises(ValueError):
        conta.conciliar_posicao("BTCUSDT", "conta-a", aceito_risco=True)
    monkeypatch.setattr(conta, "_saldo", original)
    cair(fake)
    svc.testnet.vigiar()
    assert not vendas(fake)
    conta.conciliar_posicao("BTCUSDT", "conta-a", aceito_risco=True)
    assert not conta.carteira().positions
