import json
import lab_v2 as L

MT_BOM = {"retorno_liquido_pct": 50.0, "queda_maxima_pct": -20.0, "profit_factor": 1.5, "operacoes": 300}
MBH = {"queda_maxima_pct": -60.0}


def _c(f, **kw):
    a = dict(sh=1.5, sh_bh=0.5, mt=MT_BOM, mbh=MBH, p_holm=0.01, dsr=0.99, por_ano=[5, 5, 5, -1], viz=[1.2], ret_dobro=0.2)
    a.update(kw)
    return L.criterios(f, **a)


def test_tudo_bom_aprova():
    assert L.aprovada(_c("F1_tendencia"))


def test_f6_criterio7_nao_se_aplica_e_nao_vira_true():
    c = _c("F6_adaptativa", mt={**MT_BOM, "operacoes": 0, "profit_factor": None}, viz=[])
    assert c["7_pf>1,10_e_100_operacoes"] == L.NA
    assert c["8_vizinhos_mantem_50%_do_sharpe"] == L.NA
    assert L.aprovada(c)


def test_tipos_sao_booleanos_no_json():
    c = _c("F1_tendencia", mt={**MT_BOM, "profit_factor": 0.5})
    assert c["7_pf>1,10_e_100_operacoes"] is False
    assert json.loads(json.dumps(c))["7_pf>1,10_e_100_operacoes"] is False


def test_um_criterio_falho_reprova():
    assert not L.aprovada(_c("F1_tendencia", ret_dobro=-0.01))
    assert not L.aprovada(_c("F7_combinacao", viz=[], dsr=0.5))


def test_so_na_nao_aprova():
    assert not L.aprovada({"7": L.NA, "8": L.NA})
