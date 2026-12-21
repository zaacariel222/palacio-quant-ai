"""JSON do painel (24 entradas). Cada campo: {valor, origem, motivo}. Campo sem dado = valor null + motivo. Nada inventado."""
SIM, NV, DOC = "simulação", "NÃO VERIFICADO", "documentação"


def campo(valor, origem, motivo):
    return {"valor": valor, "origem": origem, "motivo": motivo}


def entrada(ag, ms_ciclo, aprendizado, lab, classe, motivo_classe, estado) -> dict:
    """ag: Agente; ms_ciclo: float|None; aprendizado: dict|None ({licoes_validadas, niveis_superados_nao_operar}); lab: dict|None (métricas marginais)."""
    ia = ag.tipo == "ia"
    e = {"agente": ag.nome, "numero": ag.numero, "tipo": ag.tipo, "especialidade": ag.especialidade, "classificacao": classe, "motivo_classificacao": motivo_classe,
         "estado_maquina": estado, "aplicada_em_producao": False}
    e["trabalhando"] = campo(True, SIM, "executado no ciclo simulado (mercado falso)") if ms_ciclo is not None else campo(None, NV, "sem medição de tempo no ciclo")
    if aprendizado is not None:
        n = aprendizado["licoes_validadas"]
        e["aprendendo"] = campo(n > 0, SIM, f"{n} lição(ões) validada(s) em validação independente (bateria sintética, n pequeno)")
    else:
        e["aprendendo"] = campo(None, NV, "exige chamada paga (agente de IA)" if ia else "sem bateria de aluno para este agente")
    if lab is not None:
        e["influencia_decisoes"] = campo(lab["decisoes_influenciadas"] > 0, SIM, f"{lab['decisoes_influenciadas']} decisões diárias (BTC+ETH) mudam sem o agente")
    else:
        e["influencia_decisoes"] = campo(None, NV, "sem sinal histórico direcional: não há como medir")
    e["gera_custos"] = campo(True, SIM if ms_ciclo is not None else DOC,
                             (f"CPU {ms_ciclo} ms/ciclo; " if ms_ciclo is not None else "") + ("custo de IA por agente NÃO VERIFICADO (só total documentado)" if ia else "custo de IA zero (código)"))
    if lab is not None:
        ok = lab["exclui_zero"]
        ev = ok and lab["media_diaria_pp"] > 0 and lab["perdas_evitadas_pp"] > lab["perdas_causadas_pp"] and lab["impacto_drawdown_pp"] > 0
        pr = ok and lab["media_diaria_pp"] < 0
        e["evita_perdas"] = campo(bool(ev), SIM, f"evitadas {lab['perdas_evitadas_pp']} pp, causadas {lab['perdas_causadas_pp']} pp, drawdown {lab['impacto_drawdown_pp']} pp; confiança: {lab['confianca']}")
        e["prejudica_resultado"] = campo(bool(pr), SIM, f"marginal líquido {lab['resultado_marginal_liquido_pp']} pp; confiança: {lab['confianca']}")
        e["evidencia_insuficiente"] = campo(not ok, SIM, lab["confianca"])
    else:
        for k in ("evita_perdas", "prejudica_resultado"):
            e[k] = campo(None, NV, "sem medida de contribuição marginal")
        e["evidencia_insuficiente"] = campo(True, NV, "sem medida disponível")
    return e
