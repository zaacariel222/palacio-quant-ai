"""Testes da reproducao independente MAE/MFE (modulo mv_). Simulacao apenas, sem rede.
Testes que precisam dos zips so rodam com MV_ZIPS=<pasta> (os zips nao entram no repositorio)."""
import csv, datetime as dt, hashlib, json, os, sys
import pytest

AQUI = os.path.join(os.path.dirname(__file__), "..", "research", "homologacao", "mae_mfe_vision")
sys.path.insert(0, AQUI)
import mv_core as C  # noqa: E402
import mv_analise as A  # noqa: E402
import mv_baixar as B  # noqa: E402


def lerp(n):
    return os.path.join(AQUI, n)


def op(ref_e=100.0, ref_s=101.0, q=5.0, entrada="2025-01-01T00:00", saida="2025-01-01T04:00"):
    taxa = C.taxa_entrada(q, ref_e)
    return {"ativo": "X", "entrada": entrada, "saida": saida, "preco_ref_entrada": ref_e, "preco_ref_saida": ref_s, "quantidade": q,
            "resultado_liquido": C.liquido(q, ref_e, ref_s, taxa), "resultado_bruto": q * (ref_s - ref_e)}


def velas(rows, t0="2025-01-01T00:00"):
    e = C.ts(t0)
    return {"X": {e + 3600 * i: r for i, r in enumerate(rows)}}


def test_liquido_reproduz_registro_conhecido():
    # operacao 1 do historico: valores do registro (bruto 31.746, liquido 30.1986)
    q, a, b = 0.00583, 85754.71, 91200.0
    assert abs(C.liquido(q, a, b, C.taxa_entrada(q, a)) - 30.1986) < 6e-5


def test_equilibrio_zera_liquido():
    pe = C.preco_equilibrio(100.0)
    assert abs(C.liquido(1.0, 100.0, pe, C.taxa_entrada(1.0, 100.0))) < 1e-9


def test_mae_mfe_e_janela_semiaberta():
    o = op(saida="2025-01-01T03:00")
    v = velas([(100, 102, 99, 101), (101, 103, 98, 100), (100, 110, 90, 105), (105, 200, 1, 105)])  # 4a vela (abre na saida) nao conta
    r, _ = C.analisar(o, v)
    assert r["n_velas"] == 3 and round(r["mae_pct"], 6) == -10.0 and round(r["mfe_pct"], 6) == 10.0
    assert round(r["mae_pct_sem_ult"], 6) == -2.0 and round(r["mfe_pct_sem_ult"], 6) == 3.0


def test_vela_faltando_marca_incompleto():
    o = op(saida="2025-01-01T03:00")
    v = velas([(100, 102, 99, 101), (101, 103, 98, 100)])
    r, extra = C.analisar(o, v)
    assert r["completo"] is False and extra is None and r["velas_faltando"] == 1


def test_timestamp_microssegundos_e_milissegundos(tmp_path):
    import zipfile
    for nome, t in (("X-1h-a.zip", 1735689600000), ("X-1h-b.zip", 1735693200000000)):
        with zipfile.ZipFile(tmp_path / nome, "w") as z:
            z.writestr("k.csv", f"{t},1,2,0.5,1.5,1,0,0,0,0,0,0\n")
    d = C.carregar_zips(str(tmp_path))["X"]
    assert sorted(d) == [1735689600, 1735693200]


def test_replay_e_causal_futuro_nao_muda_decisao():
    o = op(saida="2025-01-01T06:00")
    pe = C.preco_equilibrio(100.0)
    base = [(100, 101, 99.9, 100.1), (100.1, pe + 1, 100, pe + 0.5), (pe + 0.5, pe + 1, 99, 99.5), (99.5, 99.6, 90, 95), (95, 96, 94, 95), (95, 96, 94, 95)]
    alt = base[:3] + [(1, 1000, 0.1, 1000), (1, 1000, 0.1, 1), (1, 1000, 0.1, 1)]  # futuro alterado depois do fechamento da vela t=2
    r1 = A.replay(o, None, base[:], "R1")
    r2 = A.replay(o, None, alt[:], "R1")
    assert r1[1] and r2[1] and r1[2] == r2[2] == 2
    # saida na abertura de t+1 (indice 3): o preco muda no futuro, mas a decisao (t) nao; liquido usa a abertura de t+1
    assert abs(r1[0] - C.liquido(5.0, 100.0, 99.5, C.taxa_entrada(5.0, 100.0))) < 1e-9


def test_replay_nao_usa_ultima_vela_e_nao_dispara_sem_t_mais_1():
    o = op(saida="2025-01-01T02:00")
    pe = C.preco_equilibrio(100.0)
    v = [(100, 101, 99, 100), (100, pe + 2, 99, pe + 1)]  # unico fechamento acima e a ultima vela: sem abertura seguinte dentro da posicao
    liq, disp, t = A.replay(o, None, v, "R3")
    assert not disp and liq == o["resultado_liquido"]


def test_r2_exige_mais_1pct_e_r1_arma_no_equilibrio():
    o = op(saida="2025-01-01T05:00")
    pe = C.preco_equilibrio(100.0)
    v = [(100, 101, 99, pe + 0.1), (pe + 0.1, 101, 99, pe - 0.5), (pe, pe, 98, 99), (99, 99, 98, 99), (99, 99, 98, 99)]
    assert A.replay(o, None, v, "R1")[1] is True
    assert A.replay(o, None, v, "R2")[1] is False  # nunca fechou >= +1%


def test_regras_declaradas_existem_e_sao_json():
    r = json.load(open(lerp("mv_regras.json"), encoding="utf-8"))
    assert {"R1", "R2", "R3", "bootstrap"} <= set(r) and r["bootstrap"]["seed"] == 20261222


def test_hash_congelado_bate_com_arquivos():
    linhas = open(lerp("mv_hash_antes_grok.txt"), encoding="utf-8").read().splitlines()
    hs = {l.split("  ")[1]: l.split("  ")[0] for l in linhas if "  " in l and not l.startswith("#")}
    for n in ("mv_resultado.csv", "mv_regras.json"):
        dados = open(lerp(n), "rb").read().replace(b"\r\n", b"\n")
        assert hashlib.sha256(dados).hexdigest() == hs[n], n


def test_lista_76_zips_e_corte_reservado():
    it = B.lista()
    assert len(it) == 76
    assert all(i[1] == "daily" and i[2] < "2026-12-16" or i[1] == "monthly" for i in it)
    assert not any(i[2] >= "2026-12-16" for i in it if i[1] == "daily")
    assert all(B.url(*i).startswith("https://data.binance.vision/data/spot/") for i in it)


def test_manifesto_76_verificados_e_sem_dado_reservado():
    m = json.load(open(lerp("mv_manifesto_zips.json"), encoding="utf-8"))
    assert m["total"] == 76 and m["verificados"] == 76
    for i in m["itens"]:
        assert i["verificado"] and i["sha256"] == i["sha256_oficial"] and len(i["sha256"]) == 64
        assert not (i["periodo"] == "daily" and i["tag"] >= "2026-12-16")


def test_resultado_congelado_429_completas_e_contagens():
    L = list(csv.DictReader(open(lerp("mv_resultado.csv"), encoding="utf-8")))
    assert len(L) == 429 and all(r["completo"] == "True" for r in L)
    assert max(abs(float(r["liq_registrado"]) - float(r["liq_recomputado"])) for r in L) < 6e-5
    perd = [r for r in L if float(r["liq_registrado"]) < 0]
    venc = [r for r in L if float(r["liq_registrado"]) > 0]
    assert (len(venc), len(perd)) == (131, 298)
    assert sum(r["fech_acima_pe"] == "True" for r in perd) == 168


@pytest.mark.skipif(not os.environ.get("MV_ZIPS"), reason="zips publicos nao estao no repositorio (defina MV_ZIPS)")
def test_recalculo_com_zips_reproduz_csv_congelado():
    import mv_rodar
    ops = os.path.join(AQUI, "..", "..", "fase24", "auditoria_24k", "OPERACOES_24K.json")
    import tempfile
    d = tempfile.mkdtemp()
    h = mv_rodar.main(os.environ["MV_ZIPS"], ops, d)
    assert h == hashlib.sha256(open(lerp("mv_resultado.csv"), "rb").read().replace(b"\r\n", b"\n")).hexdigest()
