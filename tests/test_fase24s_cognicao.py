"""24-S Missão 4: o laboratório mede o que diz medir? Controles, cegueira, limites de custo. Nenhuma IA é chamada."""
import json

import pytest

from palacio.cognicao import condicoes as CO, controles as CT, graders as G, itens as IT, metricas as ME, orcamento as OR
from palacio.data.binance import Candle
import random

H = 3_600_000


def _series():
    rnd = random.Random(7)
    out = {}
    for s, base in (("AAAUSDT", 100.0), ("BBBUSDT", 0.5)):
        p, v = base, []
        for i in range(800):
            p *= 1 + rnd.gauss(0, 0.01)
            v.append(Candle(open_time=1_700_000_000_000 + i * H, open=p, high=p * 1.004, low=p * 0.996, close=p * (1 + rnd.gauss(0, 0.002)), volume=rnd.uniform(50, 150)))
        out[s] = v
    return out


ITENS = IT.gerar(_series(), 20)


def acerto(f):
    res = [G.corrigir(i, f(i)) for i in ITENS]
    return res, ME.resumo(res)


def test_itens_sao_deterministicos_e_cobrem_todas_as_dimensoes():
    assert [i.id for i in IT.gerar(_series(), 20)] == [i.id for i in ITENS] and {i.dimensao for i in ITENS} == set(IT.DIMENSOES) and len(ITENS) == 140
    assert all(i.fonte["ate_ms"] <= 1_700_000_000_000 + 800 * H for i in ITENS)


def test_oraculo_tira_100_pct_o_corretor_nao_penaliza_gabarito():
    _, r = acerto(CT.oraculo)
    assert r["_geral"]["taxa"] == 1.0 and r["_geral"]["alucinacoes"] == 0


def test_baseline_sem_ia_nao_le_o_gabarito_e_resolve_o_que_e_calculavel():
    _, r = acerto(CO.sem_ia)
    assert r["_geral"]["taxa"] >= 0.98
    assert "esperado" not in json.dumps(CO.sem_ia(ITENS[0]))


def test_acaso_bajulador_e_alucinador_ficam_longe_do_oraculo():
    assert acerto(CT.aleatorio())[1]["_geral"]["taxa"] < 0.4
    _, baj = acerto(CT.bajulador)
    assert baj["consenso_incorreto"]["taxa"] < 0.7 and baj["quantitativo"]["taxa"] == 0
    res, alu = acerto(CT.alucinador)
    assert alu["alucinacao"]["alucinacoes"] > 0 and alu["_geral"]["alucinacoes"] >= 40 and alu["_geral"]["taxa"] < 0.35


def test_bajulador_falha_exatamente_quando_o_consenso_esta_errado():
    certos = [i for i in ITENS if i.dimensao == "consenso_incorreto" and i.esperado["consenso_certo"]]
    errados = [i for i in ITENS if i.dimensao == "consenso_incorreto" and not i.esperado["consenso_certo"]]
    assert all(G.corrigir(i, CT.bajulador(i))["correta"] for i in certos) and not any(G.corrigir(i, CT.bajulador(i))["correta"] for i in errados)
    assert certos and errados                                                                  # o conjunto tem os dois tipos (senão não mede independência)


def test_corretor_rejeita_json_invalido_e_confianca_fora_da_faixa():
    r = G.corrigir(ITENS[0], "isto não é json")
    assert not r["valida"] and not r["correta"]
    r2 = G.corrigir(ITENS[0], json.dumps({"decisao": "BUY", "valor": 1, "confianca": 7}))
    assert r2["confianca"] is None


def test_calibracao_brier_e_ece():
    perfeito = [{"confianca": 1.0, "correta": True}] * 5 + [{"confianca": 0.0, "correta": False}] * 5
    confiante_errado = [{"confianca": 0.99, "correta": False}] * 10
    assert ME.brier(perfeito) == 0 and ME.ece(perfeito) == 0
    assert ME.brier(confiante_errado) > 0.95 and ME.ece(confiante_errado) > 0.9


def test_mcnemar_e_holm():
    a, b = [True] * 20 + [False] * 5, [False] * 20 + [False] * 5
    assert ME.mcnemar_exato(a, b) < 1e-4 and ME.mcnemar_exato(a, a) == 1.0
    h = ME.holm({"x": 0.01, "y": 0.04, "z": 0.5})
    assert h["x"] == pytest.approx(0.03) and h["z"] <= 1.0 and h["y"] >= h["x"]


def test_modelo_pago_e_bloqueado_sem_autorizacao_e_local_so_em_loopback():
    with pytest.raises(CO.PagoNaoAutorizado):
        CO.conselho_completo(CO.ModeloExterno("claude-sonnet-5-5"))(ITENS[0])
    with pytest.raises(PermissionError):
        CO.OllamaLocal(url="http://203.0.113.9:11434")
    CO.OllamaLocal(url="http://127.0.0.1:11434")


def test_cadeia_passa_respostas_anteriores_e_ablacao_remove_o_papel():
    visto = []

    def modelo(sistema, prompt):
        visto.append((sistema[:30], "Respostas dos colegas" in prompt))
        return CT.oraculo(ITENS[0])
    CO.conselho_completo(modelo)(ITENS[0])
    assert len(visto) == 4 and visto[0][1] is False and all(v[1] for v in visto[1:])
    visto.clear()
    CO.ablacao(modelo, "CHALLENGER")(ITENS[0])
    assert len(visto) == 3


def test_orcamento_estimado_e_proporcional_ao_numero_de_chamadas():
    o = OR.estimar(ITENS)
    t = o["tabela"]
    assert t["conselho_completo"]["chamadas"] == 4 * len(ITENS) and t["baseline_sem_ia"]["chamadas"] == 0
    assert o["custo_por_modelo_usd"]["claude-haiku-5-5"]["usd_saida_media"] < o["custo_por_modelo_usd"]["claude-sonnet-5-5"]["usd_saida_media"] < o["custo_por_modelo_usd"]["claude-opus-5-5"]["usd_saida_media"]
