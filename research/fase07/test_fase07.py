from research.fase07 import avaliacao_decisoes as ad

H = 3_600_000


def _m(acao, hora, motivo=""):
    from datetime import datetime, timezone
    at = datetime.fromtimestamp(hora / 1000, tz=timezone.utc).isoformat()
    return {"cycle_id": f"c{hora}", "symbol": "BTCUSDT", "at": at, "decision": {"action": acao}, "motivo_wait": motivo}


def test_classifica_compra_espera_e_venda_contra_o_preco_seguinte():
    t = 100 * H
    c = {"BTCUSDT": {t - 25 * H: 100.0, t - H: 100.0, t: 101.0, t + 3 * H: 99.0}}
    r = ad.avaliar([_m("BUY", t), _m("WAIT", t, "MAGNUS desconectado"), _m("SELL", t)], c)
    buy, wait, sell = r["linhas"]
    assert buy["1h"]["classe"] == "correta" and buy["4h"]["classe"] == "incorreta" and buy["4h"]["motivo"] == "preço caiu após a compra"
    assert wait["1h"]["classe"] == "oportunidade_perdida" and wait["1h"]["motivo"] == "MAGNUS desconectado"
    assert wait["4h"]["classe"] == "protecao" and sell["4h"]["classe"] == "correta" and buy["regime"] == "lateral"


def test_sem_preco_futuro_fica_pendente_e_nao_vira_resultado():
    t = 100 * H
    r = ad.avaliar([_m("WAIT", t)], {"BTCUSDT": {t - H: 100.0}})
    assert r["linhas"][0]["1h"] == {"estado": "pendente"} and r["linhas"][0]["regime"] == "desconhecido"


def test_custo_maior_que_o_movimento_e_motivo_de_prejuizo():
    t = 100 * H
    r = ad.avaliar([_m("BUY", t)], {"BTCUSDT": {t - H: 100.0, t: 100.2}})
    assert r["linhas"][0]["1h"]["classe"] == "incorreta" and r["linhas"][0]["1h"]["motivo"] == "custos maiores que o movimento"
