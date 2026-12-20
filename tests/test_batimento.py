"""Batimento externo (infra/monitor/batimento.py): coleta sobre o esquema real do Palácio e destino FALSO local."""
import importlib.util
import json
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from palacio.ai.gateway import Gateway
from palacio.exchange.contas_testnet import ContaTestnet
from palacio.resiliencia.monitor import INVENTARIO
from palacio.risk.limits import load_limits
from palacio.store import Store

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("batimento", ROOT / "infra/monitor/batimento.py")
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)


@contextmanager
def servidor(saude="ok"):
    recebidos = []

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self._responder(json.dumps({"status": saude}).encode())

        def do_POST(self):
            recebidos.append((self.path, self.rfile.read(int(self.headers["content-length"])).decode()))
            self._responder(b"OK")

        def _responder(self, corpo):
            self.send_response(200)
            self.send_header("content-length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)

        def log_message(self, *a):
            pass

    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{s.server_address[1]}", recebidos
    finally:
        s.shutdown()
        s.server_close()


@pytest.fixture
def mundo(tmp_path):
    """Sistema saudável gravado pelo Store real."""
    store = Store(tmp_path / "palacio.db")
    Gateway(ROOT / "config/models.yaml", store)                    # cria ai_calls
    agora = datetime.now(timezone.utc)
    for nome in ("worker", "monitor", "api"):
        store.beat(nome)
    store.log("meeting", {"tipo_wait": "normal"})
    for a in INVENTARIO:
        store.save_agent(a, {"status": "waiting_event" if a in B.SOB_DEMANDA else "idle",
                             "last_run_at": agora.isoformat()})
    pasta = tmp_path / "testnet"
    pasta.mkdir()
    conta = ContaTestnet(pasta / "c1.db", "c1", load_limits(ROOT / "config/risk_limits.yaml"), None, None)
    (tmp_path / "estado.json").write_text(json.dumps(
        {"em": agora.isoformat(), "backups": {"banco_idade_h": 3, "contas_idade_h": 3, "limite_h": 26}}))
    yield {"store": store, "conta": conta, "tmp": tmp_path, "agora": agora}
    conta.store.close()
    store.close()


def coletar(m, url, **extra):
    args = dict(sql=m["store"].db.execute, url_health=url + "/health", pasta_testnet=m["tmp"] / "testnet",
                testnet_suportada=lambda: True, estado_monitor=m["tmp"] / "estado.json",
                marca_externa=m["tmp"] / "nao_instalado" / "ultimo_ok", disco=str(m["tmp"]))
    args.update(extra)
    estados = B.coletar(**args)
    estados["disco"] = "ok"                                        # o disco desta máquina não é o objeto do teste
    return estados


def test_lista_sob_demanda_bate_com_o_inventario():
    assert B.SOB_DEMANDA == {a for a, p in INVENTARIO.items() if p.tipo == "oportunidade"}
    assert len(INVENTARIO) == B.TOTAL_AGENTES


def test_tudo_saudavel_envia_sucesso_por_grupo(mundo):
    with servidor() as (url, recebidos):
        estados = coletar(mundo, url)
        assert estados == {**{c: "ok" for cs in B.GRUPOS.values() for c in cs}, "backup_externo": "nao_suportado"}
        env = {f"PALACIO_HB_URL_{g.upper()}": f"{url}/{g}" for g in B.GRUPOS}
        for destino, _, problema, corpo in B.montar(estados, env):
            assert B.enviar(destino, problema, corpo)
    assert sorted(p for p, _ in recebidos) == ["/custos", "/operacao", "/protecao", "/sistema"]


def test_falhas_sao_detectadas_e_nada_sensivel_sai(mundo):
    st, conta = mundo["store"], mundo["conta"]
    antigo = (mundo["agora"] - timedelta(hours=5)).isoformat()
    st.db.execute("UPDATE services SET at=? WHERE name IN ('worker','monitor')", (antigo,))
    st.db.execute("UPDATE audit SET created_at=?", (antigo,))
    st.save_agent("ATLAS", {"status": "idle", "last_run_at": antigo})
    for _ in range(3):
        st.db.execute("INSERT INTO ai_calls(at,day,agent,provider,model,tokens,cost_usd,latency_ms,status) "
                      "VALUES (?,?,?,?,?,?,?,?,?)", (mundo["agora"].isoformat(), mundo["agora"].date().isoformat(),
                                                     "ORACLE", "p", "m", 10, 0.15, 1, "falha"))
    conta.store.put("protecao_falhando", {"BTCUSDT": "segredo-do-motivo"})
    with servidor("degraded") as (url, recebidos):
        estados = coletar(mundo, url)
        for c in ("api", "trabalhador", "reunioes", "agentes", "ia_falhas", "protecao_sistema", "protecao_testnet"):
            assert estados[c] == "falha", c
        assert estados["orcamento_ia"] == "atencao"
        [(destino, _, problema, corpo)] = B.montar(estados, {"PALACIO_HB_URL": url + "/geral"})
        assert problema and B.enviar(destino, problema, corpo)
    [(caminho, corpo)] = recebidos
    assert caminho == "/geral/fail"
    assert "BTC" not in corpo and "segredo" not in corpo and "0.45" not in corpo and "ORACLE" not in corpo
    assert all(par.split("=")[1] in ("ok", "atencao", "falha", "nao_suportado") for par in corpo.split())


def test_ordem_a_conciliar_e_versao_antiga(mundo):
    mundo["conta"].store.db.execute("INSERT INTO tn_ordens(client_id,symbol,side,status) VALUES ('x','BTCUSDT','SELL','nao_enviada')")
    with servidor() as (url, _):
        assert coletar(mundo, url)["protecao_testnet"] == "falha"
        assert coletar(mundo, url, testnet_suportada=lambda: False)["protecao_testnet"] == "nao_suportado"


def test_banco_fora_servidor_fora_e_backup_velho(mundo):
    def sem_banco(_):
        raise RuntimeError("senha=abc123")

    (mundo["tmp"] / "estado.json").write_text(json.dumps(
        {"em": mundo["agora"].isoformat(), "backups": {"banco_idade_h": -1, "contas_idade_h": 3}}))
    estados = coletar(mundo, "http://127.0.0.1:9", sql=sem_banco)
    assert estados["banco"] == "falha" and estados["api"] == "falha" and estados["backup"] == "falha"
    assert estados["agentes"] == estados["orcamento_ia"] == "desconhecido"
    assert "abc123" not in json.dumps(estados)


def test_destino_inalcancavel_ou_inseguro_nao_derruba(capsys):
    assert not B.enviar("http://127.0.0.1:9/segredo", False, "x", tentativas=2, espera_s=0)
    assert not B.enviar("http://exemplo.invalid/segredo", False, "x")
    assert "segredo" not in capsys.readouterr().out
    assert B.montar({c: "ok" for cs in B.GRUPOS.values() for c in cs}, {}) == []
