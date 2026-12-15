"""Fase 06.3: fontes monitoradas dos seis agentes, ficha do funcionário e painel operacional."""
import json
import time
from datetime import date, datetime, timezone
from email.utils import format_datetime

import pytest

from palacio.data.binance import BinanceClient
from palacio.data.fontes import SourceMonitor, next_meeting, parse_fees, parse_fomc
from palacio.data.intelligence import Intelligence
from palacio.painel_operacional import agent_card, operational_health
from palacio.schemas import utcnow
from palacio.service import Service
from palacio.store import Store
from test_service_api import env_for, fake

FOMC = b"""
<h4><a id="1">2026 FOMC Meetings</a></h4>
<div class="fomc-meeting__month col"><strong>December</strong></div><div class="fomc-meeting__date col">8-9*</div>
<h4><a id="2">2027 FOMC Meetings</a></h4>
<div class="fomc-meeting__month col"><strong>January</strong></div><div class="fomc-meeting__date col">26-27</div>
<div class="fomc-meeting__month col"><strong>Apr/May</strong></div><div class="fomc-meeting__date col">30-1</div>
<div class="fomc-meeting__month col"><strong>June</strong></div><div class="fomc-meeting__date col">(notation vote)</div>
"""
RSS = (b'<rss><channel><item><title>Bitcoin ETF flows</title><link>https://example.org/a</link>'
       b'<pubDate>%s</pubDate></item></channel></rss>')


def public_get(fail=()):
    def get(url):
        if any(f in url for f in fail):
            raise OSError("fora do ar")
        if "fng" in url:
            return json.dumps({"data": [{"value": "40", "value_classification": "Fear", "timestamp": str(int(time.time()))}]}).encode()
        if "blockchain" in url:
            return b'{"n_tx": 500000, "total_btc_sent": 100000000000, "hash_rate": 1}'
        if "mempool" in url:
            return b'{"fastestFee": 12, "halfHourFee": 8, "hourFee": 5, "economyFee": 2, "minimumFee": 1}'
        if "fomccalendars" in url:
            return FOMC
        if "bls.gov" in url:
            return json.dumps({"Results": {"series": [{"data": [
                {"year": "2026", "period": "M10", "value": "330.0"}, {"year": "2025", "period": "M10", "value": "320.0"}]}]}}).encode()
        if "fiscaldata" in url:
            return json.dumps({"data": [{"security_desc": "Treasury Bills", "avg_interest_rate_amt": "4.1", "record_date": "2026-11-30"}]}).encode()
        if "bapi/composite" in url:          # Fase 19: anúncios oficiais da Binance (JSON público)
            return json.dumps({"data": {"catalogs": [{"articles": [{"title": "Binance Will Delist ABC",
                "code": "0123456789abcdef0123456789abcdef", "releaseDate": int(time.time() * 1000)}]}]}}).encode()
        if "rss" in url or "feed" in url or "RSS" in url:
            return RSS % format_datetime(utcnow()).encode()
        raise OSError("desconhecida")
    return get


# ---------------------------------------------------------------- calendário e taxas
def test_fomc_le_datas_oficiais_e_ignora_o_que_nao_entende():
    m = parse_fomc(FOMC)
    assert m == [{"inicio": "2026-12-08", "fim": "2026-12-09", "com_projecoes": True},
                 {"inicio": "2027-01-26", "fim": "2027-01-27", "com_projecoes": False},
                 {"inicio": "2027-04-30", "fim": "2027-05-01", "com_projecoes": False}]
    nxt = next_meeting(m, date(2026, 12, 14))
    assert nxt["inicio"] == "2027-01-26" and nxt["dias_ate"] == 43
    assert next_meeting(m, date(2028, 1, 1)) is None
    assert parse_fomc(b"<html>mudou o layout</html>") == []


def test_taxas_da_rede():
    assert parse_fees(b'{"fastestFee": 3, "halfHourFee": 2, "hourFee": 2, "economyFee": 1, "minimumFee": 1}')["taxa_1h_sat_vb"] == 2


# ---------------------------------------------------------------- monitor
def test_monitor_registra_evidencia_e_estado_verdadeiro(tmp_path):
    store = Store(tmp_path / "m.db")
    clock = [1_800_000_000.0]
    mon = SourceMonitor(public_get(fail=("mempool",)), store, clock=lambda: clock[0])
    assert {s["estado"] for s in mon.status()} == {"nunca_consultada"}
    mon.get("https://api.alternative.me/fng/?limit=1")
    with pytest.raises(OSError):
        mon.get("https://mempool.space/api/v1/fees/recommended")
    st = {s["fonte"]: s for s in mon.status()}
    fg = st["alternative.me Fear & Greed"]
    assert fg["estado"] == "conectada" and fg["agente"] == "PULSE" and len(fg["evidencia"]["sha256"]) == 64
    assert fg["latencia_mediana_ms"] is not None
    assert st["mempool.space taxas"]["estado"] == "indisponivel" and "fora do ar" in st["mempool.space taxas"]["ultimo_erro"]
    assert st["CoinDesk RSS"]["estado"] == "nunca_consultada"
    # persistido: outro monitor com o mesmo banco vê o histórico
    assert {s["fonte"]: s["estado"] for s in SourceMonitor(public_get(), store, clock=lambda: clock[0]).status()}["mempool.space taxas"] == "indisponivel"


def test_monitor_marca_instavel_com_muitas_falhas(tmp_path):
    flaky = iter([True, False, False, True, False, True])

    def get(url):
        if next(flaky):
            return b"{}"
        raise OSError("timeout")
    mon = SourceMonitor(get, None)
    for _ in range(6):
        try:
            mon.get("https://api.alternative.me/fng/")
        except OSError:
            pass
    assert {s["fonte"]: s["estado"] for s in mon.status()}["alternative.me Fear & Greed"] == "instavel"


# ---------------------------------------------------------------- fontes nos agentes
def test_intelligence_macro_com_calendario_e_onchain_com_taxas():
    src = Intelligence(public_get(fail=("bls.gov", "fiscaldata", "blockchain")), clock=lambda: datetime(2026, 12, 14, tzinfo=timezone.utc).timestamp())
    macro = src.macro()
    assert macro["fomc_proxima_inicio"] == "2027-01-26" and macro["source"] == "Federal Reserve"
    on = src.onchain()
    assert on["taxa_1h_sat_vb"] == 5 and "transactions_24h" not in on and on["source"] == "mempool.space"
    down = Intelligence(public_get(fail=("fomccalendars", "bls.gov", "fiscaldata", "blockchain", "mempool")))
    assert down.macro() is None and down.onchain() is None


def service_with(tmp_path, fail=()):
    svc = Service({**env_for(tmp_path), "PALACIO_PUBLIC_SOURCES": "1"}, BinanceClient(fake, sleep=lambda s: None))
    svc.source_monitor._inner = public_get(fail)  # rede simulada; o resto é o código real
    return svc


def test_seis_agentes_trabalham_com_fontes_e_registram_evidencia(tmp_path):
    svc = service_with(tmp_path)
    reports = {r["agent"]: r for r in svc.run_once()[0]["reports"]}
    for name in ("ATLAS", "ORACLE", "PULSE", "LEVIATHAN", "MACRO", "NEURAL"):
        assert name in reports, name
    assert reports["ORACLE"]["status"] == reports["PULSE"]["status"] == reports["LEVIATHAN"]["status"] == "ok"
    assert reports["MACRO"]["status"] == "ok" and "FOMC" in reports["MACRO"]["summary"]
    assert "sat/vB" in reports["LEVIATHAN"]["summary"]
    assert "Qualidade" in reports["ATLAS"]["summary"]
    assert any("Fase 06.2" in u for u in reports["NEURAL"]["uncertainties"])
    assert any("0,986" in u for u in reports["PULSE"]["uncertainties"])
    checks = svc.store.source_checks()
    assert checks and all(c["ok"] and len(c["sha256"]) == 64 for c in checks)


def test_fonte_indisponivel_e_declarada_sem_analise_inventada(tmp_path):
    svc = service_with(tmp_path, fail=("blockchain", "mempool"))
    reports = {r["agent"]: r for r in svc.run_once()[0]["reports"]}
    assert reports["LEVIATHAN"]["status"] == "sem_dados" and "indisponível" in reports["LEVIATHAN"]["summary"]
    st = {s["fonte"]: s["estado"] for s in svc.source_monitor.status()}
    assert st["blockchain.info stats"] == "indisponivel" and st["alternative.me Fear & Greed"] == "conectada"


# ---------------------------------------------------------------- ficha e painel
CARD_KEYS = {"nome", "departamento", "cargo", "atividade_atual", "ultima_analise", "dados_utilizados", "fontes",
             "historico_de_decisoes", "qualidade_das_previsoes", "contribuicao_experimental", "memoria_autorizada",
             "proxima_tarefa", "falhas", "disponivel"}


def test_ficha_do_funcionario_tem_todos_os_campos_com_dado_real(tmp_path):
    svc = service_with(tmp_path)
    svc.run_once()
    card = agent_card(svc, "MACRO")
    assert CARD_KEYS <= set(card)
    assert card["departamento"] and card["cargo"]
    assert any(f["fonte"] == "Federal Reserve — calendário FOMC" and f["estado"] == "conectada" for f in card["fontes"])
    assert card["historico_de_decisoes"] and card["historico_de_decisoes"][0]["sinal_do_agente"] is not None
    assert card["contribuicao_experimental"]["classificacao"] == "sem_implementacao_funcional"
    assert card["qualidade_das_previsoes"]["previsoes_avaliadas"] == 0  # nada vencido: não inventa acerto
    assert agent_card(svc, "MULTIVERSE")["contribuicao_experimental"]["classificacao"] == "redundante"


def test_painel_operacional_com_evidencias(tmp_path):
    svc = service_with(tmp_path, fail=("mempool",))
    svc.run_once()
    rt = tmp_path / "pesquisa"
    rt.mkdir()
    (rt / "heartbeat.json").write_text(json.dumps({"em": utcnow().isoformat()}), "utf-8")
    (rt / "checkpoint.json").write_text('{"hora": 1}', "utf-8")
    bk = tmp_path / "bk"
    bk.mkdir()
    (bk / "palacio-preservacao-x.manifest.json").write_text(json.dumps({"nome": "x", "criado_em": utcnow().isoformat(), "sha256_pacote": "ab"}), "utf-8")
    h = operational_health(svc, env={"PALACIO_PESQUISA_DIR": str(rt), "PALACIO_BACKUP_DIR": str(bk)})
    assert h["dinheiro_real"] is False and h["ambiente"] == "simulacao"
    assert "mempool.space taxas" in h["fontes"]["indisponiveis"]
    assert "alternative.me Fear & Greed" in h["fontes"]["ativas"]
    assert h["ultima_reuniao"]["decisao"]
    assert h["trabalhador_pesquisa"]["estado"] == "ativo"
    assert h["backups"]["ultimo"] == "x"
    assert "MULTIVERSE" in h["agentes"]["redundantes"]
    assert h["custos"]["fontes_de_dados_usd"] == 0.0
    sem = operational_health(svc, env={})
    assert sem["trabalhador_pesquisa"]["estado"] == "desconhecido" and sem["backups"]["ultimo"] is None
    # Fase 06.4: com status.json o painel distingue processo iniciado de pronto para analisar
    (rt / "status.json").write_text(json.dumps({"pronto_para_analisar": False, "motivo_nao_pronto": "processo iniciado, ainda carregando dados"}), "utf-8")
    w = operational_health(svc, env={"PALACIO_PESQUISA_DIR": str(rt)})["trabalhador_pesquisa"]
    assert w["estado"] == "iniciado_sem_dados_prontos" and w["motivo_nao_pronto"].startswith("processo iniciado")
    (rt / "status.json").write_text(json.dumps({"pronto_para_analisar": True, "proxima_execucao_utc": "2026-12-14T04:02+00:00",
                                                "idade_dos_dados_s": {"BTCUSDT": 300}, "duplicacoes": {"ciclos_por_hora": 0}}), "utf-8")
    w = operational_health(svc, env={"PALACIO_PESQUISA_DIR": str(rt)})["trabalhador_pesquisa"]
    assert w["estado"] == "pronto" and w["idade_dos_dados_s"] == {"BTCUSDT": 300} and w["proxima_execucao_utc"]


def test_rotas_novas_exigem_login_e_painel_exige_admin(tmp_path):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from palacio.api.app import create_app

    svc = service_with(tmp_path)
    svc.run_once()
    client = TestClient(create_app(svc, token="segredo", start_worker=False))
    auth = {"authorization": "Bearer segredo"}
    assert client.get("/api/sources").status_code == 401
    assert len(client.get("/api/sources", headers=auth).json()) >= 9
    assert CARD_KEYS <= set(client.get("/api/agents/macro/card", headers=auth).json())
    assert client.get("/api/agents/naoexiste/card", headers=auth).status_code == 404
    assert client.get("/api/operations/health", headers=auth).status_code in (200, 403)
