"""SMA 20/50 em modo sombra: motor oficial, carteira própria, parâmetros congelados, um registro por dia."""
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from research.fase10 import sombra_sma2050 as s

DIA = 86_400_000


def _candles(precos, agora):
    base = int(agora.timestamp() * 1000) // DIA * DIA - len(precos) * DIA
    return [[base + i * DIA, p, p * 1.01, p * 0.99, p, 1] for i, p in enumerate(precos)]


def test_compra_na_alta_fecha_na_queda_com_motor_oficial_e_registro_diario(tmp_path):
    from palacio.risk.limits import load_limits
    lim = load_limits("config/risk_limits.yaml")
    d1 = datetime(2026, 12, 15, 0, 10, tzinfo=timezone.utc)
    alta = [100 + i for i in range(60)]
    r1 = s.executar(tmp_path, d1, candles_fn=lambda sym, ms: _candles(alta, d1), preco_fn=lambda sym: Decimal("160"),
                    limites=lim)
    assert all(o["acao"] == "BUY" and o["aprovada"] for o in r1["ordens"]) and len(r1["ordens"]) == 2
    assert Decimal(r1["custos_acumulados"]) > 0 and r1["sinais"]["BTCUSDT"]["preco_decisao"] == "160"
    assert s.executar(tmp_path, d1, candles_fn=lambda *a: [], preco_fn=lambda *a: Decimal(1), limites=lim)["situacao"] == "já registrado hoje"
    d2 = d1 + timedelta(days=1)
    queda = [200 - i for i in range(60)]
    r2 = s.executar(tmp_path, d2, candles_fn=lambda sym, ms: _candles(queda, d2), preco_fn=lambda sym: Decimal("150"),
                    limites=lim)
    assert {o["acao"] for o in r2["ordens"]} == {"CLOSE"} and r2["posicoes"] == {}
    assert Decimal(r2["resultado_liquido"]) < 0 and r2["drawdown_pct"] > 0
    assert r2["comparacao"]["buy_and_hold_100pct_pct"]["BTCUSDT"] < 0
    linhas = (tmp_path / "diario.jsonl").read_text("utf-8").splitlines()
    assert len(linhas) == 2 and json.loads(linhas[0])["versao_hash"] == s.VERSAO


def test_parametros_congelados(tmp_path, monkeypatch):
    from palacio.store import Store
    Store(tmp_path / "sma2050_v1.0.db").put("versao_parametros", "outra")
    with pytest.raises(SystemExit):
        s.executar(tmp_path, datetime(2026, 12, 15, tzinfo=timezone.utc), candles_fn=lambda *a: [],
                   preco_fn=lambda *a: Decimal(1))
