"""Avaliação individual por eixo: REAPROVEITA a classificação existente (config/agentes_avaliacao.json) e só a REBAIXA quando a
evidência não sustenta a classe. Sem nota numérica. Sem evidência -> nunca 'Comprovado'."""
CLASSES = ("Comprovado", "Parcial", "Não comprovado", "NÃO VERIFICADO")
N_MIN_COMPROVADO = 30            # pré-declarado: abaixo disso nenhuma classe 'Comprovado' é aceita


def _classe_eixo(ag, v: dict) -> tuple:
    c, ev, n = v.get("classificacao", "NÃO VERIFICADO"), v.get("evidencia") or [], v.get("n") or 0
    if c not in CLASSES:
        return "NÃO VERIFICADO", "classe desconhecida no config"
    if not ag.medido:
        return "NÃO VERIFICADO", "agente nunca medido"
    if c == "NÃO VERIFICADO":
        return c, v.get("motivo", "nunca medido")
    if not ev or n == 0:
        return "NÃO VERIFICADO", f"classe '{c}' sem evidência registrada: rebaixada"
    if c == "Comprovado" and n < N_MIN_COMPROVADO:
        return "Não comprovado", f"n={n} < {N_MIN_COMPROVADO}: evidência insuficiente para 'Comprovado'"
    return c, v.get("motivo", "")


def avaliar_agente(ag) -> dict:
    eixos = {}
    for eixo, v in ag.eixos.items():
        classe, motivo = _classe_eixo(ag, v)
        eixos[eixo] = {"classe": classe, "n": v.get("n") or 0, "evidencia": v.get("evidencia") or [], "motivo": motivo}
    cont = {c: sum(1 for e in eixos.values() if e["classe"] == c) for c in CLASSES}
    return {"agente": ag.nome, "eixos": eixos, "resumo": cont}
