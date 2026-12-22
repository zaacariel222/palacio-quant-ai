"""Testes MAE/MFE (mm_*): definições long/short, ausência de lookahead, reconciliação de contagens, comparador de CSV. Sem rede."""
import csv
import json
import os
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "research/homologacao/mae_mfe"))
import mm_analise as A  # noqa: E402
import mm_comparar as CMP  # noqa: E402
import mm_core as C  # noqa: E402
import mm_operacoes as O  # noqa: E402

DADOS = os.environ.get("PALACIO_DADOS_REAIS")
precisa_dados = pytest.mark.skipif(not DADOS or not Path(DADOS).is_dir(), reason="candles 1h locais ausentes (PALACIO_DADOS_REAIS)")


def test_mae_mfe_long():
    mae, mfe = C.mae_mfe("long", 100.0, [103, 110, 105], [99, 95, 101])
    assert mae == pytest.approx(-5.0) and mfe == pytest.approx(10.0)


def test_mae_mfe_short_simetrico():
    mae, mfe = C.mae_mfe("short", 100.0, [103, 110, 105], [99, 95, 101])
    assert mae == pytest.approx(-10.0) and mfe == pytest.approx(5.0)


def test_mae_mfe_nunca_positivo_nem_negativo_demais():
    mae, mfe = C.mae_mfe("long", 100.0, [101], [100.5])   # nunca abaixo da entrada: MAE = 0
    assert mae == 0.0 and mfe == pytest.approx(1.0)


def test_equilibrio_zera_liquido_e_e_monotono():
    be = C.preco_equilibrio(1000.0)
    assert C.liquido(1.0, 1000.0, be)[0] == pytest.approx(0.0, abs=1e-9)
    assert C.preco_equilibrio(1000.0, "short") < 1000.0 and be > 1000.0 * 1.0029


def test_primeiro_fechamento_acima():
    assert C.primeiro_fechamento_acima("long", 100.3, [99, 100.2, 100.3, 105]) == 2
    assert C.primeiro_fechamento_acima("long", 100.3, [99, 100]) is None


def _vela(n, base=100.0, passo=0.0):
    return [base + passo * i for i in range(n)]


def test_replay_sem_lookahead_alterar_futuro_nao_muda_decisao():
    re = 100.0
    be = C.preco_equilibrio(re)
    closes = [100.0, 100.1, be + 0.5, be + 0.4, be - 0.2, 90.0, 80.0]
    opens = [100.0, 100.0, 100.1, be + 0.5, be + 0.4, be - 0.2, 90.0]
    a = C.replay_protecao("R1_equilibrio", re, be, opens, closes)
    # decisão aconteceu no fechamento de índice 4 -> saída na abertura 5. Altere tudo DEPOIS do fechamento 4 (exceto a abertura 5, que é o preço de execução)
    closes2 = closes[:5] + [1.0, 1e9]
    opens2 = opens[:6] + [1e9]
    b = C.replay_protecao("R1_equilibrio", re, be, opens2, closes2)
    assert a == b == (5, opens[5])
    # alterar o fechamento FUTURO que não ocorreu antes de t não antecipa a saída
    closes3 = closes[:4] + [be - 5.0] + closes[5:]   # só muda o índice 4 (presente em t=4): muda; índices <4 intactos
    assert C.replay_protecao("R1_equilibrio", re, be, opens, closes3)[0] == 5
    c = C.replay_protecao("R1_equilibrio", re, be, opens, closes[:4] + [be + 9.0, 0.01, 0.01])
    assert c is None or c[0] > 5   # futuro ruim (índices 5,6) só dispara DEPOIS, nunca antes


def test_replay_nunca_usa_ultima_vela_sem_abertura_seguinte():
    re = 100.0
    be = C.preco_equilibrio(re)
    assert C.replay_protecao("R3_corta_ao_cobrir", re, be, [100, 100, 100], [100, 100, be + 1]) is None   # cobriu só na última vela: sem 'próxima abertura' dentro da posição


def test_replay_r3_sai_na_abertura_seguinte():
    re = 100.0
    be = C.preco_equilibrio(re)
    assert C.replay_protecao("R3_corta_ao_cobrir", re, be, [100, 100, 101.5, 7], [100, be + 1, 7, 7]) == (2, 101.5)


def test_regras_declaradas_sao_tres_e_hash_estavel():
    assert list(C.REGRAS) == ["R1_equilibrio", "R2_arma_1pct", "R3_corta_ao_cobrir"]
    assert len(A.hash_regras()) == 64 and A.hash_regras() == A.hash_regras()


@precisa_dados
def test_reconciliacao_das_contagens_e_convencoes():
    rows, jan, ops = O.linhas()
    r = A.reconciliar(rows)
    assert (r["operacoes"], r["liquido_>0"], r["liquido_<0"], r["liquido_==0"], r["bruto_>0"]) == (429, 131, 298, 0, 152)
    v = O.validar_convencoes(ops, O.indexar())
    assert v["entrada_eq_fechamento_anterior"][0] == v["entrada_eq_fechamento_anterior"][1]
    assert v["alvo_tocado_na_janela"][0] == v["alvo_tocado_na_janela"][1] == 34
    assert v["stop_tocado_na_janela"][0] == v["stop_tocado_na_janela"][1] == 46
    assert v["liquido_recomputado_vs_registrado_max_abs"] < 1e-3
    perd = [x for x in rows if x["completo"] and x["resultado"] == "perdedora"]
    assert sum(x["tem_fechamento_acima_custos"] for x in perd) == 167   # 168 do gestor = 167 + a op 429 (sem candles locais)


@precisa_dados
def test_replay_reproduzivel_e_nao_otimiza():
    r1 = A.analisar()
    assert r1["hash_regras_sha256"] == A.hash_regras()
    assert set(r1["replay"]) == set(C.REGRAS)
    assert r1["replay"]["R3_corta_ao_cobrir"]["perdedoras"]["piora"] == 0


def _csv(tmp, rows, campos):
    p = tmp / "g.csv"
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(rows)
    return str(p)


def test_comparador_ok_falha_ausente_e_sinal(tmp_path):
    ref = [{"id": "1", "ativo": "BTCUSDT", "entrada_ts": "2025-03-02T09:00", "mae_pct": "-1.5", "mfe_pct": "2.0", "tem_fechamento_acima_custos": "True", "mae_usd": "-9.0"},
           {"id": "2", "ativo": "ETHUSDT", "entrada_ts": "2025-03-02T17:00", "mae_pct": "-0.5", "mfe_pct": "1.0", "tem_fechamento_acima_custos": "False", "mae_usd": "-3.0"}]
    ok = _csv(tmp_path, [{"id": 1, "MAE": -1.5, "MFE": 2.004, "fechamento_acima_custos": "sim"}, {"id": 2, "MAE": -0.5, "MFE": 1.0, "fechamento_acima_custos": "nao"}],
              ["id", "MAE", "MFE", "fechamento_acima_custos"])
    rel = CMP.comparar(CMP.ler(ok), ref)
    assert rel["colunas"]["mae_pct"]["status"] == "OK" and rel["colunas"]["mfe_pct"]["status"] == "OK"   # 0,004 < tolerância 0,0051
    assert rel["colunas"]["tem_fechamento_acima_custos"]["status"] == "OK"
    assert rel["colunas"]["mae_usd"]["status"] == "AUSENTE_NO_CSV_DO_GESTOR"
    ruim = _csv(tmp_path, [{"id": 1, "MAE": -1.5, "MFE": 2.5, "fechamento_acima_custos": "sim"}, {"id": 2, "MAE": 0.5, "MFE": 1.0, "fechamento_acima_custos": "sim"}],
                ["id", "MAE", "MFE", "fechamento_acima_custos"])
    rel = CMP.comparar(CMP.ler(ruim), ref)
    assert rel["colunas"]["mfe_pct"]["status"] == "FALHA" and rel["colunas"]["tem_fechamento_acima_custos"]["divergentes"] == 1
    assert rel["colunas"]["mae_pct"]["sinal_diferente"] == 1 and rel["colunas"]["mae_pct"]["status"] == "OK"
    assert rel["veredito"] == "HA_DIVERGENCIAS_OU_SEM_DADOS"


def test_comparador_csv_inexistente(tmp_path, capsys):
    assert CMP.main(["--csv", str(tmp_path / "nao.csv")]) == 2
    assert "CSV DO GESTOR NÃO ENCONTRADO" in capsys.readouterr().out
