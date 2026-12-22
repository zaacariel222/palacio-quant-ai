"""Conselho inteligente experimental (M9 missão 7), em LABORATÓRIO sobre respostas já gravadas (nenhuma IA é chamada).

Fluxo: 1 cada especialista responde sem ver os demais (as respostas gravadas foram obtidas assim na bateria 24-T) -> 2 divergências identificadas
-> 3 contestação (CHALLENGER) das respostas minoritárias -> 4 SUPERVISOR descarta respostas incoerentes (flags gravados) -> 5 calculadora
determinística confere/substitui nos itens em que há divergência -> 6 motor de risco com veto ABSOLUTO (adaptador do `RiskEngine` existente; este
módulo não o altera). LIMITE HONESTO: a etapa 3 não pode ser reproduzida sem nova chamada de IA; aqui ela só MARCA as respostas contestadas
(custo contado como 1 chamada extra, ESTIMADO). Logo o que se mede é o efeito de filtros determinísticos + calculadora, não o de um debate de IA.
Respostas corretas equivalentes por tolerância são unificadas na classe 'OK'; respostas erradas mantêm a chave própria (erros iguais contam como votos iguais)."""
from __future__ import annotations

import math
from collections import Counter

from palacio.cognicao.metricas import mcnemar_exato, wilson

AGENTES = ("ORACLE", "PULSE", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")
CALCULAVEIS = ("matematica", "calibracao", "contexto", "memoria", "contradicao", "evidencia_insuficiente", "incerteza", "premissa_falsa", "fato_vs_especulacao", "coerencia")
SEM_VOTO = "__sem_voto__"


def montar(dados: dict) -> dict:
    """item -> {'dim', 'ref': {'correta','chave'}, 'resp': {agente: {'voto','correta','incoerente'}}} só com itens de resposta fechada (exclui 'instrucoes')."""
    itens = {}
    for r in dados["registros"]:
        if r["dim"] == "instrucoes":
            continue
        it = itens.setdefault(r["item"], {"dim": r["dim"], "ref": dados["referencia_deterministica"][r["item"]], "resp": {}})
        voto = "OK" if r["correta"] else (r["chave"] if r["chave"] else f"{SEM_VOTO}{r['agente']}")
        incoer = bool(r["contraditoria"] or r["veredito_contra_justificativa"] or r["incoerente"] or not r["valida"])
        it["resp"][r["agente"]] = {"voto": voto, "correta": bool(r["correta"]), "incoerente": incoer, "custo": r.get("custo_usd", 0.0)}
    return itens


def _plural(votos: list[str]):
    c = Counter(v for v in votos if not v.startswith(SEM_VOTO))
    if not c:
        return None
    (v, n), *resto = c.most_common()
    return None if resto and resto[0][1] == n else v          # empate = sem decisão (conta como erro)


def individual(itens, agente):
    return [it["resp"][agente]["correta"] for it in itens.values() if agente in it["resp"]]


def voto_simples(itens):
    return [_plural([x["voto"] for x in it["resp"].values()]) == "OK" for it in itens.values()]


def deterministico(itens):
    return [bool(it["ref"]["correta"]) for it in itens.values()]


def conselho(itens, supervisor=True, calculadora=True, veto=None):
    """Devolve (corretas, detalhe por item). `veto(item_id) -> True` bloqueia a decisão (resultado conta como abstenção correta só se o item era de abstenção; aqui conta como não-resposta)."""
    out, det = [], {}
    for iid, it in itens.items():
        votos = {a: x["voto"] for a, x in it["resp"].items()}
        divergiu = len({v for v in votos.values() if not v.startswith(SEM_VOTO)}) > 1 or any(v.startswith(SEM_VOTO) for v in votos.values())
        usados = dict(votos)
        if divergiu and supervisor:                                     # etapa 4: descarta respostas com incoerência registrada
            usados = {a: v for a, v in votos.items() if not it["resp"][a]["incoerente"]} or votos
        decisao = _plural(list(usados.values()))
        correta = decisao == "OK"
        origem = "voto"
        if divergiu and calculadora and it["dim"] in CALCULAVEIS:       # etapa 5: a conta é refeita pela calculadora determinística
            correta, origem = bool(it["ref"]["correta"]), "calculadora"
        if veto is not None and veto(iid):                              # etapa 6: veto absoluto
            correta, origem = False, "veto"
        det[iid] = {"divergiu": divergiu, "origem": origem}
        out.append(correta)
    return out, det


def _phi(a, b):
    n11 = sum(x and y for x, y in zip(a, b)); n10 = sum(x and not y for x, y in zip(a, b)); n01 = sum((not x) and y for x, y in zip(a, b)); n00 = sum((not x) and (not y) for x, y in zip(a, b))
    d = math.sqrt((n11 + n10) * (n01 + n00) * (n11 + n01) * (n10 + n00))
    return (n11 * n00 - n10 * n01) / d if d else 0.0


def _dif_pareada(a: list[bool], b: list[bool]) -> dict:
    n = len(a)
    ganha = sum(y and not x for x, y in zip(a, b))
    perde = sum(x and not y for x, y in zip(a, b))
    d = (ganha - perde) / n
    se = math.sqrt(max((ganha + perde) - (ganha - perde) ** 2 / n, 0)) / n
    return {"dif": round(d, 4), "ic95": (round(d - 1.96 * se, 4), round(d + 1.96 * se, 4)), "ganha": ganha, "perde": perde, "p_mcnemar": round(mcnemar_exato(a, b), 4)}


def comparar(dados: dict, custo_chamada_usd: float) -> dict:
    itens = montar(dados)
    n = len(itens)
    ind = {a: individual(itens, a) for a in AGENTES}
    vs, det = voto_simples(itens), deterministico(itens)
    c_sup, _ = conselho(itens, supervisor=True, calculadora=False)
    c_calc, _ = conselho(itens, supervisor=False, calculadora=True)
    c_full, d_full = conselho(itens, supervisor=True, calculadora=True)
    media_ind = sum(sum(v) for v in ind.values()) / (6 * n)
    melhor = max(AGENTES, key=lambda a: sum(ind[a]))
    var = {"individual_media": media_ind, "melhor_individual_escolhido_depois_de_ver": sum(ind[melhor]) / n, "voto_simples": sum(vs) / n, "voto+supervisor": sum(c_sup) / n,
           "voto+calculadora": sum(c_calc) / n, "conselho_completo": sum(c_full) / n, "deterministico": sum(det) / n}
    n_div = sum(x["divergiu"] for x in d_full.values())
    # custo em chamadas (ESTIMADO: 1 chamada = custo médio gravado): individual 1; voto 6; conselho = 6 + (contestação + supervisão = 2) nos itens com divergência
    chamadas = {"individual": n, "voto_simples": 6 * n, "conselho_completo": 6 * n + 2 * n_div, "deterministico": 0}
    phis = [_phi([not x for x in ind[a]], [not x for x in ind[b]]) for i, a in enumerate(AGENTES) for b in AGENTES[i + 1:]]
    phi_m = sum(phis) / len(phis)
    unan = sum(1 for it in itens.values() if len({x["voto"] for x in it["resp"].values()}) == 1)
    maioria_pior = sum(1 for k, it in enumerate(itens.values()) if not vs[k] and any(x["correta"] for x in it["resp"].values()))
    por_dim = {}
    for d in sorted({it["dim"] for it in itens.values()}):
        idx = [k for k, it in enumerate(itens.values()) if it["dim"] == d]
        por_dim[d] = {"n": len(idx), "voto": round(sum(vs[k] for k in idx) / len(idx), 3), "conselho": round(sum(c_full[k] for k in idx) / len(idx), 3), "deterministico": round(sum(det[k] for k in idx) / len(idx), 3)}
    return {"rotulo": "LABORATÓRIO sobre respostas gravadas (24-T, 1 repetição, modelo único); nenhuma IA chamada", "n_itens": n,
            "acuracia": {k: round(v, 4) for k, v in var.items()}, "ic95_conselho": wilson(sum(c_full), n), "ic95_voto": wilson(sum(vs), n),
            "diferencas_pareadas": {"conselho_vs_voto": _dif_pareada(vs, c_full), "voto+supervisor_vs_voto": _dif_pareada(vs, c_sup), "calculadora_vs_voto": _dif_pareada(vs, c_calc),
                                    "conselho_vs_deterministico": _dif_pareada(det, c_full), "voto_vs_deterministico": _dif_pareada(det, vs), "voto_vs_individual_medio": round(var["voto_simples"] - media_ind, 4)},
            "chamadas": chamadas, "custo_estimado_usd": {k: round(v * custo_chamada_usd, 4) for k, v in chamadas.items()},
            "concordancia": {"unanimes": unan, "fracao_unanime": round(unan / n, 3), "itens_com_divergencia": n_div, "phi_medio_entre_erros": round(phi_m, 3),
                             "n_efetivo_opinioes_independentes": round(6 / (1 + 5 * max(phi_m, 0)), 2)},
            "maioria_errou_mas_alguem_acertou": maioria_pior, "por_dimensao": por_dim, "itens_decididos_pela_calculadora": sum(x["origem"] == "calculadora" for x in d_full.values())}


def veto_do_motor_de_risco(aprovar):
    """Adaptador: `aprovar(decisao)` deve devolver objeto com `.approved` (o `RiskEngine.check` existente). Qualquer reprovação vence qualquer votação."""
    def veto(decisao):
        return not aprovar(decisao).approved
    return veto
