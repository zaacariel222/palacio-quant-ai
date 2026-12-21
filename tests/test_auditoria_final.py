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
