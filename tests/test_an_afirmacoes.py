"""Testes an_: afirmacoes e anatomia (exploratorio). Usam an_base.csv versionado (sem zips, sem rede)."""
import os, sys
AQUI = os.path.join(os.path.dirname(__file__), "..", "research", "homologacao", "anatomia")
sys.path.insert(0, AQUI)
import an_core as N  # noqa: E402

BASE = os.path.join(AQUI, "an_base.csv")


def rows():
    return N.ler_base(BASE)


def test_totais_conferem_com_registro():
    r = rows()
    assert len(r) == 429
    assert round(sum(x["liq"] for x in r), 2) == -743.51
    assert round(sum(x["bruto"] for x in r), 2) == -135.58
    assert sum(1 for x in r if x["liq"] > 0) == 131 and sum(1 for x in r if x["liq"] < 0) == 298


def test_afirmacao_129_e_mae_estritamente_negativa():
    a = N.afirmacoes(rows())["a_adversa"]
    assert a["low_lt_entrada_estrito (MAE<0, janela [entrada,saida))"][0] == 129
    assert a["low_le_entrada (MAE<=0)"][0] == 131  # as 2 restantes tem low == entrada exatamente


def test_afirmacao_297_e_maxima_estritamente_acima():
    b = N.afirmacoes(rows())["b_maxima"]
    assert b["high_gt_entrada_estrito"][1] == 297 and b["high_ge_entrada"][1] == 298


def test_divisao_69_61_168():
    c = N.afirmacoes(rows())["c_divisao"]
    assert (c["nunca_high_ge_pe"], c["high_ge_pe_sem_fechamento"], c["fechamento_ge_pe"]) == (69, 61, 168)
    assert c["de_69_com_high_eq_entrada"] == 1  # a 298a perdedora (maxima == entrada) esta dentro dos 69
    assert c["motivos_168"]["stop"] == 19 and c["liquido_168"] == -1127.76


def test_equilibrio_estrito_ou_nao_nao_muda_a_divisao():
    r = rows()
    assert sum(1 for x in r if x["liq"] < 0 and x["max_high_gt_pe"] == x["max_high_ge_pe"]) == 298


def test_gini_hhi_casos_conhecidos():
    assert N.gini([1, 1, 1, 1]) == 0
    assert abs(N.gini([0, 0, 0, 10]) - 0.75) < 1e-12
    assert abs(N.hhi([1, 1, 1, 1]) - 0.25) < 1e-12 and N.hhi([5]) == 1


def test_topk_aritmetica():
    fake = [{"id": i, "liq": x, "bruto": x + 1, "entrada": "2025-01-0%dT00:00" % (i + 1)} for i, x in enumerate([10, 5, 1, -3, -4])]
    t = N.topk_stats(fake, 1)
    assert t["lucro_topk"] == 10 and abs(t["parcela_do_lucro_das_vencedoras"] - 10 / 16) < 1e-12 and t["liquido_total_sem_topk"] == -1
    assert t["ids"] == [0]


def test_topk_real_10_20_30():
    r = rows()
    assert N.topk_stats(r, 10)["lucro_topk"] == 346.35
    assert abs(N.topk_stats(r, 30)["parcela_do_lucro_das_vencedoras"] - 0.5787) < 1e-4


def test_semana_iso_e_bootstrap_deterministico_por_bloco():
    assert N.semana("2025-03-02T09:00") == "2025-W09" and N.semana("2025-03-03T00:00") == "2025-W10"
    r = rows()[:80]
    a, b = N.bootstrap_blocos(r, ks=(5,), reps=200), N.bootstrap_blocos(r, ks=(5,), reps=200)
    assert a == b and a["n_blocos"] == len({N.semana(x["entrada"]) for x in r})


def test_bootstrap_bloco_unico_e_degenerado():
    fake = [{"id": i, "liq": x, "bruto": x, "entrada": "2025-01-06T0%d:00" % i} for i, x in enumerate([4, 3, -2])]
    o = N.bootstrap_blocos(fake, ks=(1,), reps=50)
    assert o["n_blocos"] == 1 and o["top1"]["share_ic95"] == [round(4 / 7, 4)] * 2


def test_anatomia_regras_nao_criadas_aqui():
    import hashlib
    h = hashlib.sha256(open(os.path.join(AQUI, "..", "mae_mfe_vision", "mv_regras.json"), "rb").read().replace(b"\r\n", b"\n")).hexdigest()
    assert h.startswith("967c649f")  # mesmas regras pre-declaradas, sem alteracao
    a = N.anatomia(rows(), 10)
    assert a["R3_acionadas"] == 10 and a["R2_acionadas"] == 1 and a["R1_acionadas"] == 3
