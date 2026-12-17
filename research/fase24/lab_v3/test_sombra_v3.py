import csv
import json
from pathlib import Path

import numpy as np

import sombra_v3 as S

DIA = 86_400_000


def test_so_candles_fechados():
    agora = 10 * DIA
    linhas = [[8 * DIA, 1, 1, 1, 1, 1, 9 * DIA - 1, 5], [9 * DIA, 1, 1, 1, 1, 1, 10 * DIA - 1, 5], [10 * DIA, 1, 1, 1, 1, 1, 11 * DIA - 1, 5]]
    assert [k[0] for k in S.candles_fechados(linhas, agora)] == [8 * DIA, 9 * DIA]


def test_elegibilidade_igual_a_fase22():
    assert S.base_elegivel("DOGE", "USDT")
    assert not S.base_elegivel("BTC", "USDT") and not S.base_elegivel("USDC", "USDT")
    assert not S.base_elegivel("ETHUP", "USDT") and not S.base_elegivel("DOGE", "BTC")


def test_atualizar_sem_rede_acrescenta_so_o_que_falta(tmp_path):
    agora = S.DESDE + 3 * DIA + 5
    chamadas = []

    def falso(caminho):
        chamadas.append(caminho)
        if caminho == "exchangeInfo":
            return {"symbols": [{"symbol": "XUSDT", "baseAsset": "X", "quoteAsset": "USDT"},
                                {"symbol": "BTCUSDT", "baseAsset": "BTC", "quoteAsset": "USDT"}]}
        if "interval=1d" in caminho and f"startTime={S.DESDE}" in caminho:
            return [[S.DESDE + i * DIA, 1, 1, 1, 1, 1, S.DESDE + (i + 1) * DIA - 1, 7] for i in range(4)]
        return []
    r = S.atualizar(tmp_path, agora, get=falso, pausa=0)
    linhas = list(csv.reader(open(tmp_path / "1d" / "XUSDT_1d.csv")))
    assert len(linhas) == 3 and linhas[0][6] == "7"          # o 4º candle ainda não fechou
    assert not (tmp_path / "1d" / "BTCUSDT_1d.csv").exists()  # ativo examinado nunca entra
    assert r["novos"] == 1


def test_registro_encadeado_e_deteccao_de_divergencia(tmp_path):
    t = np.array([S.INICIO, S.INICIO + DIA], dtype=np.int64)
    sim = {"t": t, "res": {"H1": (np.array([1.0, 1.01]), 0, 1)}}
    c1 = S.registrar(tmp_path, sim, "a")
    assert c1["divergencias"] == [] and c1["estrategias"]["H1"]["situacao"] == "em observação"
    sim2 = {"t": np.append(t, S.INICIO + 2 * DIA), "res": {"H1": (np.array([1.0, 1.02, 1.03]), 0, 1)}}  # passado mudou
    c2 = S.registrar(tmp_path, sim2, "b")
    assert c2["divergencias"] and c2["divergencias"][0]["registrado"] == 1.01
    assert S.verificar_cadeia(tmp_path / "registro.jsonl")
    txt = (tmp_path / "registro.jsonl").read_text(encoding="utf-8").replace("1.01", "1.05", 1)
    (tmp_path / "registro.jsonl").write_text(txt, encoding="utf-8")
    assert not S.verificar_cadeia(tmp_path / "registro.jsonl")


def test_emenda2_estaveis_novas_fora(tmp_path):
    for b in ("U", "USDE", "RWUSD", "KGST", "USDSOLD"):
        assert not S.base_elegivel(b, "USDT")
    (tmp_path / "1d").mkdir(); (tmp_path / "1d" / "UUSDT_1d.csv").write_text("1,1,1,1,1,1,1\n")
    chamadas = []

    def falso(c):
        chamadas.append(c)
        return {"symbols": []} if c == "exchangeInfo" else []
    S.atualizar(tmp_path, S.DESDE + 5 * 86_400_000, get=falso, pausa=0)
    assert not any("UUSDT" in c for c in chamadas)
