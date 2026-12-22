"""Testes an_: mv_baixar_e_verificar com rede MOCKADA (nenhuma conexao real)."""
import csv, datetime as dt, hashlib, io, os, sys, zipfile
import pytest
AQUI = os.path.join(os.path.dirname(__file__), "..", "research", "homologacao", "mae_mfe_vision")
sys.path.insert(0, AQUI)
import mv_baixar_e_verificar as V  # noqa: E402


def zip_sintetico(per, tag, buraco=None):
    ini, fim = V.periodo(per, tag)
    buf = io.StringIO()
    w = csv.writer(buf)
    t = int(ini.timestamp())
    while t < int(fim.timestamp()):
        if t != buraco:
            w.writerow([t * 10**6, 1, 2, 0.5, 1.5, 10, 0, 0, 0, 0, 0, 0])
        t += 3600
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(zipfile.ZipInfo("x.csv", (2025, 1, 1, 0, 0, 0)), buf.getvalue())
    return b.getvalue()


class Rede:
    def __init__(self, adulterar=None, buraco_em=None):
        self.chamadas, self.adulterar, self.buraco_em = [], adulterar, buraco_em

    def __call__(self, u):
        self.chamadas.append(u)
        base = u[:-9] if u.endswith(".CHECKSUM") else u
        per, a, tag = V.validar_url(base)
        dados = zip_sintetico(per, tag, self.buraco_em[1] if self.buraco_em and tag == self.buraco_em[0] else None)
        if u.endswith(".CHECKSUM"):
            h = hashlib.sha256(dados).hexdigest()
            if self.adulterar and tag == self.adulterar:
                h = "0" * 64
            return f"{h}  {base.rsplit('/', 1)[1]}\n".encode()
        return dados


def test_lista_tem_76_e_cobertura_total(tmp_path):
    assert len(V.lista()) == 76
    res, falhas = V.rodar(str(tmp_path / "m.json"), str(tmp_path / "z"), fetch=Rede(), gerar=True)
    assert falhas == [] and res["verificados"] == 76 and res["velas_esperadas_total"] == res["velas_encontradas_total"] == 34272


def test_segunda_execucao_reutiliza_arquivos_sem_baixar_zips(tmp_path):
    m, z = str(tmp_path / "m.json"), str(tmp_path / "z")
    V.rodar(m, z, fetch=Rede(), gerar=True)
    r2 = Rede()
    res, falhas = V.rodar(m, z, fetch=r2)
    assert not falhas and all(not c.endswith(".zip") for c in r2.chamadas)  # so .CHECKSUM
    assert all(i["sha256"] == i["sha256_oficial"] for i in res["itens"])


def test_sem_rede_nao_chama_nada_e_falha_se_faltar_arquivo(tmp_path):
    m, z = str(tmp_path / "m.json"), str(tmp_path / "z")
    V.rodar(m, z, fetch=Rede(), gerar=True)
    def proibida(u):
        raise AssertionError("rede usada")
    res, falhas = V.rodar(m, z, fetch=proibida, rede=False)
    assert not falhas
    os.remove(os.path.join(z, "BTCUSDT-1h-2025-03.zip"))
    with pytest.raises(V.Divergencia):
        V.rodar(m, z, fetch=proibida, rede=False)


def test_checksum_oficial_divergente_falha(tmp_path):
    res, falhas = V.rodar(str(tmp_path / "m.json"), str(tmp_path / "z"), fetch=Rede(adulterar="2025-05"), gerar=True)
    assert any("oficial" in f for f in falhas) and res["verificados"] < 76


def test_arquivo_adulterado_localmente_diverge_do_manifesto(tmp_path):
    m, z = str(tmp_path / "m.json"), str(tmp_path / "z")
    V.rodar(m, z, fetch=Rede(), gerar=True)
    p = os.path.join(z, "ETHUSDT-1h-2026-01.zip")
    open(p, "wb").write(zip_sintetico("monthly", "2026-01", buraco=1767225600 + 3600 * 5))
    res, falhas = V.rodar(m, z, fetch=Rede())
    assert any("ETHUSDT monthly 2026-01" in f for f in falhas)


def test_buraco_de_vela_e_detectado(tmp_path):
    ini = int(V.periodo("monthly", "2025-04")[0].timestamp())
    res, falhas = V.rodar(str(tmp_path / "m.json"), str(tmp_path / "z"), fetch=Rede(buraco_em=("2025-04", ini + 7200)), gerar=True)
    it = [i for i in res["itens"] if i["data_coberta"] == "2025-04"][0]
    assert it["n_buracos"] == 1 and it["velas_encontradas"] == it["velas_esperadas"] - 1 and falhas


@pytest.mark.parametrize("u", [
    "https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1h/BTCUSDT-1h-2026-12-16.zip",
    "https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-2026-12.zip",
    "https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1h/BTCUSDT-1h-2027-01-01.zip",
    "http://data.binance.vision/data/spot/daily/klines/BTCUSDT/1h/BTCUSDT-1h-2026-12-01.zip",
    "https://data.binance.vision.evil.com/data/spot/daily/klines/BTCUSDT/1h/BTCUSDT-1h-2026-12-01.zip",
    "https://evil.com@data.binance.vision/data/spot/daily/klines/BTCUSDT/1h/BTCUSDT-1h-2026-12-01.zip",
    "https://data.binance.vision/data/futures/daily/klines/BTCUSDT/1h/BTCUSDT-1h-2026-12-01.zip",
    "https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1h/BTCUSDT-1h-2026-12-01.zip?x=1",
    "https://data.binance.vision/data/spot/daily/klines/SOLUSDT/1h/SOLUSDT-1h-2026-12-01.zip",
])
def test_urls_proibidas_rejeitadas(u):
    with pytest.raises(V.Divergencia):
        V.validar_url(u)


def test_ultimo_dia_permitido_e_15():
    assert V.validar_url("https://data.binance.vision/data/spot/daily/klines/ETHUSDT/1h/ETHUSDT-1h-2026-12-15.zip")[2] == "2026-12-15"
    assert V.validar_url("https://data.binance.vision/data/spot/monthly/klines/ETHUSDT/1h/ETHUSDT-1h-2026-11.zip.CHECKSUM")[2] == "2026-11"


def test_manifesto_versionado_e_coerente():
    import json
    m = json.load(open(os.path.join(AQUI, "mv_manifesto_reproduzivel.json"), encoding="utf-8"))
    assert m["total"] == 76 == m["verificados"] and m["velas_esperadas_total"] == m["velas_encontradas_total"] == 34272
    assert all(i["sha256"] == i["sha256_oficial"] and V.validar_url(i["url"]) for i in m["itens"])
