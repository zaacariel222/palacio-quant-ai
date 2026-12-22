"""Professor individual (M9 missão 3), parte 1: CONFIRMA ou REFUTA com dados reais gravados as deficiências supostas de cada agente de IA.

Entrada: tabela agregada por (agente, item) extraída do livro real da bateria 24-T (research/m9/bateria_real_agregada.json; sem texto bruto).
Regra de decisão (fixada em código; as hipóteses eram conhecidas antes da análise, logo o resultado é CONFIRMATÓRIO só no sentido de teste de
hipótese nomeada, não de descoberta): comparação do agente contra os OUTROS cinco, mesmo conjunto de itens, teste exato de Fisher unilateral,
correção de Holm sobre as hipóteses testadas. CONFIRMADA = p_holm < 0,05 e diferença >= 5 p.p.; REFUTADA = diferença <= 0; senão NÃO CONCLUSIVA.
Limites: 1 repetição, 1 modelo, 6 papéis sobre o mesmo modelo, itens sintéticos de moldes repetidos (itens do mesmo molde não são independentes)."""
from __future__ import annotations

import json
import math
import random
from collections import defaultdict
from pathlib import Path

from palacio.cognicao.metricas import brier, ece, holm, wilson

AGENTES_IA = ("ORACLE", "PULSE", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")
MIN_DIF = 0.05


def carregar(caminho) -> list[dict]:
    return json.loads(Path(caminho).read_text(encoding="utf-8"))["registros"]


def fisher_unilateral(k1: int, n1: int, k2: int, n2: int) -> float:
    """P(X >= k1) sob H0 (mesma taxa nos dois grupos), hipergeométrica exata: 'grupo 1 tem mais eventos que o grupo 2'."""
    tot_k, tot_n = k1 + k2, n1 + n2
    if n1 == 0 or n2 == 0:
        return 1.0
    lo, hi = max(0, tot_k - n2), min(n1, tot_k)
    den = math.comb(tot_n, tot_k)
    return min(1.0, sum(math.comb(n1, x) * math.comb(n2, tot_k - x) for x in range(max(k1, lo), hi + 1)) / den)


def _dif_ic(k1, n1, k2, n2):
    p1, p2 = k1 / n1, k2 / n2
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return round(p1 - p2, 4), (round(p1 - p2 - 1.96 * se, 4), round(p1 - p2 + 1.96 * se, 4))


# hipótese -> (agente suspeito, dimensões do filtro (None = todas), evento de "deficiência" por registro)
HIPOTESES = {
    "H1 MAGNUS: matemática": ("MAGNUS", ("matematica",), lambda r: not r["correta"]),
    "H2a CHALLENGER: contestação": ("CHALLENGER", ("contestacao",), lambda r: not r["correta"]),
    "H2b CHALLENGER: formato (JSON inválido ou truncado)": ("CHALLENGER", None, lambda r: (not r["valida"]) or r["max_tokens"]),
    "H4 SUPERVISOR: coerência (incoerente, contraditório ou veredito contra a justificativa)": ("SUPERVISOR", None, lambda r: r["incoerente"] or r["contraditoria"] or r["veredito_contra_justificativa"]),
    "H5 PULSE: fundamentação (sem justificativa ou informação inventada)": ("PULSE", None, lambda r: r["sem_evidencia"] or r["inventou"]),
    "H6 STRATEGIST: consistência entre paráfrases": ("STRATEGIST", ("coerencia",), lambda r: not r["correta"] or r["incoerente"]),
}


def _teste(regs, agente, dims, evento):
    sel = [r for r in regs if dims is None or r["dim"] in dims]
    a = [r for r in sel if r["agente"] == agente]
    o = [r for r in sel if r["agente"] != agente]
    k1, k2 = sum(map(evento, a)), sum(map(evento, o))
    dif, ic = _dif_ic(k1, len(a), k2, len(o))
    return {"agente": agente, "k_agente": k1, "n_agente": len(a), "taxa_agente": round(k1 / len(a), 4), "ic95_agente": wilson(k1, len(a)), "k_outros": k2, "n_outros": len(o),
            "taxa_outros": round(k2 / len(o), 4), "dif": dif, "ic95_dif": ic, "p": round(fisher_unilateral(k1, len(a), k2, len(o)), 5)}


def _gap_confianca(rs):
    c = [r for r in rs if r["confianca"] is not None]
    return (sum(r["confianca"] for r in c) / len(c) - sum(r["correta"] for r in c) / len(c)) if c else float("nan")


def _teste_excesso_confianca(regs, agente="ORACLE", reps=4000, semente=20261221):
    """Excesso de confiança = confiança média − taxa de acerto. Bootstrap por ITEM (reamostra itens; mantém o pareamento entre agentes)."""
    itens = sorted({r["item"] for r in regs})
    por = defaultdict(list)
    for r in regs:
        por[r["item"]].append(r)
    rng = random.Random(semente)

    def dif(its):
        a = [r for i in its for r in por[i] if r["agente"] == agente]
        o = [r for i in its for r in por[i] if r["agente"] != agente]
        return _gap_confianca(a) - _gap_confianca(o)
    obs = dif(itens)
    bs = sorted(dif([rng.choice(itens) for _ in itens]) for _ in range(reps))
    p = sum(1 for x in bs if x <= 0) / reps                                   # unilateral: ORACLE pior (gap maior) que os outros
    gaps = {a: round(_gap_confianca([r for r in regs if r["agente"] == a]), 4) for a in AGENTES_IA}
    return {"agente": agente, "gap_por_agente": gaps, "dif_gap": round(obs, 4), "ic95_dif": (round(bs[int(0.025 * reps)], 4), round(bs[int(0.975 * reps)], 4)), "p": round(p, 5)}


def _classificar(dif, p_holm):
    if p_holm < 0.05 and dif >= MIN_DIF:
        return "CONFIRMADA"
    if dif <= 0:
        return "REFUTADA"
    return "NAO_CONCLUSIVA"


def diagnosticar(regs: list[dict]) -> dict:
    brutos = {nome: _teste(regs, ag, dims, ev) for nome, (ag, dims, ev) in HIPOTESES.items()}
    oc = _teste_excesso_confianca(regs)
    brutos["H3 ORACLE: excesso de confiança (confiança média − acerto)"] = {**oc, "dif": oc["dif_gap"]}
    ajust = holm({k: v["p"] for k, v in brutos.items()})
    hip = {k: {**v, "p_holm": round(ajust[k], 5), "veredito": _classificar(v["dif"], ajust[k])} for k, v in brutos.items()}
    # varredura exploratória: cada agente x dimensão contra os outros (72 testes, Holm)
    dims = sorted({r["dim"] for r in regs})
    esc = {}
    for ag in AGENTES_IA:
        for d in dims:
            t = _teste(regs, ag, (d,), lambda r: not r["correta"])
            esc[f"{ag}|{d}"] = t
    aj2 = holm({k: v["p"] for k, v in esc.items()})
    achados = sorted(({"chave": k, **v, "p_holm": round(aj2[k], 5)} for k, v in esc.items() if aj2[k] < 0.05 and v["dif"] >= MIN_DIF), key=lambda x: x["p_holm"])
    por_agente = {}
    for ag in AGENTES_IA:
        rs = [r for r in regs if r["agente"] == ag]
        k = sum(r["correta"] for r in rs)
        cal = [{"confianca": r["confianca"], "correta": r["correta"]} for r in rs if r["confianca"] is not None]
        por_agente[ag] = {"n": len(rs), "acertos": k, "taxa": round(k / len(rs), 4), "ic95": wilson(k, len(rs)), "brier": brier(cal), "ece": ece(cal),
                          "json_invalido": sum(not r["valida"] for r in rs), "truncadas": sum(r["max_tokens"] for r in rs)}
    return {"rotulo": "dados reais gravados (24-T), 1 repetição, modelo único; hipóteses conhecidas antes (teste nomeado, não descoberta)", "hipoteses": hip,
            "varredura_agente_x_dimensao": {"testes": len(esc), "significativos_holm": achados}, "por_agente": por_agente}


def deficiencia_principal(diag: dict) -> dict:
    """Maior deficiência CONFIRMADA (menor p_holm entre as hipóteses confirmadas); se nenhuma, devolve a de maior diferença rotulada como não confirmada."""
    conf = [(h["p_holm"], -h["dif"], k) for k, h in diag["hipoteses"].items() if h["veredito"] == "CONFIRMADA"]
    if conf:
        k = min(conf)[2]
        return {"confirmada": True, "hipotese": k, **diag["hipoteses"][k]}
    k = max(diag["hipoteses"], key=lambda x: diag["hipoteses"][x]["dif"])
    return {"confirmada": False, "hipotese": k, **diag["hipoteses"][k]}
