"""Achados da auditoria independente final (21/12/2026): vermelhos antes das correções."""
from palacio.autonomo import niveis
from palacio.cognicao import pago_t as P


def test_identidade_do_revisor_ignora_caracteres_invisiveis_e_compatibilidade():
    base = niveis.normalizar_id("engenheiro_autonomo")
    for variante in ("engenheiro_autonomo\u200b", "engenheiro\u00adautonomo".replace("\u00ad", "_"), "ｅｎｇｅｎｈｅｉｒｏ_autonomo", "  ENGENHEIRO_autonomo\t"):
        assert niveis.normalizar_id(variante) == base, repr(variante)
    assert niveis.normalizar_id("outro") != base


def test_perdas_evitadas_nao_contam_ganho_do_agente():
    from palacio.universidade.laboratorio import metricas_marginais
    # dia 1: sem X perde 1%, com X ganha 2% -> perda evitada = 1 pp (não 3); dia 2: com X perde 2%, sem X ganha 1% -> perda causada = 2 pp (não 3)
    m = metricas_marginais([0.02, -0.02], [-0.01, 0.01], [1.0, 1.0], [1.0, 1.0], [1, 1], [0, 0], 1, 0)
    assert m["perdas_evitadas_pp"] == 1.0 and m["perdas_causadas_pp"] == 2.0


def test_queda_no_meio_da_gravacao_da_reserva_nao_inutiliza_a_guarda(tmp_path):
    g = P.Guarda(tmp_path / "livro.jsonl", producao_hoje_usd=0.0, producao_mes_usd=0.0)
    g.reservar(0.01, "2026-12-21", "A", "c1")
    with g._caminho_reservas().open("ab") as f:
        f.write(b'{"dia": "2026-12-21", "agente": "B", "chamada": "c2", "maxi')      # queda no meio da linha
    g.reservar(0.01, "2026-12-21", "C", "c3")                                         # antes: JSONDecodeError
    assert g.gasto("2026-12-21") >= 0.02 - 1e-9


def test_teto_duro_do_gateway_nao_passa_de_050_dia_e_5_mes(tmp_path):
    from palacio.ai import gateway as G
    assert (G.TETO_DURO_DIA_USD, G.TETO_DURO_MES_USD) == (0.50, 5.0)
    import inspect
    src = inspect.getsource(G)
    assert "TETO_DURO_DIA_USD" in src.split("def cost_ceiling")[1][:400]
    assert "TETO_DURO_MES_USD" in src.split("def monthly_ceiling")[1][:600]


def test_linha_antiga_do_livro_nao_consome_reserva_nova(tmp_path):
    g = P.Guarda(tmp_path / "livro.jsonl", producao_hoje_usd=0.0, producao_mes_usd=0.0)
    g.registrar({"dia": "2026-12-21", "agente": "A", "chamada": "c1", "custo_usd": 0.001, "status": "ok"})   # linha antiga, mesma chave
    g.reservar(0.01, "2026-12-21", "A", "c1")
    outra = P.Guarda(tmp_path / "livro.jsonl", producao_hoje_usd=0.0, producao_mes_usd=0.0)
    assert outra.gasto("2026-12-21") >= 0.011 - 1e-9          # antes: 0.001 (reserva "casada" com a linha antiga)


def test_congelamento_e_verificado_em_execucao(tmp_path):
    import shutil
    import sys
    from pathlib import Path
    pro = Path(__file__).resolve().parents[1] / "research" / "homologacao" / "prospectivo"
    if str(pro) not in sys.path:
        sys.path.insert(0, str(pro))
    import pr_spec as SP
    assert SP.verificar_congelamento()["versao"] if "versao" in SP.verificar_congelamento() else SP.verificar_congelamento()
    copia = tmp_path / "hom"
    shutil.copytree(pro.parent, copia, ignore=shutil.ignore_patterns("__pycache__"))
    alvo = copia / "rentabilidade_m5" / "m5_estrategias.py" if (copia / "rentabilidade_m5" / "m5_estrategias.py").exists() else copia / "prospectivo" / "pr_avaliador.py"
    alvo.write_text(alvo.read_text(encoding="utf-8") + "\n# alterado\n", encoding="utf-8")
    import pytest
    with pytest.raises(SP.ErroProtocoloAlterado, match="código congelado alterado"):
        SP.verificar_congelamento(copia)
