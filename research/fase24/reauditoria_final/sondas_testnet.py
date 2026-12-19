"""Reauditoria final: sondas do reenvio de saída na Testnet (corretora falsa, sem rede). Cada teste IMPRIME o observado.

Rodar: copiar para tests/ e `pytest tests/test_zz_reaud.py -s`.
"""
import threading
from datetime import datetime, timedelta
from decimal import Decimal as D

from palacio.exchange.testnet import TestnetClient, TestnetError
from test_final_parada import comprada, envelhecer
from test_fase10_testnet import fake, svc  # noqa: F401


def vendas(fake):
    return [o for o in fake.enviadas if o["side"] == "SELL"]


def passar(conta, s):
    for cid, c in list(conta.store.db.execute("SELECT client_id, criada_em FROM tn_ordens")):
        conta.store.db.execute("UPDATE tn_ordens SET criada_em=? WHERE client_id=?",
                               ((datetime.fromisoformat(c) - timedelta(seconds=s)).isoformat(), cid))


def queda(svc, fake):
    conta = comprada(svc, fake)
    conta.parada_emergencia("conta-a")
    fake.precos["BTCUSDT"] = D("40000")
    return conta


def test_a_consulta_continua_atrasada_no_reenvio(svc, fake, monkeypatch):
    conta = queda(svc, fake)

    def nao_conhece(self, symbol, cid):
        raise TestnetError(400, -2013, "ordem não existe")
    monkeypatch.setattr(TestnetClient, "ordem", nao_conhece)
    fake.falhar = "depois"
    svc.testnet.vigiar()
    saldo0 = fake.contas["A" * 64]["saldo"]["BTC"]
    passar(conta, 75)
    conta.reconciliar()
    svc.testnet.vigiar()
    print("A vendas enviadas:", len(vendas(fake)), "saldo BTC", saldo0, "->", fake.contas["A" * 64]["saldo"]["BTC"])


def falhas(svc, fake, n):
    conta = queda(svc, fake)
    for _ in range(n):
        fake.falhar = "rejeitar"
        passar(conta, 1000)
        svc.testnet.vigiar()
    return conta


def test_b_parar_e_liquidar_fica_preso_na_espera(svc, fake):
    conta = falhas(svc, fake, 6)
    passar(conta, 60)
    r = conta.parada_emergencia("conta-a", liquidar=True)
    espera = 0
    while conta.carteira().positions and espera < 1200:
        svc.testnet.vigiar()
        passar(conta, 5)
        espera += 5
    print("B resposta da parada:", {k: r[k] for k in ("parada", "liquidar", "erros")}, "| segundos até vender depois de pedir:", espera)


def test_c_execucao_parcial_tambem_espera(svc, fake, monkeypatch):
    conta = queda(svc, fake)
    original = fake._ordem

    def parcial(c, q):
        if q["side"] == "SELL":
            meia = (D(q["quantity"]) / 2).quantize(D("0.00001"))
            st, corpo = original(c, {**q, "quantity": str(meia)})
            c["ordens"][-1]["status"] = "EXPIRED"
            import json
            return st, json.dumps(c["ordens"][-1]).encode()
        return original(c, q)
    monkeypatch.setattr(fake, "_ordem", parcial)
    t, marcas = 0, []
    while conta.carteira().positions and t < 3600:
        antes = len(vendas(fake))
        svc.testnet.vigiar()
        if len(vendas(fake)) > antes:
            marcas.append((t, str(conta.carteira().positions.get("BTCUSDT"))))
        passar(conta, 5)
        t += 5
    print("C (segundo, restante):", marcas)


def test_d_envio_fora_por_40_min(svc, fake, monkeypatch):
    conta = queda(svc, fake)
    fora = [True]
    original = fake._ordem
    monkeypatch.setattr(fake, "_ordem", lambda c, q: (_ for _ in ()).throw(TimeoutError("x")) if fora[0] else original(c, q))
    t, volta, tentativas = 0, 2400, []
    while conta.carteira().positions and t < 6000:
        fora[0] = t < volta
        n = conta.store.db.execute("SELECT COUNT(*) FROM tn_ordens WHERE side='SELL'")[0][0]
        svc.testnet.vigiar()
        if conta.store.db.execute("SELECT COUNT(*) FROM tn_ordens WHERE side='SELL'")[0][0] > n:
            tentativas.append(t)
        if t % 60 == 0:
            conta.reconciliar()
        passar(conta, 5)
        t += 5
    print("D tentativas em s:", tentativas, "| corretora voltou em", volta, "| vendido em", t - 5)


def test_e_historico_durante_a_espera_e_alerta(svc, fake):
    conta = falhas(svc, fake, 5)
    total = lambda ev: conta.store.db.execute("SELECT COUNT(*) FROM audit WHERE event=?", (ev,))[0][0]
    passar(conta, 10)
    antes = total("testnet_decisao")
    for _ in range(120):  # 10 min de vigilância, a cada 5 s
        svc.testnet.vigiar()
    print("E registros testnet_decisao em 120 voltas de espera:", total("testnet_decisao") - antes,
          "| alertas:", total("testnet_protecao_repetida"), "| resumo:", conta.resumo().get("motivo_parada"))


def test_f_concorrencia(svc, fake):
    conta = queda(svc, fake)
    ts = [threading.Thread(target=f) for f in [svc.testnet.vigiar] * 6 + [conta.reconciliar] * 3
          + [lambda: conta.parada_emergencia("conta-a", liquidar=True)] * 2]
    [t.start() for t in ts]
    [t.join() for t in ts]
    svc.testnet.vigiar()
    print("F vendas:", len(vendas(fake)), "posições:", dict(conta.carteira().positions))
