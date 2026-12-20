"""Achados D1 a D5 da auditoria externa: cada teste falha no commit 6e8f974/d7f17e0 e passa com a correção.

A corretora falsa daqui pode mentir: esconder a ordem na consulta, atrasar os negócios e mostrar saldo velho.
"""
import copy
import subprocess
import sys
import textwrap
import threading
from datetime import timedelta
from decimal import Decimal as D
from types import SimpleNamespace

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("cryptography")
from conftest import ROOT, order, quote  # noqa: E402
from palacio.exchange import cli  # noqa: E402
from palacio.exchange.contas_testnet import ContasTestnet, LimitesConta  # noqa: E402
from palacio.simulation import broker  # noqa: E402
from palacio.exchange.cofre import Cofre, nova_chave  # noqa: E402
from palacio.exchange.testnet import TestnetClient, TestnetError  # noqa: E402
from palacio.schemas import utcnow  # noqa: E402
from test_fase10_testnet import KA, SA, cotacoes, decisao, fake, svc  # noqa: E402,F401
from test_final_parada import comprada, conta_testnet, envelhecer, restaurar, tabelas  # noqa: E402


def vendas(fake):
    return [o for o in fake.enviadas if o["side"] == "SELL"]


def cair(fake):
    fake.precos["BTCUSDT"] = D("40000")


def fora(*a, **k):
    raise TestnetError(503, None, "fora do ar", True)


class Atrasada:
    """Liga e desliga o que a corretora 'ainda não mostra'."""

    def __init__(self, fake, *, ordem=True, negocios=True, saldo=False):
        self.fake, self.ordem, self.negocios, self.saldo, self.ativa = fake, ordem, negocios, saldo, True
        self.velho = copy.deepcopy({k: c["saldo"] for k, c in fake.contas.items()})

    def __call__(self, method, url, headers, timeout):
        if self.ativa and method == "GET":
            if self.ordem and "/api/v3/order?" in url:
                return self.fake._erro(400, -2013, "Order does not exist.")
            if self.negocios and "/api/v3/myTrades" in url:
                return self.fake._ok([])
            if self.saldo and "/api/v3/account" in url:
                chave = headers["X-MBX-APIKEY"]
                atual, self.fake.contas[chave]["saldo"] = self.fake.contas[chave]["saldo"], self.velho[chave]
                try:
                    return self.fake(method, url, headers, timeout)
                finally:
                    self.fake.contas[chave]["saldo"] = atual
        return self.fake(method, url, headers, timeout)


# ---- D1: restauração ----
def test_d1_copia_com_posicao_e_sem_nenhuma_execucao_nao_vende(svc, fake):
    conta = comprada(svc, fake)
    conta.store.db.execute("DELETE FROM tn_execucoes")
    cair(fake)
    svc.testnet.vigiar()
    assert not vendas(fake) and conta.parada
    assert "BTCUSDT" in conta.store.get("protecao_falhando")


def test_d1_historico_parcial_da_compra_nao_vende_quantidade_errada(svc, fake):
    conta = comprada(svc, fake)
    conta.store.db.execute("UPDATE tn_execucoes SET qty='0.00001'")
    cair(fake)
    svc.testnet.vigiar()
    assert not vendas(fake) and conta.parada


@pytest.mark.parametrize("etapa", ["antes_de_gravar", "depois_da_primeira"])
def test_d1_reinicio_no_meio_da_importacao_nao_vende_de_novo(svc, fake, monkeypatch, etapa):
    conta = comprada(svc, fake)
    copia, carteira = tabelas(conta), conta.store.get("carteira")
    cair(fake)
    svc.testnet.vigiar()
    restaurar(conta, copia, carteira)
    original = conta._registrar

    def morrer(*a):
        if etapa == "depois_da_primeira":
            original(*a)
        raise KeyboardInterrupt
    monkeypatch.setattr(conta, "_registrar", morrer)
    with pytest.raises(KeyboardInterrupt):
        conta.reconciliar()
    monkeypatch.setattr(conta, "_registrar", original)
    svc.testnet.vigiar()
    assert len(vendas(fake)) == 1 and not conta.carteira().positions


def test_d1_compra_fora_da_copia_e_detectada_e_para_a_conta(svc, fake):
    conta = conta_testnet(svc, "conta-a", KA, SA)
    copia, carteira = tabelas(conta), conta.carteira()
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    restaurar(conta, copia, None)
    assert not conta.carteira().positions
    r = conta.reconciliar()
    assert conta.parada and conta.carteira().positions and r is not None


# ---- D2: consultas atrasadas ----
def perdida(svc, fake, **atraso):
    conta = comprada(svc, fake)
    mentira = Atrasada(fake, **atraso)
    svc.testnet._transport = conta._transport = mentira
    cair(fake)
    fake.falhar = "depois"  # executa e a resposta se perde
    svc.testnet.vigiar()
    envelhecer(conta)
    conta.reconciliar()
    assert conta.a_conciliar()
    return conta, mentira


def insistir(svc, conta):
    for _ in range(4):
        envelhecer(conta, 1000)
        conta.store.put("procurada_BTCUSDT", None)
        svc.testnet.vigiar()


def test_d2_tudo_atrasado_nunca_reenvia_sozinho(svc, fake):
    conta, _ = perdida(svc, fake)
    insistir(svc, conta)
    conta.reconciliar()
    assert len(vendas(fake)) == 1


@pytest.mark.usefixtures("comportamento_anterior")
def test_d2_liberacao_sem_declarar_o_risco_e_recusada(svc, fake):
    conta, _ = perdida(svc, fake)
    with pytest.raises(ValueError, match="duas vezes"):
        conta.liberar_reenvio("BTCUSDT", "conta-a")
    insistir(svc, conta)
    assert len(vendas(fake)) == 1


@pytest.mark.usefixtures("comportamento_anterior")
def test_d2_saldo_que_caiu_contradiz_o_2013_e_impede_a_liberacao(svc, fake):
    conta, _ = perdida(svc, fake)
    with pytest.raises(ValueError, match="saldo"):
        conta.liberar_reenvio("BTCUSDT", "conta-a", aceito_risco=True)
    assert len(vendas(fake)) == 1


@pytest.mark.usefixtures("comportamento_anterior")
def test_d2_ordem_liberada_que_aparece_antes_do_reenvio_cancela_o_reenvio(svc, fake):
    conta, mentira = perdida(svc, fake, saldo=True)
    conta.liberar_reenvio("BTCUSDT", "conta-a", aceito_risco=True)
    mentira.ativa = False  # a corretora finalmente mostra
    svc.testnet.vigiar()
    assert len(vendas(fake)) == 1 and not conta.carteira().positions


@pytest.mark.usefixtures("comportamento_anterior")
def test_d2_venda_em_dobro_descoberta_depois_e_registrada_e_para_a_conta(svc, fake):
    conta, mentira = perdida(svc, fake, saldo=True)
    conta.liberar_reenvio("BTCUSDT", "conta-a", aceito_risco=True)
    insistir(svc, conta)  # risco aceito: a segunda venda sai
    assert len(vendas(fake)) == 2
    mentira.ativa = False
    conta.reconciliar()
    assert conta.parada and "duas vezes" in conta.store.get("halt_motivo")


# ---- D3: dois processos no mesmo arquivo ----
FILHO = textwrap.dedent("""
    import sys, time
    from decimal import Decimal as D
    from pathlib import Path
    sys.path[:0] = [sys.argv[4], sys.argv[4] + "/../src"]
    from fake_testnet import FakeTestnet
    from palacio.exchange.cofre import Cofre
    from palacio.exchange.contas_testnet import ContaTestnet
    from palacio.risk.engine import RiskEngine
    from palacio.risk.limits import load_limits
    from conftest import ROOT
    from palacio.schemas import Action
    from test_fase10_testnet import KA, SA, cotacoes, decisao
    arquivo, chave, registro, _, nome = sys.argv[1:]
    fake = FakeTestnet(); fake.nova_conta(KA, SA)
    fake._ids = __import__("itertools").count(900_000 + 1000 * int(nome[-1]))

    def lenta(method, url, headers, timeout):
        if method == "POST":
            with open(registro, "a") as f:
                f.write("POST\\n")
        return fake(method, url, headers, timeout)

    original = RiskEngine.check

    def esperar_o_outro(self, *a):  # entre "não há nada pendente" e a gravação: os dois processos se encontram aqui
        r = original(self, *a)
        (Path(registro).parent / nome).touch()
        fim = time.time() + 5
        while len(list(Path(registro).parent.glob("filho*"))) < 2 and time.time() < fim:
            time.sleep(0.02)
        return r
    RiskEngine.check = esperar_o_outro
    conta = ContaTestnet(Path(arquivo), Path(arquivo).stem, load_limits(ROOT / "config" / "risk_limits.yaml"), Cofre(chave), lenta)
    d = decisao(Action.CLOSE, price="40000", key=nome)
    r = conta.executar(d, cotacoes("40000")["BTCUSDT"], d.created_at, origem="conselho")
    print(r["resultado"], r["motivos"])
""")


def test_d3_dois_processos_nao_vendem_a_mesma_posicao(svc, fake, tmp_path):
    conta = comprada(svc, fake)
    arquivo = svc.testnet.pasta / f"{conta.conta}.db"
    script, registro = tmp_path / "processo.py", tmp_path / "posts.txt"
    script.write_text(FILHO, encoding="utf-8")
    chave = nova_chave()
    conta.store.put("credencial", Cofre(chave).cifrar(conta.conta, {"api_key": KA, "api_secret": SA}))
    testes = str(__import__("pathlib").Path(__file__).parent)
    filhos = [subprocess.Popen([sys.executable, str(script), str(arquivo), chave, str(registro), testes, f"filho{i}"],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i in (1, 2)]
    saidas = [f.communicate(timeout=180) for f in filhos]
    assert all(f.returncode == 0 for f in filhos), saidas
    assert registro.read_text().count("POST") == 1, saidas


def test_d3_resposta_atrasada_nao_rebaixa_ordem_ja_aplicada(svc, fake):
    conta = comprada(svc, fake)
    cid, ordem = conta.ordens()[0]["client_id"], fake.enviadas[0]
    conta._registrar(cid, {**ordem, "status": "NEW", "executedQty": "0"}, [])
    assert conta._status(cid) == "executada"


def test_d3_erro_de_envio_atrasado_nao_apaga_resultado_ja_conferido(svc, fake, monkeypatch):
    conta = comprada(svc, fake)
    original = TestnetClient.enviar_mercado

    def outro_processo_confere(self, symbol, side, qty, cid):
        r = original(self, symbol, side, qty, cid)
        conta._resolver(self, cid, symbol)
        raise TestnetError(503, None, "tempo esgotado", True)
    monkeypatch.setattr(TestnetClient, "enviar_mercado", outro_processo_confere)
    cair(fake)
    svc.testnet.vigiar()
    assert [o["status"] for o in conta.ordens() if o["side"] == "SELL"] == ["executada"]


# ---- D5: os outros ativos seguem protegidos ----
def test_d5_inconsistencia_em_um_ativo_nao_tira_a_protecao_do_outro(svc, fake):
    conta = comprada(svc, fake)
    envelhecer(conta, 10_000)
    conta.store.put("carteira", {**conta.store.get("carteira"), "last_buy_at": {}})
    svc.testnet.replicar(decisao(qty="0.2", price="2500", symbol="ETHUSDT"), cotacoes("2500", symbol="ETHUSDT"),
                         utcnow(), D("10000"))
    assert set(conta.carteira().positions) == {"BTCUSDT", "ETHUSDT"}
    conta.store.db.execute("DELETE FROM tn_execucoes WHERE symbol='BTCUSDT'")
    fake.precos["BTCUSDT"], fake.precos["ETHUSDT"] = D("40000"), D("2000")
    svc.testnet.vigiar()
    assert [o["symbol"] for o in vendas(fake)] == ["ETHUSDT"]


def test_d3_mesmo_numero_de_negocio_em_ativos_diferentes_nao_se_perde(svc, fake):
    conta = comprada(svc, fake)
    trade_id = conta.execucoes()[0]["trade_id"]
    conta.store.db.execute("INSERT INTO tn_execucoes(trade_id,client_id,symbol,side,price,qty,quote_qty,commission,"
                           "commission_asset,at) VALUES (?,'x','ETHUSDT','BUY','1','1','1','0','ETH',?) "
                           "ON CONFLICT(symbol, trade_id, client_id) DO NOTHING", (trade_id, utcnow().isoformat()))
    assert len(conta.execucoes()) == 2


def test_banco_antigo_e_migrado_sem_perder_execucoes(svc, fake):
    conta = comprada(svc, fake)
    antes, db = conta.execucoes(), conta.store.db
    db.execute("ALTER TABLE tn_execucoes RENAME TO t")
    db.execute("CREATE TABLE tn_execucoes(trade_id BIGINT PRIMARY KEY, client_id TEXT, symbol TEXT, side TEXT, "
               "price TEXT, qty TEXT, quote_qty TEXT, commission TEXT, commission_asset TEXT, at TEXT)")
    db.execute("INSERT INTO tn_execucoes SELECT * FROM t")
    db.execute("DROP TABLE t")
    conta._migrar_execucoes()
    conta._migrar_execucoes()  # repetir não muda nada
    assert conta.execucoes() == antes
    assert [r[1] for r in db.execute("PRAGMA table_info(tn_execucoes)") if r[5]] == ["trade_id", "client_id", "symbol"]


# ---- D4: nenhum caminho compra com a parada ativa ----
def parar_durante(svc, metodo, trecho, fazer):
    """Executa `fazer` em outra thread no instante da chamada (como outra requisição da API)."""
    original, feito = svc.testnet._transport, []

    def t(method, url, headers, timeout):
        if not feito and method == metodo and trecho in url:
            feito.append(1)
            outra = threading.Thread(target=fazer)
            outra.start()
            outra.join(20)
        return original(method, url, headers, timeout)
    svc.testnet._transport = t
    for c in svc.testnet.todas():
        c._transport = t


@pytest.mark.parametrize("comando", ["ordem_teste", "validar"])
def test_d4_cli_montada_do_ambiente_obedece_a_parada_do_sistema(tmp_path, fake, monkeypatch, comando):
    from palacio.store import Store
    chave = nova_chave()
    env = {"PALACIO_DATA": str(tmp_path), "PALACIO_CREDENCIAIS_CHAVE": chave, "PALACIO_CONFIG": str(ROOT / "config")}
    contas = cli.contas_do_ambiente(env)
    contas._transport = contas.publico._transport = fake  # nada sai para a rede
    conta_testnet(SimpleNamespace(testnet=contas), "conta-a", KA, SA)
    Store(tmp_path / "palacio.db").put("halt", True)
    monkeypatch.setattr(cli, "_volatilidade", lambda s: D("2"))
    args = (contas, "conta-a", "BTCUSDT", D("20")) + (("BUY",) if comando == "ordem_teste" else ())
    getattr(cli, comando)(*args)
    assert not fake.enviadas


def test_d4_o_servico_liga_a_parada_do_sistema_nas_contas(tmp_path, monkeypatch):
    from palacio.service import Service
    s = Service(env={"PALACIO_DATA": str(tmp_path), "PALACIO_CREDENCIAIS_CHAVE": nova_chave()})
    assert s.testnet.parada_global() is False
    s.store.put("halt", True)
    assert s.testnet.parada_global() is True


def test_d4_parada_da_conta_no_meio_do_envio_avisa_que_ha_ordem_em_voo(svc, fake):
    conta = conta_testnet(svc, "conta-a", KA, SA)
    resposta = []
    parar_durante(svc, "POST", "/order", lambda: resposta.append(conta.parada_emergencia("x")))
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    assert any("pode executar depois" in e for e in resposta[0]["erros"])


def test_d4_liquidacao_pedida_com_compra_em_voo_nao_se_perde(svc, fake):
    conta = conta_testnet(svc, "conta-a", KA, SA)
    outro = ContasTestnet(svc.testnet.pasta, svc.limits, svc.testnet.cofre, fake)  # como outro processo

    def parar_e_vigiar():
        outro.de("conta-a").parada_emergencia("x", liquidar=True)
        outro.vigiar()
    parar_durante(svc, "POST", "/order", parar_e_vigiar)
    svc.testnet.replicar(decisao(), cotacoes(), utcnow(), D("10000"))
    assert conta.resumo()["liquidando"]
    svc.testnet.vigiar()
    assert not conta.carteira().positions and len(vendas(fake)) == 1


def test_d4_retomar_nao_apaga_parada_que_chegou_durante_a_conferencia(svc, fake):
    conta = comprada(svc, fake)
    conta.parada_emergencia("x")
    parar_durante(svc, "GET", "openOrders", lambda: conta.parada_emergencia("y", liquidar=True))
    with pytest.raises(ValueError, match="nova parada"):
        conta.retomar("x")
    assert conta.parada and conta.resumo()["liquidando"]


def test_d4_tirar_o_ativo_dos_limites_nao_desliga_o_stop(svc, fake):
    conta = comprada(svc, fake)
    conta.definir_limites(LimitesConta(allowed_symbols=["ETHUSDT"]), "conta-a")
    cair(fake)
    svc.testnet.vigiar()
    assert len(vendas(fake)) == 1


def test_d4_parada_entre_a_verificacao_e_a_gravacao_da_compra_simulada(svc, monkeypatch):
    original = broker.verify

    def parar_depois(*a, **k):
        r = original(*a, **k)
        svc.emergency_stop("outro")
        return r
    monkeypatch.setattr(broker, "verify", parar_depois)
    with svc.writer():
        _, fill = svc.broker.execute(order(qty="1", now=utcnow()), quote("100", at=utcnow()), utcnow())
    assert fill is None and not svc.broker.snapshot().positions


# ---- D5 e proteções internas que nenhum teste cobria (mutações) ----
def test_d5_venda_parcial_incerta_volta_a_ser_protegida_antes_de_um_minuto(svc, fake):
    conta = comprada(svc, fake)
    cair(fake)
    fake.falhar = "depois"
    svc.testnet.vigiar()
    conta.store.db.execute("UPDATE tn_ordens SET status='incerta', aplicada=0 WHERE side='SELL'")
    conta.store.db.execute("DELETE FROM tn_execucoes WHERE side='SELL'")
    conta.store.db.execute("UPDATE tn_ordens SET criada_em=? WHERE side='SELL'",
                           ((utcnow() - timedelta(seconds=10)).isoformat(),))
    conta._cobrar_pendentes()
    assert [o["status"] for o in conta.ordens() if o["side"] == "SELL"] == ["executada"]


def test_d3_queda_no_meio_da_aplicacao_nao_deixa_nada_pela_metade(svc, fake, monkeypatch):
    conta = comprada(svc, fake)
    cair(fake)
    original = conta._salvar

    def morrer(p):
        original(p)
        if any(o["side"] == "SELL" for o in conta.ordens()):  # depois das execuções, antes de fechar a transação
            raise KeyboardInterrupt
    monkeypatch.setattr(conta, "_salvar", morrer)
    with pytest.raises(KeyboardInterrupt):
        svc.testnet.vigiar()
    monkeypatch.setattr(conta, "_salvar", original)
    assert [o["status"] for o in conta.ordens() if o["side"] == "SELL"] == ["enviando"]
    assert len(conta.execucoes()) == 1 and conta.carteira().positions
    envelhecer(conta)
    svc.testnet.vigiar()
    assert not conta.carteira().positions and len(conta.execucoes()) == 2 and len(vendas(fake)) == 1


@pytest.mark.usefixtures("comportamento_anterior")
def test_d2_liberacao_nao_sobrescreve_ordem_que_outro_processo_resolveu(svc, fake, monkeypatch):
    conta = comprada(svc, fake)
    cair(fake)
    fake.falhar = "antes"
    svc.testnet.vigiar()
    envelhecer(conta)
    conta.reconciliar()
    cid = conta.a_conciliar()[0]["client_id"]
    original = TestnetClient.ordem

    def outro_resolve(self, symbol, client_id):
        conta.store.db.execute("UPDATE tn_ordens SET status='executada' WHERE client_id=?", (cid,))
        return original(self, symbol, client_id)
    monkeypatch.setattr(conta, "_localizar", lambda *a: True)
    monkeypatch.setattr(TestnetClient, "ordem", outro_resolve)
    assert conta.liberar_reenvio("BTCUSDT", "conta-a", aceito_risco=True)["liberadas"] == []
    assert conta._status(cid) == "executada"


def test_d4_retomar_o_sistema_nao_apaga_parada_recem_chegada(svc, monkeypatch):
    svc.emergency_stop("dono")
    original = svc.broker.reconcile

    def parar_durante():
        svc.emergency_stop("outro", liquidate=True)
        return original()
    monkeypatch.setattr(svc.broker, "reconcile", parar_durante)
    with pytest.raises(RuntimeError, match="nova parada"):
        svc.resume()
    assert svc.store.get("halt") and svc.store.get("liquidate")
