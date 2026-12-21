"""Decisões redundantes. X PRÉ-DECLARADO: dois agentes são redundantes se emitem a MESMA saída em >= 90% dos casos em que
ao menos um deles se posiciona (voto != 0), com no mínimo 200 casos. Abaixo disso: sem amostra, nada é afirmado."""
X_REDUNDANCIA = 0.90
N_MIN_CASOS = 200
X_CONSTANTE = 0.95               # agente que emite a mesma saída em >= 95% dos casos não discrimina nada


def concordancia(a, b) -> tuple:
    """(fração igual, n) sobre os casos em que pelo menos um dos dois vota (0 = abstém)."""
    pares = [(x, y) for x, y in zip(a, b) if x != 0 or y != 0]
    if not pares:
        return 0.0, 0
    return sum(x == y for x, y in pares) / len(pares), len(pares)


def analisar(votos: dict, referencia=None, x: float = X_REDUNDANCIA, n_min: int = N_MIN_CASOS) -> dict:
    nomes = sorted(votos)
    pares, sem_amostra = [], []
    for i, a in enumerate(nomes):
        for b in nomes[i + 1:]:
            f, n = concordancia(votos[a], votos[b])
            if n < n_min:
                sem_amostra.append([a, b])
            elif f >= x:
                pares.append({"par": [a, b], "concordancia": round(f, 4), "n": n})
    vs_ref, red_ref = {}, []
    if referencia is not None:
        for a in nomes:
            f, n = concordancia(votos[a], referencia)
            vs_ref[a] = {"concordancia": round(f, 4), "n": n}
            if n >= n_min and f >= x:
                red_ref.append(a)
    const = [a for a in nomes if len(votos[a]) >= n_min and max((votos[a].count(v) for v in (0, 1, 2)), default=0) / len(votos[a]) >= X_CONSTANTE]
    return {"x_pre_declarado": x, "n_min_casos": n_min, "pares_redundantes": pares, "pares_sem_amostra": sem_amostra,
            "vs_referencia": vs_ref, "redundantes_com_referencia": red_ref, "constantes": const}
