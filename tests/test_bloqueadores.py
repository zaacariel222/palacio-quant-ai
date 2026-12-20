"""Encerramento dos bloqueadores (20/12/2026): venda incerta, três comandos de parada e recuperação após backup.
Tudo com corretora falsa, chaves falsas e bancos temporários."""
import itertools
import shutil
from decimal import Decimal as D
from pathlib import Path

import pytest

from palacio import backup_contas
from palacio.exchange.contas_testnet import MARCADOR, ContaTestnet
from palacio.exchange.testnet import TestnetError
from palacio.schemas import utcnow
from test_auditoria_externa import cair, insistir, perdida, vendas
from test_fase10_testnet import A, KA, KB, SA, SB, api, cotacoes, decisao, fake, h, svc  # noqa: F401
from test_final_parada import comprada, restaurar, tabelas


def marcar_restaurado(conta, marca="restauracao-1"):
    conta._marcador.write_text(marca, "utf-8")


# ---- M1: venda incerta nunca se repete ----
def test_padrao_nao_libera_reenvio_nem_com_risco_aceito(svc, fake):
    assert ContaTestnet.liberacao_manual is False
    conta, mentira = perdida(svc, fake, saldo=True)  # o cenário que antes vendia duas vezes
    with pytest.raises(ValueError, match="desativado"):
        conta.liberar_reenvio("BTCUSDT", "conta-a", aceito_risco=True)
    insistir(svc, conta)
    mentira.ativa = False
    insistir(svc, conta)
    conta.reconciliar()
    assert len(vendas(fake)) == 1 and not conta.carteira().positions
    assert conta.store.events("testnet_reenvio_recusado", 5)


def test_entregar_nao_envia_ordem_e_registra_a_evidencia(svc, fake):
    conta, mentira = perdida(svc, fake)
    with pytest.raises(ValueError, match="ENCERRAR BTCUSDT"):
        conta.encerrar_sem_reenviar("BTCUSDT", "conta-a", "sim")
    enviadas = len(fake.enviadas)
    r = conta.encerrar_sem_reenviar("BTCUSDT", "conta-a", "ENCERRAR BTCUSDT")
    insistir(svc, conta)
    assert len(fake.enviadas) == enviadas and r["ordem_enviada"] is False
    assert not conta.carteira().positions and conta.parada
    assert conta.estado()["posicoes_estado"]["BTCUSDT"]["estado"] == "entregue_ao_operador_sem_protecao"
    caixa = conta.carteira().cash
    mentira.ativa = False  # a ordem original finalmente aparece
    conta.reconciliar()
    assert conta.carteira().cash == caixa and not conta.carteira().positions  # registrada, não aplicada de novo
    assert "TINHA sido executada" in conta.store.get("halt_motivo") and len(fake.enviadas) == enviadas
    assert conta.store.db.execute("SELECT status FROM tn_ordens WHERE side='SELL' AND origem='stop_loss'")[0][0] \
        == "executada_fora"


def test_entregar_so_existe_quando_ha_incerteza(svc, fake):
    conta = comprada(svc, fake)
    with pytest.raises(ValueError, match="não há incerteza"):
        conta.encerrar_sem_reenviar("BTCUSDT", "conta-a", "ENCERRAR BTCUSDT")


def test_conciliar_nao_mantem_a_venda_uma_posicao_incerta(svc, fake):
    conta = comprada(svc, fake)
    conta.store.db.execute("DELETE FROM tn_execucoes")
    with pytest.raises(ValueError, match="encerrar-sem-reenviar"):
        conta.conciliar_posicao("BTCUSDT", "conta-a", aceito_risco=True)
    conta.encerrar_sem_reenviar("BTCUSDT", "conta-a", "ENCERRAR BTCUSDT")
    assert conta.reconciliar()["ok"] and not vendas(fake)


def test_ordem_duplicada_e_resultado_desconhecido_nao_recusa(svc, fake):
    conta = comprada(svc, fake)

    def duplicada(method, url, headers, timeout):
        if method == "POST":
            return 400, b'{"code": -2010, "msg": "Duplicate order sent."}'
        return fake(method, url, headers, timeout)

    svc.testnet._transport = conta._transport = duplicada
    cair(fake)
    insistir(svc, conta)
    estados = [r[0] for r in conta.store.db.execute("SELECT status FROM tn_ordens WHERE side='SELL'")]
    assert estados == ["nao_enviada"]


def test_testnet_zerada_com_posicao_aberta_tem_saida(svc, fake):
    conta = comprada(svc, fake)
    fake._ids = itertools.count(1)
    fake.contas[KA]["ordens"] = []
    fake.contas[KA]["saldo"]["BTC"] = D(0)
    assert not conta.reconciliar()["ok"]
    conta.encerrar_sem_reenviar("BTCUSDT", "conta-a", "ENCERRAR BTCUSDT")
    conta.desconectar("conta-a")
    conta.conectar(KA, SA, "conta-a")
    assert conta.conectada and not vendas(fake)


# ---- M5: três comandos ----
def test_pausar_bloqueia_entradas_e_mantem_o_stop(svc, fake):
    conta = comprada(svc, fake)
    assert conta.pausar("conta-a")["estado_conta"] == "parada"
    r = conta.executar(decisao(symbol="ETHUSDT", price="3000", key="nova"), cotacoes("3000", symbol="ETHUSDT")["ETHUSDT"],
                       utcnow())
    assert r["resultado"] == "recusada"
    cair(fake)
    svc.testnet.vigiar()
    assert len(vendas(fake)) == 1


def test_parar_e_proteger_desliga_a_estrategia_e_so_cancela_compras(svc, fake, monkeypatch):
    conta = comprada(svc, fake)
    abertas = [{"clientOrderId": "pqcompra", "side": "BUY"}, {"clientOrderId": "pqvenda", "side": "SELL"}]
    canceladas = []
    cliente = conta.cliente()
    monkeypatch.setattr(cliente, "abertas", lambda s=None: abertas if s == "BTCUSDT" else [])
    monkeypatch.setattr(cliente, "cancelar", lambda s, cid: canceladas.append(cid))
    monkeypatch.setattr(conta, "cliente", lambda: cliente)
    r = conta.parar_e_proteger("conta-a")
    assert canceladas == ["pqcompra"] and not conta.automatico and conta.parada
    assert r["posicoes_estado"]["BTCUSDT"]["estado"] == "protegida_pelo_trabalhador"
    cair(fake)
    svc.testnet.vigiar()
    assert len(vendas(fake)) == 1


def test_parar_e_liquidar_exige_frase_e_nao_vende_o_que_e_incerto(svc, fake):
    conta, _ = perdida(svc, fake)
    with pytest.raises(ValueError, match="LIQUIDAR"):
        conta.parar_e_liquidar("conta-a", "sim")
    r = conta.parar_e_liquidar("conta-a", "LIQUIDAR")
    insistir(svc, conta)
    assert r["nao_serao_liquidadas"] == ["BTCUSDT"] and len(vendas(fake)) == 1


def test_parar_e_liquidar_vende_o_que_e_seguro(svc, fake):
    conta = comprada(svc, fake)
    conta.parar_e_liquidar("conta-a", "LIQUIDAR")
    svc.testnet.vigiar()
    assert len(vendas(fake)) == 1 and not conta.carteira().positions


# ---- M6: recuperação obrigatória após restauração ----
def test_restauracao_grava_o_marcador(svc, fake, tmp_path):
    comprada(svc, fake)
    pacote = backup_contas.uma_vez(svc.testnet.pasta.parent, tmp_path / "bkp")
    destino = tmp_path / "restaurado"
    backup_contas.restaurar(pacote, destino)
    assert (destino / "testnet" / MARCADOR).read_text("utf-8").strip()


def test_em_recuperacao_nao_compra_nem_vende_ate_uma_pessoa_concluir(svc, fake):
    conta = comprada(svc, fake)
    marcar_restaurado(conta)
    cair(fake)
    enviadas = len(fake.enviadas)
    svc.testnet.vigiar()
    conta.parada_emergencia("conta-a", liquidar=True)
    svc.testnet.vigiar()
    r = conta.executar(decisao(key="outra"), cotacoes("40000")["BTCUSDT"], utcnow())
    assert len(fake.enviadas) == enviadas and r["resultado"] == "recusada"
    assert conta.estado()["estado_conta"] == "recuperacao"
    assert conta.estado()["posicoes_estado"]["BTCUSDT"]["estado"] == "recuperacao_sem_protecao"
    with pytest.raises(ValueError, match="recuperação"):
        conta.retomar("conta-a")
    assert conta.verificar_recuperacao()["posicoes_sem_protecao"]
    assert conta.concluir_recuperacao("conta-a")["concluida"]
    svc.testnet.vigiar()  # a liquidação pedida durante a recuperação sai agora, uma vez
    assert len(vendas(fake)) == 1 and conta.parada and not conta.carteira().positions


def test_recuperacao_bloqueada_quando_a_copia_nao_tem_a_venda(svc, fake):
    conta = comprada(svc, fake)
    copia, carteira = tabelas(conta), conta.store.get("carteira")
    cair(fake)
    svc.testnet.vigiar()
    restaurar(conta, copia, carteira)
    marcar_restaurado(conta)
    assert conta.verificar_recuperacao()["ok"] is False  # importou a venda e parou: exige olhar
    assert conta.em_recuperacao
    svc.testnet.vigiar()
    assert len(vendas(fake)) == 1
    conta.concluir_recuperacao("conta-a")  # agora confere
    assert not conta.em_recuperacao and not conta.carteira().positions and len(vendas(fake)) == 1


def test_recuperacao_bloqueada_com_chave_de_outra_conta(svc, fake):
    conta = comprada(svc, fake)
    outra = fake  # outra conta da mesma corretora
    conta.store.put("credencial", conta.cofre.cifrar(conta.conta, {"api_key": KB, "api_secret": SB}))
    assert KB in outra.contas
    marcar_restaurado(conta)
    r = conta.verificar_recuperacao()
    assert not r["ok"] and any("identidade" in p or "outra conta" in p for p in r["problemas"])
    with pytest.raises(ValueError, match="bloqueada"):
        conta.concluir_recuperacao("conta-a")


def test_conta_nova_em_pasta_restaurada_nao_fica_presa(svc, fake):
    svc.testnet.pasta.joinpath(MARCADOR).write_text("antiga", "utf-8")
    conta = svc.testnet.de("conta-a")
    conta.conectar(KA, SA, "conta-a")
    assert conta.em_recuperacao is None


def test_rotas_novas_exigem_2fa_onde_ha_risco(api, svc, fake):
    assert api.post("/api/binance-testnet/pausar", headers=h(A, "aal1")).status_code == 200
    assert api.post("/api/binance-testnet/parar-e-proteger", headers=h(A, "aal1")).status_code == 200
    for rota, corpo in (("parar-e-liquidar", {"confirmacao": "LIQUIDAR"}),
                        ("encerrar-sem-reenviar", {"symbol": "BTCUSDT", "confirmacao": "ENCERRAR BTCUSDT"}),
                        ("recuperacao/concluir", None)):
        assert api.post(f"/api/binance-testnet/{rota}", json=corpo, headers=h(A, "aal1")).status_code == 403
    r = api.post("/api/binance-testnet/parar-e-liquidar", json={"confirmacao": "x"}, headers=h(A))
    assert r.status_code == 422
