"""Trabalhador travado e autorrecuperação experimental: relógios falsos e sondas injetadas, sem rede."""
from datetime import timedelta
from decimal import Decimal as D

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("cryptography")

from palacio.autonomo.incidentes import MemoriaIncidentes  # noqa: E402
from palacio.autonomo.operacional import Recuperador, ligar  # noqa: E402
from palacio.incidentes import resumo_incidentes  # noqa: E402
from palacio.vigia_trabalhador import PRAZOS, Vigia, escalar_no_servico  # noqa: E402
from test_fase10_testnet import fake, svc  # noqa: E402,F401


class Relogio:
    def __init__(self):
        self.t = 1_000_000.0

    def __call__(self):
        return self.t


def vigia(mem, relogio, avisos):
    return Vigia(mem, avisos.append, "v", clock=relogio, monotonico=relogio)


def parado(relogio, nome="vigilancia"):
    return {"ciclo": relogio.t, "vigilancia": relogio.t, nome: relogio.t - PRAZOS[nome] - 1}


@pytest.mark.parametrize("nome", ["ciclo", "vigilancia"])
def test_detecta_cada_thread_parada_e_nao_reinicia_quem_trabalha(tmp_path, nome):
    r, avisos = Relogio(), []
    v = vigia(MemoriaIncidentes(tmp_path / "i.db", r), r, avisos)
    assert v.passo({"ciclo": r.t - 100, "vigilancia": r.t - 100}) == "ok"
    assert v.passo(parado(r, nome)) == "reiniciar" and not avisos


def test_espera_cresce_o_limite_interrompe_o_ciclo_e_escala_uma_vez(tmp_path):
    r, avisos, caminho = Relogio(), [], tmp_path / "i.db"
    for n, espera in enumerate((0, 60, 300)):
        v = vigia(MemoriaIncidentes(caminho, r), r, avisos)  # processo novo: o limite vem do registro
        primeiro = v.passo(parado(r))
        assert primeiro == ("reiniciar" if not espera else "aguardar")
        if espera:
            r.t += espera
            assert v.passo(parado(r)) == "reiniciar"
        r.t += 100
    v = vigia(MemoriaIncidentes(caminho, r), r, avisos)
    assert v.passo(parado(r)) == "desistiu"
    r.t += 30
    assert v.passo(parado(r)) == "desistiu" and len(avisos) == 1
    r.t += 7200  # mesmo passada a hora, este processo não volta a reiniciar
    assert v.passo(parado(r)) == "desistiu" and len(avisos) == 2
    resumo = resumo_incidentes(caminho)
    assert resumo["pendentes"] >= 1 and len(resumo["itens"]) == 4


def test_limite_diario(tmp_path):
    r, avisos, caminho = Relogio(), [], tmp_path / "i.db"
    feitos = []
    for _ in range(8):
        feitos.append(vigia(MemoriaIncidentes(caminho, r), r, avisos).passo(parado(r)))
        r.t += 3700
    assert feitos.count("reiniciar") == 6 and feitos[-1] == "desistiu"


def test_voltou_sozinho_nao_reinicia(tmp_path):
    r, caminho = Relogio(), tmp_path / "i.db"
    mem = MemoriaIncidentes(caminho, r)
    vigia(mem, r, []).passo(parado(r))
    v = vigia(mem, r, [])
    assert v.passo(parado(r)) == "aguardar"
    assert v.passo({"ciclo": r.t, "vigilancia": r.t}) == "ok" and v.detectado is None


def test_escalada_bloqueia_compras_e_deixa_aviso(svc):
    import threading
    escalar_no_servico(svc)("Trabalhador sem progresso")
    for t in threading.enumerate():
        if t.name == "escalada":
            t.join(5)
    assert svc.store.get("halt") is True
    assert svc.store.services()["vigia"]["status"] == "error"


def test_conciliar_ao_assumir_para_se_a_carteira_nao_confere(svc, monkeypatch):
    monkeypatch.setattr(svc.broker, "reconcile", lambda: "caixa não confere")
    svc.conciliar_ao_assumir()
    assert svc.store.get("halt") is True


# ---- autorrecuperação experimental: cada tipo de falha ----
def recuperador(svc, tmp_path, **kw):
    r = Relogio()
    kw.setdefault("disco", lambda: 0.1)
    kw.setdefault("memoria_usada", lambda: 0.1)
    rec = Recuperador(svc, MemoriaIncidentes(tmp_path / "r.db", r), "v", clock=r, **kw)
    return rec, r


class Fluxo:
    def __init__(self, symbols=None, interval=None, on_close=None, url="ws://x", saudavel=True):
        self.healthy, self._on_close, self.url = saudavel, on_close, url

    def start(self):
        pass

    def stop(self):
        pass


def por_agente(resultados):
    return {r.diagnostico.causa: r for r in resultados}


def test_fluxo_parado_e_recriado(svc, tmp_path):
    svc.stream = antigo = Fluxo(saudavel=False)
    rec, _ = recuperador(svc, tmp_path)
    r = por_agente(rec.passo())["dependencia_indisponivel:dados_mercado"]
    assert r.resolvido and svc.stream is not antigo


def test_erro_de_api_pede_um_ciclo_sem_repetir_a_cada_minuto(svc, tmp_path):
    svc.errors = {"BTCUSDT": "HTTP 503"}
    rec, relogio = recuperador(svc, tmp_path)
    assert por_agente(rec.passo())["falha_transitoria"].resolvido
    assert svc.store.get("cycle_request")
    relogio.t += 61
    assert rec.passo() == []


def test_banco_fora_e_o_unico_sintoma_e_volta(svc, tmp_path, monkeypatch):
    rec, relogio = recuperador(svc, tmp_path)
    real = svc.store.db.execute
    monkeypatch.setattr(svc.store.db, "execute", lambda *a, **k: (_ for _ in ()).throw(ConnectionError("fora")))
    r, = rec.passo()
    assert not r.resolvido and r.escalonado == "humano"
    monkeypatch.setattr(svc.store.db, "execute", real)
    relogio.t += 2000
    assert all(x.diagnostico.causa != "dependencia_indisponivel:banco" for x in rec.passo())


def test_disco_memoria_e_orcamento_so_viram_incidente_para_uma_pessoa(svc, tmp_path, monkeypatch):
    monkeypatch.setattr(type(svc.gateway), "cost_ceiling", property(lambda g: 0.5), raising=False)
    real = svc.gateway.usage
    monkeypatch.setattr(svc.gateway, "usage", lambda *a, **k: {**real(*a, **k), "cost_usd": 0.6})
    antes = svc.store.get("halt", False)
    rec, _ = recuperador(svc, tmp_path, disco=lambda: 0.97, memoria_usada=lambda: 0.95)
    resultados = rec.passo()
    assert len(resultados) == 3 and not any(r.resolvido for r in resultados)
    assert svc.store.get("halt", False) == antes and svc.gateway.cost_ceiling == 0.5


def test_o_servico_oficial_nao_liga_a_autorrecuperacao_sozinho(svc, tmp_path, monkeypatch):
    assert svc.recuperador is None
    monkeypatch.setenv("PALACIO_INCIDENTES_DB", str(tmp_path / "l.db"))
    ligar(svc)
    assert isinstance(svc.recuperador, Recuperador) and svc.store.get("autorrecuperacao_ativa") is True
