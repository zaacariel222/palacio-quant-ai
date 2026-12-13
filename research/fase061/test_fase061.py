"""Testes da Fase 06.1: causalidade dos regimes e dos atributos, modelos e o departamento contra prejuízos."""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "fase06"))
import guardiao_perdas as G  # noqa: E402
import lab  # noqa: E402
import models as M  # noqa: E402
import regime as RG  # noqa: E402
import run_fase061 as R  # noqa: E402


def daily_bars(n=900, seed=1):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.03, n)))
    o = np.r_[100.0, c[:-1]]
    t = np.arange(n, dtype=np.int64) * lab.DAY
    qv = rng.uniform(1e8, 2e8, n)
    return lab.Bars("T", "1d", t, o, np.maximum(o, c) * 1.01, np.minimum(o, c) * 0.99, c, qv / c, qv)


def test_regimes_nao_usam_o_futuro():
    b = daily_bars()
    full = RG.classify(b.c, b.qv)
    cut = 600
    part = RG.classify(b.c[:cut], b.qv[:cut])
    for k in full:
        assert np.array_equal(full[k][:cut], part[k]), k


def test_atributos_nao_usam_o_futuro():
    b = daily_bars()
    cut = 700
    tr = lab.Bars(b.symbol, b.tf, *(getattr(b, k)[:cut] for k in ("t", "o", "h", "l", "c", "v", "qv")))
    np.testing.assert_array_equal(R.features(b)[:cut], R.features(tr))


def test_hmm_filtro_progressivo():
    rng = np.random.default_rng(2)
    x = np.r_[rng.normal(0.01, 0.01, 300), rng.normal(-0.01, 0.03, 300)]
    p = RG.hmm_fit(x[:400])
    f = RG.hmm_filter(x, p)
    assert np.array_equal(f[:500], RG.hmm_filter(x[:500], p))      # o futuro não muda o passado
    assert f[100:300].mean() > f[350:600].mean()                     # identifica o estado favorável


def test_modelos_aprendem_sinal_simples():
    rng = np.random.default_rng(3)
    X = rng.normal(size=(1500, 4))
    y = (X[:, 0] + 0.3 * rng.normal(size=1500) > 0).astype(float)
    for m in (M.Logistic(), M.RandomForest(trees=20), M.GradientBoosting(rounds=40)):
        acc = ((m.fit(X[:1000], y[:1000]).predict(X[1000:]) > 0.5) == y[1000:]).mean()
        assert acc > 0.8, type(m).__name__


def test_guardiao_detecta_deterioracao_e_aceita_estavel():
    rng = np.random.default_rng(4)
    ref = rng.normal(0.002, 0.02, 600)
    assert G.diagnose(ref, rng.normal(0.002, 0.02, 120))["estado"] == "consistente"
    bad = G.diagnose(ref, rng.normal(-0.01, 0.05, 120), cost_ref=0.001, cost_recent=0.003)
    assert bad["estado"] == "deteriorada"
    assert bad["verificacoes"]["aumento_de_custos"]["alerta"]


def test_previsao_antes_do_resultado_e_horizontes(tmp_path):
    import sqlite3
    import pytest
    from forward import DAY_MS, Forward
    f = Forward(tmp_path / "f.sqlite")
    t0 = 10 * DAY_MS
    f.start(t0)
    pid = f.predict(now_ms=t0, config="a", version="v1", hypothesis="H", target_start_ms=t0 + 1, target_end_ms=t0 + DAY_MS,
                    position=1.0, probability=0.6, evidence={"x": 1})
    with pytest.raises(sqlite3.IntegrityError):  # previsão depois do início do alvo é recusada
        f.predict(now_ms=t0 + 5, config="b", version="v1", hypothesis="H", target_start_ms=t0 + 1, target_end_ms=t0 + DAY_MS,
                  position=1.0, probability=None, evidence={})
    with pytest.raises(sqlite3.DatabaseError):  # resultado antes do fim do alvo é recusado
        f.settle(now_ms=t0 + 100, prediction_id=pid, gross_return=0.01, cost=0.001)
    f.settle(now_ms=t0 + DAY_MS, prediction_id=pid, gross_return=0.01, cost=0.001)
    with pytest.raises(sqlite3.DatabaseError):
        f.db.execute("UPDATE previsoes SET posicao = 0")
    r = f.reports(t0 + DAY_MS + 1)
    assert r["horizontes"]["24h"]["estado"] == "concluido"
    assert abs(r["horizontes"]["24h"]["por_configuracao"]["a"]["retorno_liquido_pct"] - 0.9) < 1e-9
    assert r["horizontes"]["48h"]["estado"] == "nao_transcorrido" and "por_configuracao" not in r["horizontes"]["48h"]
