"""Homologação integrada (Missão 1 da diretriz de 21/12/2026): do dado de mercado ao resultado financeiro simulado,
com 24 agentes reais, motor de risco, carteira simulada, API e reinício do serviço, nos DOIS bancos (SQLite sempre;
PostgreSQL e Redis quando o CI os fornece). Mercado e corretora são FALSOS; nenhuma rede, chave ou dinheiro real.
O que a API informa ao painel é conferido contra o estado que o próprio serviço guarda."""
import json
import time
from decimal import Decimal as D
from urllib.parse import parse_qs, urlparse

import pytest

from conftest import ROOT
from palacio.data.binance import BinanceClient
from palacio.service import Service

H = 3_600_000


class MercadoFalso:
    """Candles em tendência de alta; `deslocar` sobe todos os preços (para atingir o alvo de saída)."""
    def __init__(self):
        self.fator = 1.0

    def _fechamento(self, t):
        return (100 + ((t // H) % 500) * 0.2) * self.fator

    def __call__(self, url, timeout):
        p = urlparse(url)
        q = {k: v[0] for k, v in parse_qs(p.query).items()}
        if p.path.endswith("time"):
            return 200, {}, json.dumps({"serverTime": int(time.time() * 1000)}).encode()
        if p.path.endswith("price"):
            agora = int(time.time() * 1000) // H * H - H
            return 200, {}, json.dumps({"price": f"{self._fechamento(agora):.4f}"}).encode()
        if "depth" in p.path:
            return 404, {}, b"{}"
        first = (int(q["startTime"]) + H - 1) // H * H
        rows = []
        for t in range(first, int(q["endTime"]) + 1, H):
            c = self._fechamento(t)
            rows.append([t, f"{c:.4f}", f"{c + 1:.4f}", f"{c - 1:.4f}", f"{c:.4f}", "50"])
        return 200, {}, json.dumps(rows[: int(q["limit"])]).encode()


def criar(tmp_path, target, redis=None):
    env = {"PALACIO_CONFIG": str(ROOT / "config"), "PALACIO_SYMBOLS": "BTCUSDT", "PALACIO_RULES_FALLBACK": "1",
           "PALACIO_CONTAS_DIR": str(tmp_path / "contas"), "PALACIO_DATA": str(tmp_path / "dados"),
           "DATABASE_URL": target if "://" in str(target) else ""}
    if redis:
        env["REDIS_URL"] = redis
    mercado = MercadoFalso()
    return Service(env, BinanceClient(mercado, sleep=lambda s: None)), mercado, env


@pytest.fixture(params=["sqlite", "postgres"])
def alvo(request, tmp_path):
    if request.param == "sqlite":
        yield str(tmp_path / "x.db")
        return
    yield _postgres(request)


def _postgres(request):
    import os
    from uuid import uuid4
    url = os.environ.get("PALACIO_TEST_DATABASE_URL")
    if not url:
        pytest.skip("PALACIO_TEST_DATABASE_URL ausente")
    import psycopg
    schema = f"h_{uuid4().hex}"
    with psycopg.connect(url, autocommit=True) as admin:
        admin.execute(f"CREATE SCHEMA {schema}")
    request.addfinalizer(lambda: psycopg.connect(url, autocommit=True).execute(f"DROP SCHEMA {schema} CASCADE"))
    return f"{url}?options=-csearch_path%3D{schema}"


def test_fluxo_completo_dado_a_resultado_e_painel_igual_ao_backend(tmp_path, alvo):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from palacio.api.app import create_app

    service, mercado, env = criar(tmp_path, alvo)
    cliente = TestClient(create_app(service, token="t", start_worker=False))
    h = {"authorization": "Bearer t"}
    api = lambda caminho: cliente.get("/api/" + caminho, headers=h).json()  # noqa: E731

    # 1. entrada de dados -> 24 agentes -> risco -> carteira simulada
    reunioes = service.run_once()
    assert len(reunioes) == 1 and not service.errors
    assert len({r["agent"] for r in reunioes[0]["reports"]}) == 24
    carteira = api("portfolio")
    assert carteira["mode"] == "simulacao" and D(carteira["positions"].get("BTCUSDT", "0")) > 0, carteira
    compra = api("orders")
    assert compra and all(o["symbol"] == "BTCUSDT" for o in compra)

    # 2. o preço sobe além do alvo: a proteção vende e o resultado é realizado
    mercado.fator = 1.2
    vendas = service.protect()
    assert vendas, "a proteção deveria ter saído no alvo"
    depois = api("portfolio")
    assert D(depois["positions"].get("BTCUSDT", "0")) == 0

    # 3. o que o painel lê é exatamente o que o serviço guarda
    guardado = service.portfolio()
    assert api("portfolio") == json.loads(json.dumps(guardado, default=str))
    carteira_w = api("wallet")
    assert carteira_w["open_positions"] == []
    assert D(str(carteira_w["cash"])).quantize(D("0.01")) == D(depois["cash"]).quantize(D("0.01"))
    assert abs(carteira_w["total_pnl"] - (carteira_w["equity"] - carteira_w["initial_balance"])) < 0.01
    assert carteira_w["trades"] >= 2 and carteira_w["fees_paid"] > 0
    assert carteira_w["total_pnl"] > 0, "saída no alvo precisa deixar resultado positivo bruto de custos"
    assert api("risk")["limits"]["max_position_pct"] == "10"
    assert api("system/health")["audit_ok"] is True
    assert api("costs")["cost_usd"] == 0.0

    # 4. reinício: o novo processo reencontra exatamente o mesmo estado
    novo = Service(env, BinanceClient(mercado, sleep=lambda s: None))
    assert json.loads(json.dumps(novo.portfolio(), default=str)) == json.loads(json.dumps(guardado, default=str))

    # 5. parada de emergência persistida e visível pela API; nada novo é comprado
    assert cliente.post("/api/risk/emergency-stop", headers=h).json()["halted"] is True
    assert api("portfolio")["halted"] is True
    mercado.fator = 1.0
    assert Service(env, BinanceClient(mercado, sleep=lambda s: None)).portfolio()["halted"] is True


def test_rota_de_competencia_serve_o_arquivo_medido_sem_inventar(tmp_path):
    pytest.importorskip("fastapi")
    from palacio.api import competencia
    dados = competencia.carregar(ROOT / "config")
    assert dados["disponivel"] and dados["simulado"] is False and len(dados["agentes"]) == 24
    assert json.loads((ROOT / "docs/homologacao/dados/agentes_avaliacao.json").read_text(encoding="utf-8")) == \
        json.loads((ROOT / "config/agentes_avaliacao.json").read_text(encoding="utf-8"))
    ausente = competencia.carregar(tmp_path)
    assert ausente["disponivel"] is False and "não encontrado" in ausente["motivo"]


def test_rota_de_competencia_na_api(tmp_path):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from palacio.api.app import create_app
    service, _, _ = criar(tmp_path, str(tmp_path / "x.db"))
    cliente = TestClient(create_app(service, token="t", start_worker=False))
    assert cliente.get("/api/central/competencia").status_code == 401
    r = cliente.get("/api/central/competencia", headers={"authorization": "Bearer t"})
    assert r.status_code == 200 and len(r.json()["agentes"]) == 24


def test_resumo_do_fundador_na_central_vem_do_estado_real_e_exige_token(tmp_path):
    """Missão 3: resumo_fundador ligado à Central. Mesma fonte de /api/central; sem token 401; nada inventado; simulação."""
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from palacio.api.app import create_app
    service, _, _ = criar(tmp_path, str(tmp_path / "y.db"))
    cliente = TestClient(create_app(service, token="t", start_worker=False))
    assert cliente.get("/api/central/resumo").status_code == 401
    h = {"authorization": "Bearer t"}
    r = cliente.get("/api/central/resumo", headers=h)
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["dinheiro_real"] is False and corpo["nivel"] in ("agir_agora", "observar", "tudo_ok", "indeterminado")
    central = cliente.get("/api/central", headers=h).json()
    from palacio.resumo_fundador import resumo_fundador
    assert corpo == resumo_fundador(central)          # idêntico ao calculado sobre o que a Central informa


def test_rotas_do_painel_servem_arquivo_ou_dizem_que_nao_existe(tmp_path):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from palacio.api import competencia
    from palacio.api.app import create_app
    assert competencia.carregar_arquivo("painel_agentes.json", tmp_path)["disponivel"] is False
    (tmp_path / "x.json").write_text("{ruim", encoding="utf-8")
    assert "ilegível" in competencia.carregar_arquivo("x.json", tmp_path)["motivo"]
    (tmp_path / "ok.json").write_text('{"a": 1}', encoding="utf-8")
    assert competencia.carregar_arquivo("ok.json", tmp_path) == {"disponivel": True, "origem": "config/ok.json", "a": 1}
    service, _, _ = criar(tmp_path, str(tmp_path / "z.db"))
    c = TestClient(create_app(service, token="t", start_worker=False))
    for rota in ("/api/central/painel-agentes", "/api/central/estrategias"):
        assert c.get(rota).status_code == 401
        assert c.get(rota, headers={"authorization": "Bearer t"}).status_code == 200
