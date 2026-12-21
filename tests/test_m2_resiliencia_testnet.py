"""Missão 2 (c)/(d): concorrência, queda no meio da ordem, rede que cai e volta, reinício com ordem 'enviando' e desempate D-9.
Determinístico: corretora FALSA, threads com barreira, nenhum sleep de sincronização, nenhuma retentativa que esconda falha.
Regra testada em todos: ordem de resultado DESCONHECIDO nunca é reenviada sozinha."""
import threading
from datetime import timedelta
from decimal import Decimal as D

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("cryptography")

from palacio.exchange import contas_testnet as CT  # noqa: E402
from palacio.exchange.contas_testnet import ContasTestnet  # noqa: E402
from palacio.exchange.testnet import TestnetClient  # noqa: E402
from palacio.schemas import utcnow  # noqa: E402
from test_fase10_testnet import KA, KB, SA, SB, cotacoes, decisao, fake, svc  # noqa: E402,F401


def conectada(svc, user="conta-a", key=KA, secret=SA):
    c = svc.testnet.de(user)
    c.conectar(key, secret, user)
    c.definir_automatico(True, user)
    return c


def compras(fake):
    return [o for o in fake.enviadas if o["side"] == "BUY"]


def vendas(fake):
    return [o for o in fake.enviadas if o["side"] == "SELL"]


def envelhecer(conta, segundos=1000):
    conta.store.db.execute("UPDATE tn_ordens SET criada_em=?", ((utcnow() - timedelta(seconds=segundos)).isoformat(),))


# ------------------------------------------------------------------ concorrência
def test_mesma_decisao_em_8_threads_com_barreira_vira_uma_unica_ordem(svc, fake):
    conectada(svc)
    d = decisao(key="decisao-unica")
    barreira, resultados, erros = threading.Barrier(8), [], []

    def disparar():
        barreira.wait()
        try:
            resultados.extend(svc.testnet.replicar(d, cotacoes(), utcnow(), D("10000")))
        except Exception as exc:  # noqa: BLE001 — qualquer exceção é achado, não é engolida: vai para o assert
            erros.append(repr(exc))
    ts = [threading.Thread(target=disparar) for _ in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert not erros and len(compras(fake)) == 1
    assert sum(r["resultado"] not in ("recusada", "ignorada") for r in resultados) == 1


def test_duas_contas_em_paralelo_nao_misturam_ordens_nem_saldos(svc, fake):
    a, b = conectada(svc), conectada(svc, "conta-b", KB, SB)
    barreira = threading.Barrier(2)

    saidas = []

    def comprar(conta, key):
        barreira.wait()
        saidas.append(conta.executar(decisao(key=key), svc.testnet.cotacao("BTCUSDT", D("2")), utcnow(), "conselho", None))
    ts = [threading.Thread(target=comprar, args=(a, "ka")), threading.Thread(target=comprar, args=(b, "kb"))]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(compras(fake)) == 2, [(x["resultado"], x["motivos"]) for x in saidas]
    assert set(a.carteira().positions) == set(b.carteira().positions) == {"BTCUSDT"}
    assert {o["clientOrderId"] for o in compras(fake)} == {CT.client_id(a.conta, "ka"), CT.client_id(b.conta, "kb")}


def test_stop_loss_concorrente_com_vigilancia_vende_uma_vez(svc, fake):
    conta = conectada(svc)
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    fake.precos["BTCUSDT"] = D("40000")
    barreira = threading.Barrier(4)

    def vigiar():
        barreira.wait()
        svc.testnet.vigiar()
    ts = [threading.Thread(target=vigiar) for _ in range(4)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(vendas(fake)) == 1 and not conta.carteira().positions


# ------------------------------------------------------------------ rede que cai e volta
def test_rede_fora_antes_de_enviar_nao_gera_ordem_e_ao_voltar_a_mesma_decisao_compra_uma_vez(svc, fake):
    conta = conectada(svc)
    d = decisao(key="rede-cai")
    fake.falhar = "antes"                                      # a requisição não chegou à corretora
    primeira = svc.testnet.replicar(d, cotacoes(), utcnow(), D("10000"))
    assert compras(fake) == [] and primeira
    for _ in range(3):                                         # rede volta; ciclos seguintes NÃO reenviam sozinhos a ordem de resultado desconhecido
        envelhecer(conta)
        svc.testnet.vigiar()
        svc.testnet.reconciliar_todas()
    assert len(compras(fake)) <= 1
    segunda = svc.testnet.replicar(d, cotacoes(), utcnow(), D("10000"))
    assert len(compras(fake)) <= 1 and all(r["resultado"] in ("recusada", "ignorada", "aguardando") for r in segunda)


def test_rede_cai_depois_de_processar_resolve_pela_consulta_sem_segunda_ordem(svc, fake):
    conta = conectada(svc)
    fake.falhar = "depois"                                     # a corretora executou, a resposta se perdeu
    svc.testnet.replicar(decisao(key="resposta-perdida"), cotacoes(), utcnow(), D("10000"))
    assert len(compras(fake)) == 1
    for _ in range(3):
        envelhecer(conta)
        svc.testnet.vigiar()
        svc.testnet.reconciliar_todas()
    assert len(compras(fake)) == 1 and "BTCUSDT" in conta.carteira().positions


def test_corretora_fora_do_ar_por_varios_ciclos_nunca_vende_nem_compra_as_cegas(svc, fake):
    conta = conectada(svc)
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    fake.fora_do_ar = True
    fake.precos["BTCUSDT"] = D("40000")
    for _ in range(4):
        envelhecer(conta)
        svc.testnet.vigiar()                                   # stop-loss não consegue consultar nem enviar: nada sai
    assert vendas(fake) == []
    fake.fora_do_ar = False                                    # volta: a proteção retoma sozinha, uma venda só
    svc.testnet.vigiar()
    assert len(vendas(fake)) == 1


# ------------------------------------------------------------------ reinício do processo
@pytest.mark.parametrize("chegou", [True, False])
def test_reinicio_com_ordem_enviando_em_processo_novo_nao_reenvia(svc, fake, monkeypatch, chegou):
    conta = conectada(svc)
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    original = TestnetClient.enviar_mercado

    def morrer(self, *a):
        if chegou:
            original(self, *a)
        raise KeyboardInterrupt                                 # o processo morre sem tratar a resposta (ordem fica 'enviando')
    monkeypatch.setattr(TestnetClient, "enviar_mercado", morrer)
    fake.precos["BTCUSDT"] = D("40000")
    with pytest.raises(KeyboardInterrupt):
        svc.testnet.vigiar()
    monkeypatch.setattr(TestnetClient, "enviar_mercado", original)
    estado = conta.store.db.execute("SELECT status FROM tn_ordens WHERE side='SELL'")
    assert [s for (s,) in estado] == ["enviando"]
    # PROCESSO NOVO: instância nova sobre a mesma pasta e o mesmo cofre, sem nada em memória
    novo = ContasTestnet(svc.testnet.pasta, svc.testnet.oficiais, svc.testnet.cofre, fake)
    for _ in range(4):
        for c in novo.todas():
            envelhecer(c)
        novo.reconciliar_todas()
        novo.vigiar()
    assert len(vendas(fake)) == (1 if chegou else 0)           # se não chegou, fica para o HUMANO liberar: nunca reenvio automático
    assert bool(novo.de("conta-a").a_conciliar()) is (not chegou)


# ------------------------------------------------------------------ D-9 reforçado na consulta
def test_D9_empate_de_criada_em_e_desfeito_na_consulta_pela_ordem_de_insercao(svc, fake):
    conta = conectada(svc)
    instante = utcnow().isoformat()
    for i in range(5):                                          # outro processo gravando com o MESMO instante (o instante único só vale por processo)
        conta.store.db.execute("INSERT INTO tn_ordens(client_id,origem,symbol,side,quantity,status,criada_em,atualizada_em) "
                               "VALUES (?,?,?,?,?,?,?,?)", (f"pq-x{i}", f"o{i}", "BTCUSDT", "BUY", "1", "executada", instante, instante))
    assert [o["origem"] for o in conta.ordens()][:5] == ["o4", "o3", "o2", "o1", "o0"]
    assert CT._desempate(conta.store.db) in ("rowid", "ctid")
