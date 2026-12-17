"""Testes da sombra do núcleo (Fase 24-K). Dados sintéticos: só verificam funcionamento, não rentabilidade."""
from __future__ import annotations

import csv
import json
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(AQUI))
import comparar_producao as CP  # noqa: E402
import sombra as S  # noqa: E402

H = S.H
T0 = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp() * 1000)
# queda longa e depois alta, para haver entrada
PRECOS = [130 - 0.3 * i for i in range(110)] + [97.3 + 0.35 * k for k in range(1, 91)]


def _velas(arq: Path, n: int):
    with arq.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "interval", "open_time", "open", "high", "low", "close", "volume", "source", "fetched_at"])
        for s, fator in (("BTCUSDT", 1000), ("ETHUSDT", 30)):
            for i in range(n):
                p = PRECOS[i] * fator
                w.writerow([s, "1h", T0 + i * H, p, p * 1.002, p * 0.998, p, 1000 + 10 * i, "teste", ""])


def _agora(i):            # depois do fechamento da vela i
    return datetime.fromtimestamp((T0 + (i + 1) * H) / 1000, timezone.utc) + timedelta(minutes=7)


@pytest.fixture()
def codigo(tmp_path):
    c = tmp_path / "codigo"
    shutil.copytree(RAIZ / "src", c / "src", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(RAIZ / "config", c / "config")
    S.congelar(c)
    return c


def _rodar(codigo, estado, velas, ate):
    for i in range(60, ate):
        _velas(velas, i + 1)
        assert S.ciclo(codigo, estado, velas, _agora(i)) == 0


def test_sombra_roda_os_dois_lados_com_decisoes_iguais_e_registro_encadeado(codigo, tmp_path):
    estado, velas = tmp_path / "estado", tmp_path / "velas.csv"
    _rodar(codigo, estado, velas, 200)
    linhas = [json.loads(x) for x in (estado / "registro.jsonl").read_text(encoding="utf-8").splitlines()]
    ciclos = [x for x in linhas if x["tipo"] == "ciclo"]
    assert len(ciclos) == 140 and not [x for x in linhas if x["tipo"] == "falha"]
    acoes = [(c["lados"]["pipeline24j"]["ativos"][s]["acao"], c["lados"]["nucleo"]["ativos"][s]["acao"])
             for c in ciclos for s in S.ATIVOS]
    assert all(a == b for a, b in acoes)
    assert any(a == "BUY" for a, _ in acoes)
    assert all(c["lados"]["nucleo"]["reconciliacao"] is None and c["lados"]["nucleo"]["trilha_integra"] for c in ciclos)
    assert max(c["lados"]["nucleo"]["exposicao_pct"] for c in ciclos) <= 30.0 + 1e-6       # limite total do risco
    assert S.verificar_cadeia(estado / "registro.jsonl") == (True, 140)


def test_reexecucao_da_mesma_hora_nao_cria_ciclo_nem_ordem(codigo, tmp_path):
    estado, velas = tmp_path / "estado", tmp_path / "velas.csv"
    _rodar(codigo, estado, velas, 150)
    antes = (estado / "registro.jsonl").read_text(encoding="utf-8")
    assert S.ciclo(codigo, estado, velas, _agora(149) + timedelta(minutes=20)) == 0
    assert (estado / "registro.jsonl").read_text(encoding="utf-8") == antes


def test_codigo_alterado_bloqueia_a_sombra(codigo, tmp_path):
    estado, velas = tmp_path / "estado", tmp_path / "velas.csv"
    _velas(velas, 100)
    (codigo / "config" / "risk_limits.yaml").write_text("max_position_pct: 99\n", encoding="utf-8")
    assert S.ciclo(codigo, estado, velas, _agora(99)) == 2
    d = json.loads((estado / "registro.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert d["tipo"] == "falha" and "config/risk_limits.yaml" in d["arquivos"]


def test_hora_perdida_e_registrada(codigo, tmp_path):
    estado, velas = tmp_path / "estado", tmp_path / "velas.csv"
    _velas(velas, 100)
    S.ciclo(codigo, estado, velas, _agora(96))
    S.ciclo(codigo, estado, velas, _agora(99))
    ult = json.loads((estado / "registro.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert ult["lacunas"] == 2


def _reuniao(t, s, acao, custo=0.0, tipo=None, pos=False):
    at = datetime.fromtimestamp((t + H) / 1000, timezone.utc) + timedelta(seconds=9)
    return {"payload": json.dumps({"at": at.isoformat(), "symbol": s, "decision": {"action": acao}, "ai_cost_usd": custo,
                                   "tipo_wait": tipo, "has_position": pos, "duration_ms": 300, "reports": []})}


def test_classificacao_das_divergencias():
    base = {"pipeline24j": {"acao": "BUY"}, "nucleo": {"acao": "BUY"}, "posicionado": False}
    def p(acao, **k):
        return {"acao": acao, "custo_ia": k.get("c", 0.0), "tipo_wait": k.get("t"),
                "posicionado": k.get("pos", False), "ia_usada": False}
    assert CP.classificar(base, p("BUY")) is None
    assert CP.classificar(base, p("WAIT", c=0.04)) == "ia"
    assert CP.classificar(base, p("WAIT", t="falha_tecnica")) == "falha_ia_producao"
    assert CP.classificar(base, p("WAIT", t="sem_evento")) == "regras_24j"
    assert CP.classificar(base, p("HOLD", pos=True)) == "carteira_diferente"
    assert CP.classificar(base, None) == "falha_producao"
    assert CP.classificar({**base, "nucleo": {"acao": "WAIT"}}, p("BUY")) == "implementacao"
    assert CP.classificar({**base, "nucleo": {"acao": None}}, p("BUY")) == "falha_sombra"


def test_comparacao_ponta_a_ponta(codigo, tmp_path):
    estado, velas = tmp_path / "estado", tmp_path / "velas.csv"
    _rodar(codigo, estado, velas, 130)
    ciclos = [json.loads(x) for x in (estado / "registro.jsonl").read_text(encoding="utf-8").splitlines()]
    reun = tmp_path / "reunioes.csv"
    with reun.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["payload"])
        w.writeheader()
        for c in ciclos[:-1]:                                  # a última hora fica sem reunião da produção
            for s in S.ATIVOS:
                w.writerow(_reuniao(c["t"], s, "WAIT", tipo="sem_evento"))
    fills = tmp_path / "fills.csv"
    fills.write_text("id,symbol,side,quantity,price,fee,slippage,created_at\n", encoding="utf-8")
    CP.INICIO = "2026-01-01T00:00"
    r = CP.comparar(estado / "registro.jsonl", reun, fills)
    assert r["ciclos_sombra"] == 70 and r["defeitos_de_implementacao"] == 0
    assert r["horas_sem_reuniao_na_producao"] == 2
    assert r["divergencias_por_causa"].get("falha_producao") == 2
