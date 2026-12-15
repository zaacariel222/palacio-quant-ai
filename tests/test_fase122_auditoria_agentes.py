from research.fase12 import auditoria_agentes as aud


def _linha(mid, ag, sinal=None, vetos=(), status="ok", decisao="WAIT", ret=None):
    return {"meeting_id": mid, "ts_utc": f"2026-12-14T{mid:02d}:00:00", "agente": ag, "status": status, "sinal": sinal,
            "vetos_do_agente": list(vetos), "justificativa": f"{ag} {mid}", "decisao_conselho": decisao,
            "acerto_direcao_24h": None if ret is None else (ret > 0) == (sinal == "BUY"), "retorno_24h_pct": ret,
            "custo_ia_reuniao_usd": 0}


def test_leave_one_out_preserva_dependencias_e_nao_inventa_desempenho():
    linhas = []
    for m in range(12):
        linhas += [_linha(m, "TREND", "BUY", decisao="WAIT", ret=-1.0), _linha(m, "VOLUME", vetos=["volume baixo"], decisao="WAIT", ret=-1.0),
                   _linha(m, "ATLAS", decisao="WAIT"), _linha(m, "SENTINEL", decisao="WAIT"),
                   _linha(m, "MAGNUS", status="indisponivel", decisao="WAIT")]
    r = aud.auditar(linhas)
    assert r["regra_reproduz_decisao_gravada"] == "12/12"
    a = r["agentes"]
    assert a["VOLUME"]["influencia_loo"]["decisoes_alteradas"] == 12          # único veto: sem ele, BUY
    assert a["TREND"]["influencia_loo"]["decisoes_alteradas"] == 0             # sem TREND: WAIT de qualquer jeito
    assert a["ATLAS"]["influencia_loo"]["decisoes_alteradas"] == 0
    assert a["VOLUME"]["evita_prejuizo"]["queda_evitada_pct"] == 12.0
    assert "sem amostra suficiente" in a["TREND"]["qualidade"]["situacao"]     # 12 < 30: nada atribuído
    assert a["MAGNUS"]["fonte_indisponivel"] and not a["MAGNUS"]["memoria_sem_uso"]
    assert a["ATLAS"]["memoria_sem_uso"]
    assert a["EXECUTOR"]["influencia_loo"]["nota"].startswith("consome a decisão")
