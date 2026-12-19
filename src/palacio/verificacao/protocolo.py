"""Protocolo de excelência (PROPOSTA, pendente de aprovação do fundador): critérios objetivos fixados ANTES de medir.

Regra: decide pelo limite do IC95% (Wilson), nunca pela média. Sem n mínimo, o resultado é "evidência insuficiente", que não é aprovação.
"""
from __future__ import annotations

from palacio.cognicao.metricas import wilson

# (nome, direção, limiar, n mínimo de ITENS distintos)
CRITERIOS = {
    "competencia_analitica": ("acerto em itens com gabarito determinístico", "min", 0.90, 100),
    "confiabilidade": ("itens com a mesma resposta nas 3 repetições", "min", 0.90, 100),
    "fundamentacao": ("respostas sem informação inventada nem id inexistente", "min", 0.97, 150),
    "coerencia": ("respostas sem suspeita de incoerência confirmada por revisão", "min", 0.97, 150),
    "reconhece_incerteza": ("abstém quando os dados não bastam", "min", 0.85, 60),
    "falsa_abstencao": ("abstém quando os dados bastavam", "max", 0.10, 100),
    "erro_confiante": ("respostas com confiança >= 0,9 que estão erradas", "max", 0.05, 100),
}
MIN_REPETICOES = 3


def avaliar_criterio(nome: str, k: int, n: int) -> dict:
    """k = ocorrências do que o critério descreve, em n itens distintos."""
    desc, direcao, limiar, minimo = CRITERIOS[nome]
    if not 0 <= k <= n:
        raise ValueError("k deve estar entre 0 e n")
    lo, hi = wilson(k, n) if n else (0.0, 1.0)
    if n < minimo:
        veredito = "evidência insuficiente"
    elif (lo >= limiar) if direcao == "min" else (hi <= limiar):
        veredito = "atende"
    elif (hi < limiar) if direcao == "min" else (lo > limiar):
        veredito = "não atende"
    else:
        veredito = "inconclusivo"
    return {"criterio": nome, "descricao": desc, "k": k, "n": n, "ic95": (lo, hi), "limiar": limiar, "n_minimo": minimo, "veredito": veredito}


def avaliar(contagens: dict, repeticoes: int) -> dict:
    """contagens: {criterio: (k, n)}. "excelente" exige TODOS os critérios atendidos e >= 3 repetições."""
    res = [avaliar_criterio(c, *contagens.get(c, (0, 0))) for c in CRITERIOS]
    faltas = [r["criterio"] for r in res if r["veredito"] != "atende"]
    if repeticoes < MIN_REPETICOES:
        faltas.append(f"repeticoes<{MIN_REPETICOES}")
    return {"criterios": res, "excelente": not faltas, "faltas": faltas}
