"""Infraestrutura prospectiva (protocolo congelado, coletor manual, avaliador): dados sintéticos e rede mockada.
Nenhuma rede real, nenhum dado real."""
import hashlib
import json
import math
import random
import sys
from pathlib import Path
from statistics import NormalDist

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/homologacao/baixa_frequencia"))
sys.path.insert(0, str(ROOT / "research/homologacao/rentabilidade_m5"))
sys.path.insert(0, str(ROOT / "research/homologacao/prospectivo"))
import bf_estrategias as E  # noqa: E402
import m5_estrategias as S  # noqa: E402
import pr_avaliador as AV  # noqa: E402
import pr_coletor as CO  # noqa: E402
import pr_spec as SP  # noqa: E402

DIA = 86_400_000
INICIO = 1_797_379_200_000                 # 2026-12-16 00:00 UTC
FUTURO = INICIO + 400 * DIA                # "agora" simulado, bem depois de todos os candles sintéticos


def candles(n, semente=1, simbolos=("BTCUSDT", "ETHUSDT"), t0=INICIO):
    out = []
    for k, s in enumerate(simbolos):
        rng = random.Random(semente + k)
        p = 100.0 * (1 + k)
        for i in range(n):
            ab = p
            p = ab * (1 + 0.0005 + rng.gauss(0, 0.03))
            out.append({"symbol": s, "open_time": t0 + i * DIA, "open": ab, "high": max(ab, p) * 1.01, "low": min(ab, p) * 0.99, "close": p,
                        "volume": 1000.0 * (1 + rng.random())})
    out.sort(key=lambda c: (c["open_time"], c["symbol"]))
    return out


def arq(tmp_path):
    return tmp_path / "candles_prospectivos.jsonl"


# ---------------------------------------------------------------- coletor: data de início, cadeia, adulteração
def test_inicio_e_16_12_2026_utc():
    assert CO.INICIO_MS == INICIO and CO.DIA == DIA


def test_recusa_dado_anterior_a_data_de_inicio(tmp_path):
    ruim = candles(1, t0=INICIO - DIA)
    with pytest.raises(CO.ErroAnterior):
        CO.anexar(arq(tmp_path), ruim, FUTURO)
    assert not arq(tmp_path).exists() or arq(tmp_path).read_text() == ""


def test_anexa_e_encadeia(tmp_path):
    r = CO.anexar(arq(tmp_path), candles(5), FUTURO)
    assert r == {"novos": 10, "repetidos": 0}
    assert CO.verificar_cadeia(arq(tmp_path)) == 10
    linhas = [json.loads(x) for x in arq(tmp_path).read_text().splitlines()]
    assert linhas[0]["prev_hash"] == "0" * 64 and linhas[1]["prev_hash"] == linhas[0]["hash"]


def test_idempotente_mesmo_dado_nao_duplica(tmp_path):
    CO.anexar(arq(tmp_path), candles(5), FUTURO)
    antes = arq(tmp_path).read_bytes()
    r = CO.anexar(arq(tmp_path), candles(5), FUTURO)
    assert r == {"novos": 0, "repetidos": 10} and arq(tmp_path).read_bytes() == antes


def test_detecta_dado_ja_gravado_diferente(tmp_path):
    CO.anexar(arq(tmp_path), candles(5), FUTURO)
    antes = arq(tmp_path).read_bytes()
    mexido = candles(5)
    mexido[3]["close"] *= 1.0001
    with pytest.raises(CO.ErroAdulteracao):
        CO.anexar(arq(tmp_path), mexido, FUTURO)
    assert arq(tmp_path).read_bytes() == antes


def test_detecta_adulteracao_do_arquivo(tmp_path):
    CO.anexar(arq(tmp_path), candles(6), FUTURO)
    linhas = arq(tmp_path).read_text().splitlines()
    r = json.loads(linhas[4]); r["close"] = r["close"] * 2
    linhas[4] = json.dumps(r, sort_keys=True)
    arq(tmp_path).write_text("\n".join(linhas) + "\n")
    with pytest.raises(CO.ErroCadeia):
        CO.verificar_cadeia(arq(tmp_path))
    with pytest.raises(CO.ErroCadeia):
        CO.anexar(arq(tmp_path), candles(7), FUTURO)


def test_detecta_remocao_de_linha(tmp_path):
    CO.anexar(arq(tmp_path), candles(6), FUTURO)
    linhas = arq(tmp_path).read_text().splitlines()
    del linhas[3]
    arq(tmp_path).write_text("\n".join(linhas) + "\n")
    with pytest.raises(CO.ErroCadeia):
        CO.verificar_cadeia(arq(tmp_path))


def test_recusa_lacuna_e_primeiro_candle_depois_do_inicio(tmp_path):
    c = [x for x in candles(5) if x["open_time"] != INICIO + 2 * DIA]
    with pytest.raises(CO.ErroLacuna):
        CO.anexar(arq(tmp_path), c, FUTURO)
    with pytest.raises(CO.ErroLacuna):
        CO.anexar(arq(tmp_path), candles(3, t0=INICIO + DIA), FUTURO)


def test_recusa_candle_nao_fechado(tmp_path):
    c = candles(3)
    agora = INICIO + 2 * DIA + 1                 # o candle do dia 2 ainda está aberto
    with pytest.raises(CO.ErroNaoFechado):
        CO.anexar(arq(tmp_path), c, agora)


def test_lote_invalido_nao_grava_nada(tmp_path):
    CO.anexar(arq(tmp_path), candles(3), FUTURO)
    antes = arq(tmp_path).read_bytes()
    lote = candles(6)
    lote[-1]["open_time"] -= 10 * DIA            # ruim no fim do lote
    with pytest.raises(CO.ErroColeta):
        CO.anexar(arq(tmp_path), lote, FUTURO)
    assert arq(tmp_path).read_bytes() == antes


# ---------------------------------------------------------------- coletor: rede mockada, limites
def klines_de(serie, symbol):
    def f(u):
        assert u.startswith("https://data-api.binance.vision/api/v3/klines?")
        q = dict(p.split("=") for p in u.split("?")[1].split("&"))
        assert q["symbol"] == symbol and q["interval"] == "1d" and int(q["limit"]) <= 1000
        ini = int(q["startTime"])
        assert ini >= INICIO
        return [[c["open_time"], str(c["open"]), str(c["high"]), str(c["low"]), str(c["close"]), str(c["volume"]), c["open_time"] + DIA - 1, "0", 0, "0", "0", "0"]
                for c in serie if c["symbol"] == symbol and c["open_time"] >= ini]
    return f


def fetch_mock(serie):
    fs = {s: klines_de(serie, s) for s in ("BTCUSDT", "ETHUSDT")}
    chamadas = []

    def fetch(u):
        chamadas.append(u)
        return fs[u.split("symbol=")[1].split("&")[0]](u)
    return fetch, chamadas


def test_coletar_rede_mockada_anexa_so_fechados_e_respeita_ritmo(tmp_path):
    serie = candles(10)
    agora = INICIO + 8 * DIA + 5000                # candles dos dias 0..7 fechados; 8 e 9 ainda abertos
    fetch, chamadas = fetch_mock(serie)
    dormiu = []
    r = CO.coletar(arq(tmp_path), fetch=fetch, agora_ms=agora, dormir=dormiu.append)
    assert r["novos"] == 16 and CO.verificar_cadeia(arq(tmp_path)) == 16
    assert len(chamadas) == 2 and all(x >= 1.0 for x in dormiu)       # 1 requisição por símbolo, ritmo <= 1/s
    assert f"startTime={INICIO}" in chamadas[0]
    # segunda execução: só pede o que falta e não duplica
    fetch2, chamadas2 = fetch_mock(serie)
    r2 = CO.coletar(arq(tmp_path), fetch=fetch2, agora_ms=INICIO + 10 * DIA + 10, dormir=lambda s: None)
    assert r2["novos"] == 4 and f"startTime={INICIO + 8 * DIA}" in chamadas2[0]


def test_coletar_valida_url_e_limita_requisicoes():
    for ruim in ("https://evil.example/api/v3/klines?x=1", "http://data-api.binance.vision/api/v3/klines?x=1",
                 "https://data-api.binance.vision/api/v3/order?x=1", "https://api.binance.com/api/v3/klines?x=1"):
        with pytest.raises(CO.ErroColeta):
            CO.validar_url(ruim)
    assert CO.MAX_REQUISICOES <= 10


def test_rede_falhando_nao_grava_e_nao_repete(tmp_path):
    chamadas = []

    def fetch(u):
        chamadas.append(u)
        raise OSError("sem rede")

    with pytest.raises(CO.ErroColeta):
        CO.coletar(arq(tmp_path), fetch=fetch, agora_ms=FUTURO, dormir=lambda s: None)
    assert len(chamadas) == 1 and (not arq(tmp_path).exists() or arq(tmp_path).read_text() == "")


def test_cli_so_roda_com_confirmacao_manual_e_nunca_na_vps(tmp_path, monkeypatch):
    usou = []
    monkeypatch.setattr(CO, "coletar", lambda *a, **k: usou.append(1) or {"novos": 0})
    assert CO.main(["--arquivo", str(arq(tmp_path))], entrada=lambda _: "nao") != 0 and not usou
    monkeypatch.setenv("PALACIO_AMBIENTE", "vps")
    assert CO.main(["--arquivo", str(arq(tmp_path))], entrada=lambda _: "CONFIRMO") != 0 and not usou
    monkeypatch.delenv("PALACIO_AMBIENTE")
    assert CO.main(["--arquivo", str(arq(tmp_path))], entrada=lambda _: "CONFIRMO") == 0 and usou == [1]


def test_cli_nao_interativo_falha(tmp_path):
    def sem_tty(_):
        raise EOFError
    assert CO.main(["--arquivo", str(arq(tmp_path))], entrada=sem_tty) != 0


# ---------------------------------------------------------------- protocolo congelado
def test_hash_do_protocolo_confere():
    SP.carregar_protocolo()                                         # levanta se o hash divergir
    esperado = SP.ARQ_HASH.read_text().split()[0]
    assert esperado == hashlib.sha256(SP.ARQ_JSON.read_bytes()).hexdigest()


def test_protocolo_alterado_e_detectado(tmp_path):
    cp = tmp_path / "p.json"
    cp.write_bytes(SP.ARQ_JSON.read_bytes().replace(b'"alpha_familia": 0.05', b'"alpha_familia": 0.10'))
    with pytest.raises(SP.ErroProtocoloAlterado):
        SP.carregar_protocolo(cp, SP.ARQ_HASH)


def test_parametros_congelados_batem_com_o_codigo():
    p = SP.carregar_protocolo()
    e = p["estrategias"]
    assert e["H-LF1"]["parametros"] == {"janela_momentum": E.JANELA_MOM}
    assert e["H-LF2"]["parametros"] == {"janela_momentum": E.JANELA_MOM, "janela_vol": E.JANELA_VOL, "alvo_vol": E.ALVO_VOL, "banda": E.BANDA_LF2}
    assert e["H-LF3"]["parametros"] == {"janela_momentum": E.JANELA_MOM, "histerese": E.HISTERESE_LF3}
    assert e["M5-2"]["parametros"] == {"janela": S.JANELA_VWM}
    assert e["M5-3"]["parametros"] == {"janela_momentum": S.JANELA_MOM, "janela_reversao": S.JANELA_REV, "peso_momentum": 0.5, "peso_reversao": 0.5}
    assert p["janela"]["inicio_open_time_ms"] == CO.INICIO_MS and p["janela"]["inicio_utc"] == "2026-12-16T00:00:00Z"
    assert p["acompanhamento_dias_de_simulacao"] == [30, 60, 90] and p["janela"]["aquecimento_dias"] == AV.AQUECIMENTO == 30
    assert p["estatistica"]["semente"] == 20261222 and p["estatistica"]["n_testes_sharpe_deflacionado"] == [154, 300]


def test_protocolo_tem_advertencia_e_poder_em_cada_ponto():
    p = SP.carregar_protocolo()
    assert "NÃO são evidência estatística suficiente" in p["advertencia"]
    pw = p["poder"]["pontos"]
    assert [x["dias"] for x in pw] == [30, 60, 90]
    for x in pw:
        assert set(x["poder_por_sharpe_verdadeiro"]) == {"0.5", "1.0", "2.0", "3.0"}
    assert pw[0]["poder_por_sharpe_verdadeiro"]["1.0"] < pw[2]["poder_por_sharpe_verdadeiro"]["1.0"] < 0.2     # Sharpe 1 em 90 d: poder baixíssimo
    assert p["poder"]["premissas"]


def test_calculo_de_poder_confere_com_formula_fechada():
    z = NormalDist().inv_cdf(1 - 0.05 / 6)
    esperado = 1 - NormalDist().cdf(z - 2.0 * math.sqrt(90 / 365))
    assert AV.poder(2.0, 90, 0.05 / 6) == pytest.approx(esperado, rel=1e-12)
    assert AV.poder(1.0, 30, 0.05 / 6) < AV.poder(1.0, 90, 0.05 / 6) < AV.poder(3.0, 90, 0.05 / 6)
    assert AV.sharpe_minimo_detectavel(90, 0.05 / 6, 0.8) > 2.0


def test_protocolo_lista_criterios_benchmarks_risco_e_estatistica():
    p = SP.carregar_protocolo()
    assert len(p["criterios_aprovacao"]["confirmatorio"]) >= 6 and p["criterios_aprovacao"]["dias_minimos_confirmatorio"] >= 365
    assert set(p["benchmarks"]) >= {"caixa", "bh_50_50", "bh_exposicao_equivalente", "controle_aleatorio_giro"}
    assert p["regras_de_risco"]["alavancagem"] == 0 and p["regras_de_risco"]["dinheiro_real"] is False
    assert p["estatistica"]["bootstrap"]["reamostragens"] == 5000 and p["estatistica"]["holm_testes"] == 6


# ---------------------------------------------------------------- avaliador
def arquivo_com(tmp_path, n):
    CO.anexar(arq(tmp_path), candles(n), FUTURO)
    return arq(tmp_path)


def test_sem_dados_suficientes_nao_calcula(tmp_path):
    a = arquivo_com(tmp_path, 20)
    r = AV.avaliar(a, n_controle=20, B=100)
    for k in ("30", "60", "90"):
        assert r["pontos"][k]["estado"] == "dados insuficientes"
        assert "estrategias" not in r["pontos"][k] and "retorno_liquido_pct" not in json.dumps(r["pontos"][k])
        assert r["pontos"][k]["dias_de_simulacao_disponiveis"] == 0


def test_so_calcula_o_ponto_cujo_periodo_foi_atingido(tmp_path):
    a = arquivo_com(tmp_path, 61)                 # 30 de aquecimento + 30 de simulação + 1 (n = k+1 dias de janela)
    r = AV.avaliar(a, n_controle=20, B=100)
    assert r["pontos"]["30"]["estado"] == "calculado" and r["pontos"]["60"]["estado"] == "dados insuficientes" and r["pontos"]["90"]["estado"] == "dados insuficientes"
    # um candle a menos: ainda insuficiente
    d = tmp_path / "menos"; d.mkdir()
    CO.anexar(arq(d), candles(60), FUTURO)
    assert AV.avaliar(arq(d), n_controle=20, B=100)["pontos"]["30"]["estado"] == "dados insuficientes"


def test_ponto_30_nao_depende_de_dados_posteriores(tmp_path):
    a61 = arquivo_com(tmp_path, 61)
    d = tmp_path / "longo"; d.mkdir()
    CO.anexar(arq(d), candles(200), FUTURO)
    r1 = AV.avaliar(a61, n_controle=20, B=100)["pontos"]["30"]
    r2 = AV.avaliar(arq(d), n_controle=20, B=100)["pontos"]["30"]
    assert json.dumps(r1, sort_keys=True) == json.dumps(r2, sort_keys=True)


def test_relatorio_tem_estrategias_benchmarks_advertencia_e_veredito_inconclusivo(tmp_path):
    r = AV.avaliar(arquivo_com(tmp_path, 125), n_controle=20, B=100)
    p = r["pontos"]["90"]
    assert p["estado"] == "calculado"
    assert set(p["estrategias"]) == {"H-LF1", "H-LF2", "H-LF3", "M5-2", "M5-3"}
    assert set(p["benchmarks"]) >= {"caixa", "bh_50_50"}
    assert "NÃO é evidência estatística suficiente" in p["advertencia"]
    for h, x in p["estrategias"].items():
        assert x["veredito"] in ("INCONCLUSIVO (ponto de acompanhamento; amostra insuficiente)", "SINAL DE REPROVAÇÃO PRECOCE")
        assert "poder_aproximado_sharpe_1" in x
    assert r["m5_4"].startswith("NÃO AVALIADO")


def test_avaliador_detecta_arquivo_adulterado(tmp_path):
    a = arquivo_com(tmp_path, 70)
    linhas = a.read_text().splitlines()
    r = json.loads(linhas[10]); r["close"] += 1
    linhas[10] = json.dumps(r, sort_keys=True)
    a.write_text("\n".join(linhas) + "\n")
    with pytest.raises(CO.ErroCadeia):
        AV.avaliar(a, n_controle=10, B=50)


def test_avaliador_so_usa_o_arquivo(tmp_path, monkeypatch):
    monkeypatch.delenv("PALACIO_DADOS_1D", raising=False)
    a = arquivo_com(tmp_path, 62)
    assert AV.avaliar(a, n_controle=10, B=50)["pontos"]["30"]["estado"] == "calculado"


def test_avaliador_deterministico(tmp_path):
    a = arquivo_com(tmp_path, 125)
    x = json.dumps(AV.avaliar(a, n_controle=20, B=100), sort_keys=True)
    y = json.dumps(AV.avaliar(a, n_controle=20, B=100), sort_keys=True)
    assert x == y


def test_confirmatorio_so_apos_365_dias(tmp_path):
    r = AV.avaliar(arquivo_com(tmp_path, 125), n_controle=10, B=50)
    assert r["confirmatorio"]["estado"] == "não atingido" and r["confirmatorio"]["dias_minimos"] >= 365
