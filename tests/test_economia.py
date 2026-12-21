"""Missão 4 (economia): memoização de cálculo puro no pipeline + auditoria/cache/custos offline."""
import math
import sys
from pathlib import Path

import pytest

from conftest import NOW
from palacio.data.binance import Candle
from palacio.orchestrator import analysts as A

H = 3_600_000
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "homologacao" / "economia"))


def _candles(n=400, fase=0.0):
    out = []
    for i in range(n):
        c = 100 + 10 * math.sin(i / 7 + fase) + 0.01 * i
        out.append(Candle(open_time=i * H, open=c, high=c + .05, low=c - .05, close=c, volume=10))
    return out


def _ctx(candles):
    return A.Context(symbol="BTCUSDT", interval="1h", candles=candles, quotes={}, source="teste", now=NOW,
                     portfolio=None, limits=None)


def _contar(monkeypatch, nome):
    n = {"v": 0}
    orig = getattr(A, nome)

    def f(*a, **k):
        n["v"] += 1
        return orig(*a, **k)
    monkeypatch.setattr(A, nome, f)
    return n


def test_chronos_e_multiverse_dividem_um_unico_backtest_e_resultado_nao_muda(monkeypatch):
    A._MEMO.clear()
    ctx = _ctx(_candles())
    ref = {nome: getattr(A, nome)(ctx).summary for nome in ("chronos", "multiverse", "neural")}   # (cálculo de referência)
    A._MEMO.clear()
    nb = _contar(monkeypatch, "run_backtest")
    nn = _contar(monkeypatch, "logistic_baseline")
    out = {nome: getattr(A, nome)(ctx).summary for nome in ("chronos", "multiverse", "neural")}
    assert out == ref                                   # comportamento idêntico
    assert nb["v"] == 1                                 # antes: 2 (CHRONOS e MULTIVERSE)
    for nome in ("chronos", "multiverse", "neural"):    # segundo ciclo, mesmos candles: nada recalculado
        getattr(A, nome)(ctx)
    assert nb["v"] == 1 and nn["v"] == 1


def test_candle_diferente_invalida_o_memo(monkeypatch):
    A._MEMO.clear()
    nb = _contar(monkeypatch, "run_backtest")
    A.chronos(_ctx(_candles()))
    A.chronos(_ctx(_candles(fase=0.5)))
    c = _candles()
    c[-1] = Candle(open_time=c[-1].open_time, open=c[-1].open, high=c[-1].high + 1, low=c[-1].low,
                   close=c[-1].close + 0.5, volume=11)       # último candle revisado
    A.chronos(_ctx(c))
    assert nb["v"] == 3


# ---------------------------------------------------------------- auditoria do livro, cenários e custos (offline)
import ec_custos  # noqa: E402
import ec_livro  # noqa: E402
import ec_vps  # noqa: E402

LIVRO_SINTETICO = "\n".join([
    "1|2026-12-15T04:00:00+00:00|ORACLE|claude-haiku-5-5|formato_invalido|3766|0.0005|3000||",
    "2|2026-12-15T04:00:05+00:00|ORACLE|claude-haiku-5-5|ok|3700|0.0005|2000|3400|300",
    "3|2026-12-15T05:00:00+00:00|ORACLE|claude-haiku-5-5|ok|3700|0.0005|2000|3400|300",   # in_tokens igual ao anterior (R1)
    "4|2026-12-15T05:00:02+00:00|MAGNUS|claude-sonnet-5-5|ok|3800|0.0100|2000||",
    "5|2026-12-15T05:00:03+00:00|PULSE|claude-haiku-5-5|ok|1200|0.0003|2000|1000|200",
])


def _rows(tmp_path):
    p = tmp_path / "l.csv"
    p.write_text(LIVRO_SINTETICO, encoding="utf-8")
    return ec_livro.ler_livro(p)


def test_regras_de_chamada_desnecessaria_pre_declaradas(tmp_path):
    rows = _rows(tmp_path)
    c = ec_livro.chamadas_desnecessarias(rows)
    assert c["R1_entrada_identica_proxy"]["n"] == 1 and c["R1_entrada_identica_proxy"]["de"] == 3
    assert c["R2_falha_de_formato"]["n"] == 1 and c["R2_falha_de_formato"]["por_agente"]["ORACLE"]["n"] == 1
    assert c["R3_repeticao_pos_falha"]["n"] == 1                 # ok 5 s depois da inválida
    assert c["R4_hora_sem_evento"].startswith("NÃO VERIFICADO")  # nunca inventado
    a = ec_livro.por_agente(rows)
    assert a["MAGNUS"]["tokens_entrada_medio"] is None            # só PULSE/ORACLE/SUPERVISOR têm entrada/saída
    assert a["ORACLE"]["tokens_entrada_medio"] == 3400.0
    assert ec_livro.cache_simulado(rows)["taxa_de_acerto_real"].startswith("NÃO VERIFICADO")


def test_orcamento_nunca_passa_do_teto_e_cresce_com_o_orcamento():
    unit = {"PULSE": 0.0003, "ORACLE": 0.0005, "SUPERVISOR": 0.0007, "MAGNUS": 0.012}
    ant = None
    for b in (5, 20, 100):
        for e in ec_livro.TAXA_EVENTO_ILUSTRATIVA:
            r = ec_livro.cenario_orcamento(b, unit, e)
            gasto = sum(v["custo_mes_usd"] for v in r["por_agente"].values())
            assert gasto <= b * (1 - ec_livro.RESERVA) + 0.05 and r["saldo_usd"] >= -1e-6
            assert all(0 <= v["cobertura_total_slots_pct"] <= 100 for v in r["por_agente"].values())
        cob = ec_livro.cenario_orcamento(b, unit, 0.10)["por_agente"]["MAGNUS"]["cobertura_total_slots_pct"]
        assert ant is None or cob >= ant
        ant = cob


def test_cenarios_de_custo_definidos_e_equilibrio_por_operacao():
    e = ec_custos.equilibrio_por_operacao(500)
    assert e["conservador"]["custo_por_lado_bps"] == 11.2 and e["intermediario"]["custo_por_lado_bps"] == 15.0
    assert e["adverso"]["custo_ida_e_volta_bps"] == 70.0
    assert e["intermediario"]["custo_usd_ida_e_volta_nocional_500"] == 1.5
    assert ec_custos.VERIFICADAS["desconto_BNB_bps_por_lado"]["status"] == "NÃO VERIFICADO"


def test_bruto_liquido_confere_com_arquivos_existentes_e_com_o_diagnostico():
    d = ec_custos.estrategias()
    o = d["sistema_original_429_operacoes"]
    assert o["bruto_aproximado_usd"] == -135.58 and o["liquido_usd"] == -743.51
    lf1 = d["lf1"]["cenarios"]["oficial"]
    assert abs(lf1["bruto_aproximado_usd"] - (lf1["liquido_usd"] + lf1["custos_usd"])) < 0.02
    assert lf1["custo_por_nocional_bps"] == 15.0 and d["lf1"]["veredito_pre_registrado"] == "REPROVADA"


def test_custo_minimo_mensal_bate_com_viabilidade_existente():
    m = ec_custos.custo_minimo_sustentavel()
    assert m["sem_ia_paga_brl_mes"] == 136.75
    assert m["com_ia_us5_brl_mes"][0] == 161.75           # = 'teto' a câmbio 5,0 em baixa_frequencia_viabilidade.json
    assert "NÃO VERIFICADOS" in " ".join(m["premissas"])


def test_vps_tetos_lidos_do_compose_e_faixas():
    t = ec_vps.tetos_compose()
    assert sum(t.values()) == 5376 and t["postgres"] == 1536
    f = ec_vps.dimensionar()["faixas"]
    assert f["8GB"]["tetos_cabem_na_ram"] and f["4GB"]["tetos_cabem_na_ram"]
    assert f["4GB"]["soma_tetos_mb"] < f["8GB"]["soma_tetos_mb"] and f["2GB"]["soma_tetos_mb"] < f["4GB"]["soma_tetos_mb"]
    assert "NÃO RECOMENDADO" in f["2GB"]["veredito"]


def test_executar_sem_livro_marca_nao_verificado_e_sem_medicao():
    import importlib.util
    import sys
    caminho = Path(__file__).resolve().parents[1] / "research" / "homologacao" / "economia" / "executar.py"
    spec = importlib.util.spec_from_file_location("ec_executar", caminho)      # nome único: há outros executar.py em research/
    executar = importlib.util.module_from_spec(spec)
    sys.modules["ec_executar"] = executar
    spec.loader.exec_module(executar)
    d = executar.montar(None, medicao=False)
    assert d["ia"]["auditoria"].startswith("NÃO VERIFICADO") and d["orcamentos_mensais_ia"] == "NÃO VERIFICADO"
    assert "custos" in d and "vps" in d and "medicao_local" not in d


def test_sonda_do_pipeline_sem_chamada_paga():
    import ec_prompts
    r = ec_prompts.sondar()
    assert r["chamadas_ia_sem_evento_FLAT"] == 0 and r["chamadas_ia_com_evento_UP"] > 0   # provedor falso; rede proibida
