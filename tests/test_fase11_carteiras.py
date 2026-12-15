"""Fase 11: carteiras comparativas em modo sombra (motor oficial, parâmetros congelados, idempotência)."""
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "fase11"))
import carteiras as cart  # noqa: E402
from palacio.risk.limits import load_limits  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LIM = load_limits(ROOT / "config" / "risk_limits.yaml")
H = 3_600_000


def ks(fim_ms, n, preco=100.0, passo=0.0, intervalo=H):
    inicio = fim_ms - n * intervalo
    out = []
    for i in range(n):
        p = preco * (1 + passo) ** i
        out.append([inicio + i * intervalo, str(p), str(p * 1.01), str(p * 0.99), str(p), "10", inicio + (i + 1) * intervalo - 1])
    return out


def reuniao(i, hora, sinal, objecoes=(), sentinel=()):
    return (i, {"at": hora.isoformat(), "symbol": "BTCUSDT", "interval": "1h", "reports": [
        {"agent": "TREND", "status": "ok", "signal": sinal, "summary": "SMA", "objections": list(objecoes)},
        {"agent": "SENTINEL", "status": "ok", "signal": "WAIT", "objections": list(sentinel)},
        {"agent": "MAGNUS", "status": "desconectado", "signal": "WAIT", "objections": []}]})


def test_regra_igual_ao_pipeline():
    r = lambda s, ob=(): {"TREND": {"status": "ok", "signal": s, "objections": list(ob)}}
    assert cart.decisao_por_regras(r("BUY"), False)[0] == "BUY"
    assert cart.decisao_por_regras(r("BUY", ["volume abaixo da média"]), False)[0] == "WAIT"
    assert cart.decisao_por_regras(r("SELL"), True)[0] == "CLOSE"
    assert cart.decisao_por_regras(r("SELL"), False)[0] == "WAIT"
    assert cart.decisao_por_regras(r("BUY"), True)[0] == "HOLD"
    assert cart.decisao_por_regras({"TREND": {"status": "erro"}}, False)[0] == "WAIT"


def test_regras_sem_ia_opera_com_motor_oficial_e_nao_repete(tmp_path, monkeypatch):
    monkeypatch.setattr(cart.Carteira, "__init__", _init_com_limites(cart.Carteira.__init__))
    t0 = datetime(2026, 12, 14, 14, tzinfo=timezone.utc)
    fake = lambda s, iv, fim, lim=1000: ks(fim, 48)
    reun = [reuniao(1, t0, "BUY"), reuniao(2, t0 + timedelta(hours=1), "BUY"), reuniao(3, t0 + timedelta(hours=2), "SELL")]
    r = cart.rodar_regras(tmp_path, reun, fake)
    assert [o["acao"] for o in r["operacoes"]] == ["BUY", "CLOSE"]
    assert all(o["aprovada"] for o in r["operacoes"])
    assert cart.rodar_regras(tmp_path, reun, fake)["processadas"] == 0          # idempotente
    c = cart.Carteira(tmp_path, cart.REGRAS)
    d = c.store.events("diario", 1)[0]
    assert d["operacoes"] == 2 and D(d["custos"]) > 0 and d["resultado_liquido_pct"] < 0   # custos reais, sem maquiagem


def test_parametros_congelados(tmp_path, monkeypatch):
    monkeypatch.setattr(cart.Carteira, "__init__", _init_com_limites(cart.Carteira.__init__))
    cart.Carteira(tmp_path, cart.ADAPTATIVA)
    with pytest.raises(SystemExit):
        cart.Carteira(tmp_path, {**cart.ADAPTATIVA, "vol_max": 0.05})


def test_adaptativa_diaria_idempotente(tmp_path, monkeypatch):
    monkeypatch.setattr(cart.Carteira, "__init__", _init_com_limites(cart.Carteira.__init__))
    agora = datetime(2026, 12, 15, 0, 15, tzinfo=timezone.utc)
    fake = lambda s, iv, fim, lim=1000: ks(int(agora.timestamp() * 1000) // 86_400_000 * 86_400_000, 60, 100, 0.003, 86_400_000)
    l = cart.rodar_adaptativa(tmp_path, agora, fake)
    assert l["sinais"]["BTCUSDT"]["sinal"] == "comprado" and l["ordens"][0]["aprovada"]
    assert cart.rodar_adaptativa(tmp_path, agora, fake)["situacao"] == "já registrado hoje"
    md = cart.comparacao(tmp_path, agora, [{"equity": "10000"}], {"BTCUSDT": D("110"), "ETHUSDT": D("90")}).read_text(encoding="utf-8")
    assert "2. Sistema com IA | sem chamadas de IA ainda" in md and ("4. Adaptativa (Grok) | 9," in md or "4. Adaptativa (Grok) | 10," in md)
    # Com IA: o custo real das chamadas sai do resultado do sistema.
    md = cart.comparacao(tmp_path, agora, [{"equity": "10000"}], {"BTCUSDT": D("110"), "ETHUSDT": D("90")},
                         {"chamadas": 4, "custo_usd": 0.05, "desde": "2026-12-15T04:00"}).read_text(encoding="utf-8")
    assert "2. Sistema com IA, líquido do custo de IA | 9,999.95 | -0.0005%" in md and "IA US$ 0.0500 (4 chamadas" in md
    import json as _j
    rk = {r["carteira"]: r for r in _j.loads((tmp_path / "comparacao" / f"{agora.date()}.json").read_text("utf-8"))["ranking"]}
    assert rk["sistema_com_ia_liquido"]["patrimonio"] == 9999.95 and rk["sistema_oficial"]["patrimonio"] == 10000.0


def _init_com_limites(orig):
    def init(self, pasta, params, limites=None):
        orig(self, pasta, params, LIM)
    return init


def test_memoria_de_acertos_nao_usa_informacao_futura(tmp_path):
    from palacio.store import Store
    st = Store(tmp_path / "m.db")
    for i, (due, ok, ret) in enumerate([(1_000, 1, -0.5), (2_000, 0, 0.4), (9_000, 1, -2.0)]):
        st.db.execute("INSERT INTO predictions(meeting_id,agent,mode,model,symbol,interval,signal,price,created_ms,due_ms,"
                      "return_pct,correct) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                      (f"m{i}", "TREND", "regras", "", "BTCUSDT", "1h", "SELL", 100.0, due - 500, due, ret, ok))
    agora = 5_000
    assert [r["acertou"] for r in st.resultados_ate("BTCUSDT", agora)] == [False, True]   # o de 9_000 ainda é futuro
    s = st.semelhantes_ate("BTCUSDT", "TREND", "SELL", agora)
    assert s["casos"] == 2 and s["taxa_de_acerto"] == 0.5
    assert st.semelhantes_ate("BTCUSDT", "TREND", "BUY", agora)["casos"] == 0


def test_referencia_custos_e_caixa():
    precos = {a: D("100") for a in cart.ATIVOS}
    valor, pct, custo = cart.referencia_compra(precos, precos, 1)
    assert float(valor) == pytest.approx(10000 / 1.0005 / 1.001)
    assert float(valor + custo) == pytest.approx(10000)
    assert pct < 0
    parcial, _, pago = cart.referencia_compra(precos, precos, 0.1)
    assert float(parcial) == pytest.approx(9000 + float(valor) / 10)
    assert float(pago) == pytest.approx(float(custo) / 10)


def test_referencia_ignora_dia_aberto_e_recusa_atraso():
    dia = 86400000
    velas = [[0, 0, 0, 0, 100, 0, dia-1], [dia, 0, 0, 0, 777, 0, 2*dia-1]]
    assert cart.ultimo_fechamento(velas, dia + 1) == 100
    with pytest.raises(ValueError):
        cart.ultimo_fechamento(velas, 3*dia)


def test_saldo_ausente_nao_vira_perda(tmp_path):
    precos = {a: D("100") for a in cart.ATIVOS}
    caminho = cart.comparacao(tmp_path, datetime.now(timezone.utc), [{"equity": None}], precos)
    assert "Sistema atual (oficial) | indisponível" in caminho.read_text(encoding="utf-8")


def test_fase12_sma1030_em_sombra_e_metricas(tmp_path, monkeypatch):
    monkeypatch.setattr(cart.Carteira, "__init__", _init_com_limites(cart.Carteira.__init__))
    dia = 86_400_000
    agora = datetime(2026, 12, 15, 0, 15, tzinfo=timezone.utc)
    sobe = lambda s, iv, fim, lim=1000: ks(int(agora.timestamp() * 1000) // dia * dia, 60, 100, 0.003, dia)
    r = cart.rodar_sma1030(tmp_path, agora, sobe)
    assert set(r) == {"sma_10_30", "sma_10_30_eth_sol"}
    assert r["sma_10_30_eth_sol"]["sinais"]["SOLUSDT"]["sinal"] == "comprado"
    assert all(o["aprovada"] for o in r["sma_10_30"]["ordens"])
    # dia seguinte em queda forte: a média rápida cruza para baixo e a carteira zera com prejuízo registrado
    depois = agora + timedelta(days=1)
    r2 = cart.rodar_sma1030(tmp_path, depois, lambda s, iv, fim, lim=1000: [
        *ks(int(agora.timestamp() * 1000) // dia * dia, 60, 100, 0.003, dia)[1:],
        [int(agora.timestamp() * 1000) // dia * dia, "60", "61", "59", "60", "10",
         int(agora.timestamp() * 1000) // dia * dia + dia - 1]])
    from palacio.store import Store
    st = Store(tmp_path / "sma_10_30_v1.0.db")
    m = cart.metricas(st)
    assert m["dias"] == 2 and m["resultado_acumulado_pct"] < 0
    assert m["operacoes_fechadas"] == (2 if r2["sma_10_30"]["ordens"] else 0)
    if m["operacoes_fechadas"]:
        assert m["taxa_de_acerto"] == 0 and m["expectativa_por_operacao"] < 0 and m["profit_factor"] == 0
    md = cart.comparacao(tmp_path, depois, [{"equity": "10000"}],
                         {"BTCUSDT": D("60"), "ETHUSDT": D("60")}).read_text(encoding="utf-8")
    assert "3b. SMA 10/30 (BTC/ETH)" in md and "3c. SMA 10/30 (ETH/SOL, candidata)" in md
    assert "Profit Factor" in md and "Testnet" in md
