"""24-S Missão 6: o modo sombra em laboratório — bloqueio financeiro, custos, recuperação, parada automática, congelamento e relatórios."""
import json
import socket
import sys
from datetime import timedelta

import pytest

from palacio.homologacao import cenarios as C
from palacio.sombra import bloqueio as B
from palacio.sombra.livro import CustosSombra, Livro, Referencia
from palacio.sombra.motor import DadosReservados, Diario, MotorSombra, ParadaAutomatica
from palacio.sombra.recursos import LimitesSombra, Monitor
from palacio.sombra.relatorio import escrever, relatorio

H = 3_600_000
SERIE = C.velas(420, fim_ms=int(C.AGORA.timestamp() * 1000))          # termina em 17/12 (laboratório recusa reserva: ver teste próprio)
ANTES = SERIE[:-40]


def janela(i):
    return ANTES[max(0, i - 150):i]


@pytest.fixture(autouse=True)
def carga_do_hospedeiro_fixa(monkeypatch):
    """A proteção por carga lê a máquina real; no CI ela passa do limite e derruba testes que não são sobre ela. O limite não muda."""
    monkeypatch.setattr("os.getloadavg", lambda: (0.0, 0.0, 0.0), raising=False)


def test_parada_por_carga_do_hospedeiro(tmp_path, monkeypatch):
    monkeypatch.setattr("os.getloadavg", lambda: (2.5, 0.0, 0.0), raising=False)
    mon = Monitor(tmp_path)
    assert "carga do hospedeiro" in mon.avaliar(mon.amostrar(), 0.0, False)


@pytest.fixture(autouse=True)
def rede_restaurada():
    """A sombra roda em processo PRÓPRIO (sem módulos de corretora carregados). Na suíte completa, outros testes já importaram `palacio.exchange`:
    para simular o processo limpo, tira esses módulos de sys.modules durante o teste e restaura depois."""
    guardados = {n: m for n, m in sys.modules.items() if n.startswith(B.PREFIXOS_MODULOS_PROIBIDOS)}
    for n in guardados:
        del sys.modules[n]
    yield
    sys.meta_path[:] = [f for f in sys.meta_path if not isinstance(f, B._Finder)]
    for n in [n for n in sys.modules if n.startswith(B.PREFIXOS_MODULOS_PROIBIDOS)]:
        del sys.modules[n]
    sys.modules.update(guardados)


# ---------------------------------------------------------------- bloqueio financeiro
def test_ambiente_com_credencial_de_corretora_impede_a_partida(tmp_path, monkeypatch):
    monkeypatch.setenv("BINANCE_TESTNET_API_KEY", "x")
    with pytest.raises(B.ReguaViolada):
        MotorSombra(tmp_path, ("BTCUSDT",))
    assert not (tmp_path / "decisoes.jsonl").exists()


def test_chave_de_ia_paga_tambem_impede(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    with pytest.raises(B.ReguaViolada):
        MotorSombra(tmp_path, ("BTCUSDT",))


def test_rede_externa_e_dns_externo_sao_recusados_e_registrados():
    b = B.Bloqueio()
    b.ativar()
    try:
        with pytest.raises(PermissionError):
            socket.create_connection(("8.8.8.8", 53), timeout=1)
        with pytest.raises(PermissionError):
            socket.getaddrinfo("api.binance.com", 443)
        with pytest.raises(PermissionError):
            socket.socket().connect_ex(("1.1.1.1", 443))
    finally:
        b.desativar()
    assert {"8.8.8.8", "api.binance.com", "1.1.1.1"} <= set(b.tentativas_bloqueadas)


def test_loopback_continua_permitido():
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    b = B.Bloqueio()
    b.ativar()
    try:
        c = socket.create_connection(srv.getsockname(), timeout=2)
        c.close()
    finally:
        b.desativar()
        srv.close()
    assert b.tentativas_bloqueadas == []


def test_importar_modulo_de_corretora_e_proibido():
    b = B.Bloqueio()
    b.ativar()
    try:
        for nome in ("palacio.exchange.testnet", "palacio.contas", "palacio.telegram_bot"):
            sys.modules.pop(nome, None)
            with pytest.raises(ImportError):
                __import__(nome)
    finally:
        b.desativar()


def test_ciclos_nao_carregam_modulo_de_corretora(tmp_path):
    m = MotorSombra(tmp_path, ("BTCUSDT",))
    try:
        m.ciclo("BTCUSDT", janela(160))
    finally:
        m.fechar()
    assert not [x for x in sys.modules if x.startswith(("palacio.exchange", "palacio.contas"))]


# ---------------------------------------------------------------- livro e custos
def test_custo_por_lado_e_015_pct_e_execucao_na_abertura_seguinte():
    c = CustosSombra()
    assert c.lado_pct == pytest.approx(0.15)
    lv = Livro("t", 1000.0, c)
    lv.pedir("X", "BUY", None, "m", 1)
    f = lv.executar_pendentes({"X": 100.0}, 0)[0]
    assert f["status"] == "executada" and f["preco"] == pytest.approx(100 * (1 + 0.0002 + 0.0003))
    assert f["taxa"] == pytest.approx(f["quantidade"] * f["preco"] * 0.001)
    assert lv.caixa == pytest.approx(0, abs=1e-6) and lv.caixa >= -1e-9                       # sem alavancagem
    lv.pedir("X", "SELL", None, "m", 2)
    lv.executar_pendentes({"X": 100.0}, 1)
    assert lv.patrimonio({}) == pytest.approx(1000 * (1 - 0.0015) ** 2, rel=2e-4) and not lv.posicoes     # ida e volta ≈ −0,30%


def test_nao_vende_o_que_nao_tem_nem_compra_sem_caixa():
    lv = Livro("t", 100.0, CustosSombra())
    lv.pedir("X", "SELL", 5.0, "m", 1)
    assert lv.executar_pendentes({"X": 10.0}, 0)[0]["status"] == "recusada"
    lv.pedir("X", "BUY", 1000.0, "m", 2)                                                      # pede muito além do caixa
    f = lv.executar_pendentes({"X": 10.0}, 0)[0]
    assert f["status"] == "executada" and lv.caixa >= -1e-9


def test_comprar_manter_divide_o_caixa_entre_os_ativos():
    r = Referencia("comprar_manter", 1000.0, CustosSombra(), ("A", "B"))
    r.decidir("A", [1.0], 1)
    r.livro.executar_pendentes({"A": 10.0, "B": 20.0}, 0)
    v = {s: q * p for (s, q), p in zip(r.livro.posicoes.items(), (10.0, 20.0))}
    assert v["A"] == pytest.approx(v["B"], rel=1e-6)


# ---------------------------------------------------------------- diário encadeado
def test_diario_detecta_edicao_e_remocao(tmp_path):
    d = Diario(tmp_path / "d.jsonl")
    for i in range(5):
        d.escrever({"ciclo": i, "x": i})
    assert Diario.verificar(tmp_path / "d.jsonl")
    linhas = (tmp_path / "d.jsonl").read_text(encoding="utf-8").splitlines()
    (tmp_path / "e.jsonl").write_text("\n".join(linhas).replace('"x": 2', '"x": 9') + "\n", encoding="utf-8")
    (tmp_path / "r.jsonl").write_text("\n".join(linhas[:2] + linhas[3:]) + "\n", encoding="utf-8")
    assert not Diario.verificar(tmp_path / "e.jsonl") and not Diario.verificar(tmp_path / "r.jsonl")


# ---------------------------------------------------------------- motor
def _rodar(m, a, b):
    for i in range(a, b):
        m.ciclo("BTCUSDT", janela(i))


def test_laboratorio_registra_tudo_e_gera_relatorio(tmp_path):
    m = MotorSombra(tmp_path, ("BTCUSDT",))
    try:
        _rodar(m, 160, 168)
    finally:
        m.fechar()
    dec = Diario.ler(tmp_path / "decisoes.jsonl")
    assert [d["ciclo"] for d in dec] == list(range(1, 9)) and all(d["params_hash"] == m.params_hash for d in dec)
    assert len(dec[0]["agentes"]) >= 20                                                       # auditoria de cada agente em cada ciclo
    r = relatorio(tmp_path)
    assert r["ciclos"] == 8 and all(r["integridade"].values()) and set(r["patrimonio_final"]) == {"sombra", "caixa", "comprar_manter", "sma100"}
    assert r["patrimonio_final"]["caixa"] == pytest.approx(500.0)                             # caixa nunca muda
    assert "TREND" in r["agentes"] and escrever(tmp_path).exists()


def test_reinicio_nao_duplica_e_queda_entre_diario_e_checkpoint_e_refeita(tmp_path):
    class Queda(Exception):
        pass

    def gancho(ponto):
        if ponto == "depois_do_diario" and gancho.ativo:
            raise Queda()
    gancho.ativo = False
    m = MotorSombra(tmp_path, ("BTCUSDT",), gancho=gancho)
    _rodar(m, 160, 163)
    gancho.ativo = True
    with pytest.raises(Queda):
        m.ciclo("BTCUSDT", janela(163))                                                       # diário gravado, checkpoint NÃO
    m.fechar()
    assert len(Diario.ler(tmp_path / "decisoes.jsonl")) == 4
    m2 = MotorSombra(tmp_path, ("BTCUSDT",))                                                  # "novo processo"
    assert len(Diario.ler(tmp_path / "decisoes.jsonl")) == 3 and (tmp_path / "orfas.jsonl").exists()
    r = m2.ciclo("BTCUSDT", janela(163))                                                      # o ciclo interrompido é refeito
    assert r["resultado"] in ("processado", "recuperado", "ignorado")
    assert m2.ciclo("BTCUSDT", janela(163))["resultado"] == "ignorado"                        # reenvio: nada se repete
    m2.fechar()
    ciclos = [d["ciclo"] for d in Diario.ler(tmp_path / "decisoes.jsonl")]
    assert ciclos == sorted(set(ciclos)) and Diario.verificar(tmp_path / "decisoes.jsonl")


def test_parametros_congelados_nao_mudam_depois_de_iniciar(tmp_path):
    m = MotorSombra(tmp_path, ("BTCUSDT",))
    _rodar(m, 160, 161)
    m.fechar()
    with pytest.raises(B.ReguaViolada):
        MotorSombra(tmp_path, ("BTCUSDT",), capital=9999.0)                                   # outro capital = outro hash


def test_modo_laboratorio_recusa_periodo_reservado(tmp_path):
    m = MotorSombra(tmp_path, ("BTCUSDT",))
    try:
        with pytest.raises(DadosReservados):
            m.ciclo("BTCUSDT", SERIE[-150:])                                                  # termina em 17/12/2026
    finally:
        m.fechar()
    assert m.estado["contadores"]["recusados_reserva"] == 1


def test_parada_automatica_por_memoria_cria_arquivo_e_impede_novos_ciclos(tmp_path):
    m = MotorSombra(tmp_path, ("BTCUSDT",), limites=LimitesSombra(memoria_mb=1.0))
    try:
        with pytest.raises(ParadaAutomatica):
            m.ciclo("BTCUSDT", janela(160))
        assert (tmp_path / "PARAR").exists() and m.ciclo("BTCUSDT", janela(161))["resultado"] == "parado"
    finally:
        m.fechar()
    assert "parada_automatica" in [e["evento"] for e in Diario.ler(tmp_path / "eventos.jsonl")]


def test_parada_automatica_por_armazenamento_e_ciclos_lentos(tmp_path):
    m = MotorSombra(tmp_path / "a", ("BTCUSDT",), limites=LimitesSombra(armazenamento_mb=0.001))
    try:
        with pytest.raises(ParadaAutomatica) as e:
            m.ciclo("BTCUSDT", janela(160))
        assert "armazenamento" in str(e.value)
    finally:
        m.fechar()
    m = MotorSombra(tmp_path / "b", ("BTCUSDT",), limites=LimitesSombra(ciclo_lento_s=0.0, ciclos_lentos_seguidos=2))
    try:
        m.ciclo("BTCUSDT", janela(160))
        with pytest.raises(ParadaAutomatica) as e:
            m.ciclo("BTCUSDT", janela(161))
        assert "ciclos seguidos" in str(e.value)
    finally:
        m.fechar()


def test_dados_ruins_nao_geram_ordem_e_ficam_registrados(tmp_path):
    ruim = list(janela(160))
    ruim[80] = type(ruim[80])(open_time=ruim[80].open_time, open=float("nan"), high=1.0, low=1.0, close=float("nan"), volume=1.0)
    m = MotorSombra(tmp_path, ("BTCUSDT",))
    try:
        m.ciclo("BTCUSDT", ruim)
    finally:
        m.fechar()
    d = Diario.ler(tmp_path / "decisoes.jsonl")[0]
    assert d["ordem_sombra"] is None and (d["problemas_de_dados"] or d["resultado"] != "processado")


def test_contexto_leva_cotacao_de_todo_ativo_conhecido_e_sobrevive_a_reinicio(tmp_path):
    """Achado da réplica real: 627 de 2.666 ciclos abortaram com 'falta cotação de posição aberta' porque o contexto só levava o ativo do ciclo."""
    m = MotorSombra(tmp_path, ("BTCUSDT", "ETHUSDT"))
    try:
        m.ciclo("BTCUSDT", janela(160))
        m.ciclo("ETHUSDT", janela(161))
        ctx = m._contexto("BTCUSDT", janela(162), m._agora())
        assert set(ctx.quotes) == {"BTCUSDT", "ETHUSDT"}
        assert float(ctx.quotes["BTCUSDT"].price) == pytest.approx(janela(162)[-1].close, rel=1e-6)
        assert float(ctx.quotes["ETHUSDT"].price) == pytest.approx(janela(161)[-1].close, rel=1e-6)    # último fechamento processado
    finally:
        m.fechar()
    m2 = MotorSombra(tmp_path, ("BTCUSDT", "ETHUSDT"))
    try:
        assert set(m2._contexto("BTCUSDT", janela(163), m2._agora()).quotes) == {"BTCUSDT", "ETHUSDT"}
    finally:
        m2.fechar()
