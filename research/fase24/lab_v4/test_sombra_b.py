import csv
import json

import numpy as np
import pytest

import sombra_b as B
from test_motor_v4 import painel

DIA = 86_400_000


def test_elegibilidade_inclui_majors_e_exclui_estaveis():
    assert B.elegivel("BTC", "USDT") and B.elegivel("SOL", "USDT")
    assert not B.elegivel("USDC", "USDT") and not B.elegivel("BTCUP", "USDT") and not B.elegivel("ETH", "BTC")


def test_congelamento_barra_mudanca(tmp_path):
    arq = tmp_path / "o.json"
    arq.write_text(json.dumps({"configuracao": B.configuracao_atual()}), encoding="utf-8")
    B.conferir_congelamento(arq)
    alt = B.configuracao_atual(); alt["M"] = 100
    arq.write_text(json.dumps({"configuracao": alt}), encoding="utf-8")
    with pytest.raises(SystemExit):
        B.conferir_congelamento(arq)


def test_atualizar_sem_rede(tmp_path):
    agora = B.S3.DESDE + 3 * DIA + 5

    def falso(c):
        if c == "exchangeInfo":
            return {"symbols": [{"symbol": "BTCUSDT", "baseAsset": "BTC", "quoteAsset": "USDT"},
                                {"symbol": "USDCUSDT", "baseAsset": "USDC", "quoteAsset": "USDT"}]}
        if f"startTime={B.S3.DESDE}" in c:
            return [[B.S3.DESDE + i * DIA, 1, 1, 1, 1, 1, B.S3.DESDE + (i + 1) * DIA - 1, 9] for i in range(4)]
        return []
    B.atualizar(tmp_path, agora, get=falso, pausa=0)
    assert len(list(csv.reader(open(tmp_path / "d1" / "BTCUSDT_1d.csv")))) == 3
    assert not (tmp_path / "d1" / "USDCUSDT_1d.csv").exists()


def test_cadeia_e_divergencia(tmp_path):
    arq = tmp_path / "r.jsonl"; linhas = []
    B.gravar(arq, linhas, {"tipo": "dia", "dia": "2027-01-11", "patrimonio": 1.0})
    B.gravar(arq, linhas, {"tipo": "dia", "dia": "2027-01-12", "patrimonio": 1.01})
    assert B.verificar_cadeia(arq)
    arq.write_text(arq.read_text(encoding="utf-8").replace("1.01", "1.02"), encoding="utf-8")
    assert not B.verificar_cadeia(arq)


def test_motivos_de_caixa():
    d = {"teto_regime": 0.0, "risco": {"pico": 1.0, "disjuntor_desde": None, "meia_ate": None}, "patrimonio": 1.0,
         "alvo_sinal": {}, "alvo_final": {}}
    m = B.motivos(d, False, 0.3, False)
    assert any("regime adverso" in x for x in m) and any("nenhum dos 20" in x for x in m) and any("semanal" in x for x in m)


def test_diario_do_motor_bate_com_custos():
    import motor_v4 as V
    p = painel(T=300); cx = V.Contexto(p); cx.teto[:] = 1.0
    S = np.zeros(p.c.shape); S[150:200, 3] = 0.2; S[160:, 5] = 0.2
    diario = []
    V.simular(cx, S, 100, usar_risco=False, diario=diario)
    assert len(diario) == 200 and diario[51]["execucoes"][0]["lado"] == "compra"
    # identidade: patrimônio final = 1 + soma dos ganhos de preço − custos (aproximação por diferença com custo zero)
    sem = V.simular(cx, S, 100, usar_risco=False, custo=0.0)["patrimonio"][-1]
    assert diario[-1]["patrimonio"] < sem and sum(d["custos"] for d in diario) > 0
