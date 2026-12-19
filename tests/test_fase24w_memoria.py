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
    assert centro.causal(lambda h: "BUY" if h[-1].close > h[0].close else "WAIT", velas, 2)
    with pytest.raises(ValueError):
        centro.reproduzir([velas[0].model_copy(update={"open_time": centro.RESERVADO})], comprar)
    lo, hi = centro.wilson(0, 1000)
    assert lo == 0 and 0.003 < hi < 0.005
