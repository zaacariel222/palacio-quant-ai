"""Proteção nativa (experimental) somente contra uma corretora FALSA. Nenhuma rede, nenhuma chave."""
import ast
import copy
from dataclasses import asdict
from decimal import Decimal as D
from pathlib import Path

import pytest

from palacio.protecao_nativa import (BLOQUEADA, CANCELANDO, ENCERRADA, ENVIANDO, FINAIS, LIVRE, PROTEGIDA,
                                     VENDENDO, Conflito, Desconhecido, Ordem, Protecao, Recusada, Registro)

SRC = Path(__file__).resolve().parents[1] / "src" / "palacio"


class Diario:
    def __init__(self, registro):
        self.versao, self.dados = 0, asdict(registro)

    def ler(self):
        return self.versao, copy.deepcopy(self.dados)

    def gravar(self, versao, dados):
        if versao != self.versao:
            raise Conflito("diário alterado por outro processo")
        self.versao, self.dados = versao + 1, copy.deepcopy(dados)
        return self.versao


class Corretora:
    """Saldo travado por ordem aberta, unicidade de ID só entre abertas, falhas programáveis."""

    def __init__(self, saldo="1"):
        self.saldo = D(saldo)          # livre + travado do ativo base
        self.preco = D("100")
        self.liquidez = D("1000000")   # quanto o livro absorve
        self.ordens = {}               # cid -> dict (última ordem com o ID)
        self.vendas = []               # (cid, qtd, preço)
        self.enviadas = []             # todo pedido de venda que saiu do nosso lado
        self.falha = {}                # método -> "pedido" (não chegou) | "resposta" (chegou, resposta perdida)
        self.em_voo = []               # pedidos que ainda vão chegar
        self.atraso = {}               # cid -> [respostas velhas devolvidas antes da atual]

    def travado(self):
        return sum((o["qtd"] - o["exec"] for o in self.ordens.values() if o["status"] not in FINAIS), D(0))

    def _ver(self, cid):
        o = self.ordens[cid]
        return Ordem(o["status"], o["exec"])

    def _executar(self, cid, preco, qtd):
        o = self.ordens[cid]
        q = min(qtd, o["qtd"] - o["exec"])
        if q > 0:
            o["exec"] += q
            self.saldo -= q
            self.liquidez -= q
            self.vendas.append((cid, q, preco))
        o["status"] = "FILLED" if o["exec"] == o["qtd"] else "PARTIALLY_FILLED" if o["exec"] else "NEW"

    def _criar(self, cid, qtd, stop, limite):
        if cid in self.ordens and self.ordens[cid]["status"] not in FINAIS:
            raise Desconhecido("Duplicate order sent")
        if qtd > self.saldo - self.travado():
            raise Recusada("saldo insuficiente")
        if stop is not None and stop >= self.preco:
            raise Recusada("Order would trigger immediately")
        self.ordens[cid] = {"qtd": qtd, "exec": D(0), "status": "NEW", "stop": stop, "limite": limite,
                            "disparada": stop is None}
        if stop is None:
            self._mercado(cid)

    def _mercado(self, cid):
        self._executar(cid, self.preco, self.liquidez)
        if self.ordens[cid]["status"] != "FILLED":
            self.ordens[cid]["status"] = "EXPIRED"  # INSUFFICIENT_LIQUIDITY

    def mover(self, preco, liquidez="1000000"):
        """O mercado anda sem que o nosso processo precise estar vivo."""
        self.preco, self.liquidez = D(preco), D(liquidez)
        for cid, o in list(self.ordens.items()):
            if o["status"] in FINAIS or (not o["disparada"] and self.preco > o["stop"]):
                continue
            o["disparada"] = True
            if o["limite"] is None:
                self._mercado(cid)
            elif self.preco >= o["limite"]:
                self._executar(cid, self.preco, self.liquidez)

    def _talvez_perder(self, metodo, pedido):
        modo = self.falha.pop(metodo, None)
        if modo == "pedido":
            self.em_voo.append(pedido)
            raise Desconhecido("timeout")
        resultado = pedido()
        if modo == "resposta":
            raise Desconhecido("timeout")
        return resultado

    def entregar(self):
        for pedido in self.em_voo:
            pedido()
        self.em_voo.clear()

    def enviar(self, cid, qtd, stop, limite):
        self.enviadas.append(cid)

        def pedido():
            self._criar(cid, qtd, stop, limite)
            return self._ver(cid)
        return self._talvez_perder("enviar", pedido)

    def cancelar(self, cid):
        def pedido():
            if cid not in self.ordens or self.ordens[cid]["status"] in FINAIS:
                raise Recusada("Unknown order sent")
            self.ordens[cid]["status"] = "CANCELED"
            return self._ver(cid)
        return self._talvez_perder("cancelar", pedido)

    def consultar(self, cid):
        if self.atraso.get(cid):
            return self.atraso[cid].pop(0)
        return self._ver(cid) if cid in self.ordens else None


def montar(qtd="1"):
    c, d = Corretora(qtd), Diario(Registro("btc1", D(qtd)))
    return c, d, Protecao(c, d)


def total(c):
    return sum((q for _, q, _ in c.vendas), D(0))


# ---- caminho normal e exclusão entre os dois vendedores ----
@pytest.mark.parametrize("limite", [None, D("89")])
def test_vps_cai_com_posicao_aberta_e_a_corretora_vende(limite):
    c, d, p = montar()
    assert p.proteger(D("90"), limite) == PROTEGIDA
    assert c.travado() == 1
    del p                       # VPS fora do ar
    c.mover("89.5")
    novo = Protecao(c, d)       # reinício
    assert novo.reconciliar() == ENCERRADA
    assert novo.vender_local() == ENCERRADA
    assert novo.proteger(D("80")) == ENCERRADA
    assert total(c) == 1 and len(c.enviadas) == 1


def test_venda_local_cancela_confirma_e_so_entao_vende():
    c, _, p = montar()
    p.proteger(D("90"))
    assert p.vender_local() == ENCERRADA
    assert c.ordens["pn-btc1-1"]["status"] == "CANCELED" and total(c) == 1
    c.mover("50")
    assert total(c) == 1


@pytest.mark.parametrize("modo", ["pedido", "resposta"])
def test_cancelamento_sem_resposta_nao_libera_venda_local_no_mesmo_passo(modo):
    c, _, p = montar()
    p.proteger(D("90"))
    c.falha["cancelar"] = modo
    estado = p.vender_local()
    if modo == "pedido":        # o stop continua vivo: nada foi vendido nem enviado
        assert estado == CANCELANDO and total(c) == 0 and c.enviadas == ["pn-btc1-1"]
        assert p.reconciliar() == CANCELANDO
        assert p.vender_local() == ENCERRADA   # repetir o cancelamento é seguro
    else:                       # cancelou; a consulta ao motor confirma e só então vende
        assert estado == ENCERRADA
    assert total(c) == 1


def test_cancelamento_perdido_e_consulta_atrasada_mostrando_aberta():
    c, _, p = montar()
    p.proteger(D("90"))
    c.falha["cancelar"] = "resposta"
    c.atraso["pn-btc1-1"] = [Ordem("NEW")]
    assert p.vender_local() == CANCELANDO and len(c.enviadas) == 1
    assert p.reconciliar() == LIVRE
    assert p.vender_local() == ENCERRADA and total(c) == 1


def test_stop_executa_antes_do_cancelamento():
    c, _, p = montar()
    p.proteger(D("90"))
    c.mover("85")
    assert p.vender_local() == ENCERRADA
    assert total(c) == 1 and len(c.enviadas) == 1


# ---- respostas perdidas e consultas atrasadas ----
def test_stop_com_resposta_perdida_e_achado_por_consulta_sem_reenvio():
    c, _, p = montar()
    c.falha["enviar"] = "resposta"
    assert p.proteger(D("90")) == ENVIANDO
    c.atraso["pn-btc1-1"] = [None, None]
    assert p.reconciliar() == ENVIANDO
    assert p.vender_local() == ENVIANDO and p.proteger(D("95")) == ENVIANDO
    assert p.reconciliar() == ENVIANDO
    assert p.reconciliar() == PROTEGIDA
    assert c.enviadas == ["pn-btc1-1"]


def test_stop_que_nao_chegou_bloqueia_e_pode_chegar_depois():
    c, _, p = montar()
    c.falha["enviar"] = "pedido"
    p.proteger(D("90"))
    for _ in range(5):
        assert p.reconciliar() == ENVIANDO
        assert p.vender_local() == ENVIANDO
    assert c.enviadas == ["pn-btc1-1"] and "não mostra" in p.r.alerta
    c.entregar()
    assert p.reconciliar() == PROTEGIDA


@pytest.mark.parametrize("modo", ["pedido", "resposta"])
def test_venda_local_sem_resposta_nunca_e_reenviada(modo):
    c, d, p = montar()
    p.proteger(D("90"))
    c.falha["enviar"] = modo
    assert p.vender_local() == VENDENDO
    p = Protecao(c, d)
    c.atraso["pn-btc1-2"] = [None]
    assert p.vender_local() == VENDENDO and p.proteger(D("80")) == VENDENDO
    assert p.reconciliar() == VENDENDO
    c.entregar()
    assert p.reconciliar() == ENCERRADA
    assert total(c) == 1 and c.enviadas == ["pn-btc1-1", "pn-btc1-2"]


def test_queda_entre_gravar_a_intencao_e_enviar_bloqueia():
    c, d, p = montar()

    def cai(*a):
        raise SystemExit("VPS caiu")
    c.enviar = cai
    with pytest.raises(SystemExit):
        p.proteger(D("90"))
    del c.enviar
    novo = Protecao(c, d)
    assert novo.reconciliar() == ENVIANDO and novo.vender_local() == ENVIANDO
    assert c.enviadas == []


def test_consulta_atrasada_nao_diminui_o_executado_nem_desfaz_o_final():
    c, _, p = montar()
    p.proteger(D("90"), D("89"))
    c.mover("89.5", liquidez="0.4")
    p.reconciliar()
    c.atraso["pn-btc1-1"] = [Ordem("NEW")]
    p.reconciliar()
    assert p.r.parcial == D("0.4") and p.r.restante == D("0.6")


# ---- execução parcial, substituição, liquidez, slippage ----
def test_execucao_parcial_vende_localmente_so_o_resto():
    c, _, p = montar()
    p.proteger(D("90"), D("89"))
    c.mover("89.5", liquidez="0.4")
    assert p.reconciliar() == PROTEGIDA
    c.liquidez = D("10")
    assert p.vender_local() == ENCERRADA
    assert [q for _, q, _ in c.vendas] == [D("0.4"), D("0.6")]


def test_substituicao_nunca_deixa_dois_stops_e_protege_so_o_resto():
    c, _, p = montar()
    p.proteger(D("90"), D("89"))
    c.mover("89.5", liquidez="0.25")
    c.mover("100", liquidez="0")
    assert p.proteger(D("95"), D("94")) == PROTEGIDA
    assert c.travado() == D("0.75") and c.ordens["pn-btc1-1"]["status"] == "CANCELED"


def test_substituicao_com_cancelamento_perdido_mantem_o_stop_antigo():
    c, _, p = montar()
    p.proteger(D("90"))
    c.falha["cancelar"] = "pedido"
    assert p.proteger(D("95")) == CANCELANDO
    assert c.ordens["pn-btc1-1"]["status"] == "NEW" and c.enviadas == ["pn-btc1-1"]


def test_substituicao_recusada_deixa_sem_protecao_e_avisa():
    c, _, p = montar()
    p.proteger(D("90"))
    assert p.proteger(D("101")) == LIVRE        # janela sem proteção: o chamador precisa agir
    assert "trigger immediately" in p.r.alerta and c.travado() == 0
    assert p.vender_local() == ENCERRADA


def test_stop_limit_sem_liquidez_nao_executa_e_o_local_assume():
    c, d, p = montar()
    p.proteger(D("90"), D("89"))
    c.mover("70")                               # preço salta abaixo do limite
    assert total(c) == 0
    p = Protecao(c, d)
    assert p.reconciliar(preco=c.preco) == PROTEGIDA and "stop atingido" in p.r.alerta
    assert p.vender_local() == ENCERRADA
    assert c.vendas == [("pn-btc1-2", D("1"), D("70"))]


def test_stop_market_sofre_slippage():
    c, _, p = montar()
    p.proteger(D("90"))
    c.mover("60")
    assert p.reconciliar() == ENCERRADA and c.vendas[0][2] == D("60")


def test_stop_market_com_livro_raso_expira_com_resto_sem_protecao():
    c, _, p = montar()
    p.proteger(D("90"))
    c.mover("60", liquidez="0.3")
    assert p.reconciliar() == LIVRE
    assert p.r.vendido == D("0.3") and "EXPIRED" in p.r.alerta


# ---- diário velho, concorrência, Testnet zerada ----
def test_diario_restaurado_de_copia_antiga_nao_reutiliza_id():
    c, d, p = montar()
    c.saldo = D("2")                            # há outro saldo do mesmo ativo: o saldo não protegeria
    copia = copy.deepcopy(d.dados)
    p.proteger(D("90"))
    c.mover("80")
    d.dados = copia
    assert Protecao(c, d).vender_local() == BLOQUEADA
    assert total(c) == 1


def test_dois_processos_so_um_envia():
    c, d, a = montar()
    b = Protecao(c, d)
    original = c.consultar

    def b_entra_no_meio(cid):                   # A já leu o diário; B age antes de A gravar
        c.consultar = original
        b.vender_local()
        return None
    c.consultar = b_entra_no_meio
    with pytest.raises(Conflito):
        a.vender_local()
    assert total(c) == 1 and c.enviadas == ["pn-btc1-1"]


def test_testnet_zerada_nao_recria_nem_vende():
    c, _, p = montar()
    p.proteger(D("90"))
    c.ordens.clear()
    assert p.reconciliar() == PROTEGIDA and "Testnet zerada" in p.r.alerta
    assert p.vender_local() == CANCELANDO
    assert c.enviadas == ["pn-btc1-1"]


def test_executado_maior_que_a_posicao_bloqueia():
    c, _, p = montar()
    p.proteger(D("90"))
    c.atraso["pn-btc1-1"] = [Ordem("FILLED", D("2"))]
    assert p.reconciliar() == BLOQUEADA
    assert p.vender_local() == BLOQUEADA and len(c.enviadas) == 1


def test_consulta_previa_sem_resposta_nao_envia():
    c, _, p = montar()

    def sem_resposta(cid):
        raise Desconhecido("timeout")
    c.consultar = sem_resposta
    assert p.proteger(D("90")) == LIVRE and c.enviadas == [] and "consulta" in p.r.alerta


# ---- isolamento ----
def test_nenhum_modulo_do_sistema_importa_o_pacote():
    fora = [f for f in SRC.rglob("*.py") if "protecao_nativa" not in f.parts]
    assert fora and not [str(f) for f in fora if "protecao_nativa" in f.read_text(encoding="utf-8")]


def test_o_pacote_nao_importa_rede_nem_o_resto_do_sistema():
    nomes = set()
    for f in (SRC / "protecao_nativa").rglob("*.py"):
        for no in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(no, ast.Import):
                nomes.update(a.name for a in no.names)
            elif isinstance(no, ast.ImportFrom):
                assert no.level == 0
                nomes.add(no.module)
    assert nomes <= {"__future__", "dataclasses", "decimal"}
