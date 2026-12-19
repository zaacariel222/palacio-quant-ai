"""24-W: registro de erro e centro de treinamento. Sem dados reais."""
import dataclasses

import pytest

from palacio.aprimoramento import centro
from palacio.coletivo import diario, memoria_erros as ME
from palacio.coletivo.memoria import Memoria
from palacio.data.binance import Candle


def _erro(**k):
    base = dict(id="x1", agente="TREND", versao="v1", decidido_em="2026-12-01T00:00:00", contexto="lateral", evidencias=(("SMA10>SMA30", "2026-12-01T00:00:00"),),
                decisao="BUY", observado_em="2026-12-02T00:00:00", resultado="preço voltou", categoria="logico", causa_provavel="média cruza em lateralização",
                licao_proposta="abster-se com força baixa", teste_de_validacao="cenários laterais inéditos", risco_de_regressao="perder começo de tendência",
                reversao="invalidar a lição e voltar à v1")
    return ME.Erro(**{**base, **k})


def test_registro_exige_tudo_recusa_futuro_e_nasce_hipotese():
    mem = Memoria()
    with pytest.raises(ValueError, match="vazamento"):
        ME.registrar(mem, _erro(evidencias=(("depois", "2026-12-03T00:00:00"),)), "auditor", "2027-12-31")
    with pytest.raises(ValueError, match="obrigatórios"):
        ME.registrar(mem, _erro(reversao=""), "auditor", "2027-12-31")
    with pytest.raises(ValueError):
        ME.registrar(mem, _erro(observado_em="2026-12-01T00:00:00"), "auditor", "2027-12-31")
    assert mem.experiencias("TREND", "9999") == []
    ME.registrar(mem, _erro(), "auditor", "2027-12-31")
    assert diario.historico(mem, "TREND", "9999")["licoes"][0]["status"] == "hipotese" and diario.licoes_para_decisao(mem, "TREND", "2026-12-05") == []
    ME.registrar(mem, dataclasses.replace(_erro(), id="x2", agente="VOLUME"), "auditor", "2027-12-31")
    assert ME.coletivo(mem, "9999") == {"logico": ["TREND", "VOLUME"]} and mem.integra()


def _velas(fechos):
    return [Candle(open_time=i * 3_600_000, open=c, high=c * 1.01, low=c * 0.99, close=c, volume=1.0) for i, c in enumerate(fechos)]


def test_replay_executa_na_abertura_seguinte_cobra_custo_e_nao_ve_o_futuro():
    velas = _velas([100.0, 100.0, 110.0, 110.0])
    vistos = []

    def comprar(h):
        vistos.append(len(h))
        return "BUY"
    r = centro.reproduzir(velas, comprar)
    assert vistos == [1, 2, 3] and r["operacoes"] == 1
    assert r["liquido"] == pytest.approx(1.10 * (1 - centro.CUSTO_POR_LADO) ** 2 - 1)
    assert centro.reproduzir(velas, lambda h: "WAIT")["liquido"] == 0
    assert centro.causal(lambda s, t: "BUY" if s[t].close > s[0].close else "WAIT", velas, 2)
    assert not centro.causal(lambda s, t: "BUY" if s[t + 1].close > 200 else "WAIT", velas, 2)      # quem espia o futuro reprova
    with pytest.raises(ValueError):
        centro.reproduzir([velas[0].model_copy(update={"open_time": centro.RESERVADO})], comprar)
    lo, hi = centro.wilson(0, 1000)
    assert lo == 0 and 0.003 < hi < 0.005


def test_achados_da_auditoria_licao_nova_nao_herda_validacao_e_registro_nao_fica_pela_metade():
    mem = Memoria()
    ME.registrar(mem, _erro(), "auditor", "2027-12-31")
    mem.registrar_validacao("e-x1", "2026-12-03T00:00:00", "outro", 30, 10, 20, 0, "casos inéditos")
    mem.promover("licao-TREND-logico", "2026-12-04T00:00:00")
    ME.registrar(mem, _erro(id="x3", licao_proposta="outra lição"), "auditor", "2027-12-31")
    with pytest.raises(PermissionError):
        mem.promover("licao-TREND-logico-2", "2026-12-05T00:00:00")
    assert [r["texto"] for r in diario.licoes_para_decisao(mem, "TREND", "2026-12-06")] == ["abster-se com força baixa"]
    with pytest.raises(ValueError, match="categoria"):
        ME.registrar(mem, _erro(id="x4", categoria="inventada"), "auditor", "2027-12-31")
    ME.registrar(mem, _erro(id="x4"), "auditor", "2027-12-31")                                  # reenvio corrigido é aceito
    with pytest.raises(ValueError, match="vazamento"):
        ME.registrar(mem, _erro(id="x5", evidencias=(("depois", "2026-11-30T23:00:00-03:00"),)), "auditor", "2027-12-31")
