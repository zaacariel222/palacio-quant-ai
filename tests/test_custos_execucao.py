"""Testes deterministicos da analise de custos de execucao (sem rede)."""
import json
import math
import sys
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "homologacao" / "custos"))
import analisar_custos as ac  # noqa: E402
import coletar_livro as cl  # noqa: E402

BIDS = [["99.99", "1"], ["99.98", "2"], ["99.90", "10"]]
ASKS = [["100.01", "1"], ["100.02", "2"], ["100.10", "10"]]


def test_spread_bps():
    b, a = ac.limpar_lado(BIDS, "bid"), ac.limpar_lado(ASKS, "ask")
    assert ac.spread_bps(b, a) == pytest.approx(0.02 / 100 * 1e4, rel=1e-6)


def test_varredura_exata():
    a = ac.limpar_lado(ASKS, "ask")
    r = ac.varredura(a, 100.01 + 100.02)  # consome 2 niveis: 1 e 1 (de 2) -> qtd 2 ... nivel1 total 100.01
    assert r["completo"] and r["preenchido_usdt"] == pytest.approx(200.03)
    assert r["preco_medio"] == pytest.approx(200.03 / (1 + 100.02 / 100.02))


def test_slippage_buy_sell_sinais():
    b, a = ac.limpar_lado(BIDS, "bid"), ac.limpar_lado(ASKS, "ask")
    s = ac.slippage_ordem(b, a, 500, "buy")
    assert s["vs_toque_bps"] > 0 and s["vs_meio_bps"] > s["vs_toque_bps"]
    s2 = ac.slippage_ordem(b, a, 500, "sell")
    assert s2["vs_toque_bps"] > 0


def test_slippage_pequeno_so_toque():
    b, a = ac.limpar_lado(BIDS, "bid"), ac.limpar_lado(ASKS, "ask")
    s = ac.slippage_ordem(b, a, 50, "buy")
    assert s["vs_toque_bps"] == pytest.approx(0)
    assert s["vs_meio_bps"] == pytest.approx(1.0, rel=1e-3)  # meio spread = 1 bps


def test_livro_insuficiente_marca_incompleto():
    a = ac.limpar_lado(ASKS, "ask")
    r = ac.varredura(a, 1e6)
    assert not r["completo"]


def test_profundidade_censurada_e_completa():
    b = ac.limpar_lado(BIDS, "bid")
    v, completo = ac.profundidade_usdt(b, 100.0, 0.05, "bid")  # limite 99.95
    assert completo and v == pytest.approx(99.99 + 2 * 99.98)
    v2, c2 = ac.profundidade_usdt(b, 100.0, 5, "bid")
    assert not c2


def test_livro_vazio_e_nan():
    assert ac.resumo_livro([], []) is None
    assert ac.resumo_livro([["nan", "1"]], [["inf", "1"]]) is None
    assert ac.varredura([], 100) is None
    assert ac.limpar_lado([["x", 1], [-1, 2], [1, 0], None, ["5", "1"]], "bid") == [(5.0, 1.0)]
    assert ac.spread_bps([(101, 1)], [(100, 1)]) is None  # cruzado


def test_resumo_e_agregacao():
    r = ac.resumo_livro(BIDS, ASKS)
    am = [{"simbolo": "X", "hora_utc": 3, "dia_semana": 1, "resumo": r}] * 3 + [{"simbolo": "X", "hora_utc": 4, "dia_semana": 1, "resumo": None}]
    ag = ac.agregar_amostras(am)["X"]
    assert ag["n"] == 3 and ag["por_hora_utc"]["3"]["n"] == 3
    assert ag["spread_bps"]["mediana"] == pytest.approx(2.0, rel=1e-3)


def test_corwin_schultz_nao_negativo_e_constante():
    ks = [(i * 3600000, 100, 101, 99, 100, 1) for i in range(50)]
    cs = ac.corwin_schultz(ks)
    assert all(s >= 0 and math.isfinite(s) for _, s in cs)


def test_roll_zero_sem_covariancia_negativa():
    closes = [100 * (1.01 ** i) for i in range(30)]
    assert ac.roll_spread(closes) == 0.0 or ac.roll_spread(closes) >= 0


def test_ler_klines_corta_data(tmp_path):
    p = tmp_path / "k.csv"
    p.write_text(f"1735689600000,1,2,1,2,5\n{ac.DATA_CORTE_MS},1,2,1,2,5\nlixo\n")
    assert len(ac.ler_klines(p)) == 1


# ---- coletor ----
def test_coletor_so_get_e_hosts_permitidos():
    assert cl.METODO == "GET"
    cl.validar_url("https://api.binance.com/api/v3/depth?symbol=BTCUSDT&limit=5000")
    for ruim in ["http://api.binance.com/api/v3/depth?symbol=BTCUSDT",
                 "https://evil.example/api/v3/depth?symbol=BTCUSDT",
                 "https://api.binance.com/api/v3/order?symbol=BTCUSDT",
                 "https://api.binance.com/api/v3/depth?symbol=DOGEUSDT",
                 "https://api.binance.com/api/v3/depth?symbol=BTCUSDT&signature=abc"]:
        with pytest.raises(ValueError):
            cl.validar_url(ruim)


class _Resp:
    def __init__(self, d): self.d = d
    def read(self): return json.dumps(self.d).encode()
    def __enter__(self): return self
    def __exit__(self, *a): return False


def test_coletor_respeita_teto_e_metodo(tmp_path):
    vistos = []
    def abrir(req, timeout=0):
        vistos.append((req.get_method(), req.full_url, dict(req.header_items())))
        return _Resp({"bids": BIDS, "asks": ASKS})
    c = cl.Cliente(5, abrir=abrir, dormir=lambda s: None)
    r = cl.coletar(["BTCUSDT", "ETHUSDT"], 10**9, 1, 5, tmp_path / "o.jsonl", cliente=c, dormir=lambda s: None)
    assert r["motivo_fim"] == "teto_requisicoes" and len(vistos) == 5
    assert all(m == "GET" for m, _, _ in vistos)
    assert not any("authorization" in k.lower() or "x-mbx" in k.lower() for _, _, h in vistos for k in h)
    linhas = (tmp_path / "o.jsonl").read_text().splitlines()
    assert len(linhas) == 5 and "99.99" not in "".join(linhas)  # sem precos


def test_coletor_para_em_418(tmp_path):
    def abrir(req, timeout=0):
        raise urllib.error.HTTPError(req.full_url, 418, "ban", {"Retry-After": "10"}, None)
    c = cl.Cliente(10, abrir=abrir, dormir=lambda s: None)
    r = cl.coletar(["BTCUSDT"], 10**9, 1, 10, tmp_path / "o.jsonl", cliente=c, dormir=lambda s: None)
    assert r["motivo_fim"] == "418" and c.n_req == 1


def test_coletor_backoff_429_e_tempo(tmp_path):
    esperas = []
    n = {"i": 0}
    def abrir(req, timeout=0):
        n["i"] += 1
        if n["i"] == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "x", {"Retry-After": "7"}, None)
        return _Resp({"bids": BIDS, "asks": ASKS})
    c = cl.Cliente(10, abrir=abrir, dormir=esperas.append)
    assert c.get_json("https://api.binance.com/api/v3/depth?symbol=BTCUSDT&limit=5") is not None
    assert 7.0 in esperas
    # teto de tempo
    t = {"v": 0.0}
    def rel(): t["v"] += 1; return t["v"]
    r = cl.coletar(["BTCUSDT"], 5, 1, 100, tmp_path / "p.jsonl", cliente=cl.Cliente(100, abrir=lambda r_, timeout=0: _Resp({"bids": BIDS, "asks": ASKS}), dormir=lambda s: None, relogio=rel), dormir=lambda s: None, relogio=rel)
    assert r["motivo_fim"] == "tempo"
