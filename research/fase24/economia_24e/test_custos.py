import pytest

import custos as E


def test_custos_fixos_e_ida_e_volta():
    assert E.custo_fixo_brl_mes() == pytest.approx(108.99 + 333.08 / 12)
    assert E.custo_ida_e_volta() == pytest.approx(0.003)


def test_ponto_de_equilibrio_conhecido():
    prem = {**E.PREMISSAS, "vps_brl_mes": 100.0, "dominio_brl_ano": 0.0}
    r = E.ponto_de_equilibrio(10_000, operacoes_mes=10, ia_usd_mes=2.0, cambio_brl_por_usd=5.0, fracao_por_operacao=0.5, prem=prem)
    # fixo = 100 + 2×5 = 110 → 1,1%; negociação = 10 × 0,3% × 0,5 = 1,5%
    assert r["parcela_infra_pct_mes"] == pytest.approx(1.1)
    assert r["parcela_negociacao_pct_mes"] == pytest.approx(1.5)
    assert r["retorno_bruto_necessario_pct_mes"] == pytest.approx(2.6)


def test_custos_unitarios_sem_operacao_nao_divide_por_zero():
    reun = [{"acao": "WAIT", "ia_usd": "0.01"}, {"acao": "WAIT", "ia_usd": "0"}]
    cham = [{"usd": 0.01}, {"usd": 0.03}]
    u = E.custos_unitarios(reun, cham, 0)
    assert u["usd_por_reuniao"] == pytest.approx(0.02)
    assert str(u["usd_por_operacao"]).startswith("indefinido")
    assert u["reunioes_com_ia"] == 1


def test_agregacao_por_agente_e_dia():
    cham = [{"agent": "A", "day": "d1", "usd": 0.1, "tokens": 10, "status": "ok", "model": "m"},
            {"agent": "A", "day": "d2", "usd": 0.3, "tokens": 30, "status": "erro", "model": "m"},
            {"agent": "B", "day": "d2", "usd": 0.05, "tokens": 5, "status": "ok", "model": "n"}]
    ia = E.ia_por_agente(cham)
    assert ia["A"]["usd"] == pytest.approx(0.4) and ia["A"]["falhas"] == 1 and ia["A"]["usd_por_chamada"] == pytest.approx(0.2)
    dia = E.ia_por_dia(cham)
    assert dia == {"d1": pytest.approx(0.1), "d2": pytest.approx(0.35)}
    assert E.projecao_ia_mensal(dia) == pytest.approx(30 * 0.225)


def test_contribuicao_e_retorno_futuro():
    h = 3_600_000
    t0 = 1_800_000_000 // 3600 * 3600 * 1000   # hora cheia
    from datetime import datetime, timezone
    at = datetime.fromtimestamp((t0 + h) / 1000, tz=timezone.utc).isoformat()
    candles = {"X": {t0: 100.0, t0 + 24 * h: 110.0}}
    assert E.retorno_futuro(candles, "X", at) == pytest.approx(0.10)
    reun = [{"symbol": "X", "at": at, "contrib": {"T": {"sinal": "BUY", "modo": "calculo", "objecoes": 0},
                                                  "V": {"sinal": "WAIT", "modo": "calculo", "objecoes": 1},
                                                  "Z": {"sinal": "WAIT", "modo": "ia", "objecoes": 0}}}]
    c = E.contribuicao_agentes(reun, candles, {"Z": {"usd": 0.2}})
    assert c["T"]["acerto_direcional_24h_pct"] == 100.0 and c["T"]["contribuicao_mensuravel"] == "amostra insuficiente"
    assert c["V"]["retorno_medio_24h_quando_objetou_pct"] == pytest.approx(10.0) and c["V"]["contribuicao_mensuravel"] == "só objeções"
    assert c["Z"]["contribuicao_mensuravel"].startswith("nenhuma") and c["Z"]["custo_ia_usd"] == 0.2
