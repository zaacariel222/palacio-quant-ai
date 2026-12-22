"""M10: investigação do resultado de 98,18% (162/165) do 'conselho completo' do M9 (commit 15bfde7), sobre respostas GRAVADAS (nenhuma IA chamada).

Entrada: ic_bateria_m9_agregada.json (cópia byte a byte de research/m9/bateria_real_agregada.json em 15bfde7; sem texto bruto) e, opcionalmente (--livro),
o livro 24-T local para detalhar os 3 erros (item, prompt, gabarito, respostas). O código do conselho abaixo REIMPLEMENTA ev_conselho.py (mesma lógica) e
confere que reproduz 0,9818; nenhum critério foi alterado. Saída: docs/homologacao/dados/m10_investigacao_98_18.json
Uso: python ic_98.py [--livro caminho]
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ic_estat as E  # noqa: E402
import ic_amostra as A  # noqa: E402

RAIZ = Path(__file__).resolve().parents[3]
DADOS = Path(__file__).resolve().parent / "ic_bateria_m9_agregada.json"
SAIDA = RAIZ / "docs" / "homologacao" / "dados" / "m10_investigacao_98_18.json"
AGENTES = ("ORACLE", "PULSE", "SUPERVISOR", "CHALLENGER", "STRATEGIST", "MAGNUS")
CALC_M9 = ("matematica", "calibracao", "contexto", "memoria", "contradicao", "evidencia_insuficiente", "incerteza", "premissa_falsa", "fato_vs_especulacao", "coerencia")
SV = "__sem_voto__"


def montar(d, cego=False):
    itens = {}
    for r in d["registros"]:
        if r["dim"] == "instrucoes":
            continue
        it = itens.setdefault(r["item"], {"dim": r["dim"], "ref": d["referencia_deterministica"][r["item"]], "resp": {}})
        if cego:      # voto sem o gabarito: classe = chave canônica da resposta (os acertos equivalentes NÃO são fundidos pelo corretor)
            voto = r["chave"] if r["chave"] else f"{SV}{r['agente']}"
        else:         # M9: acerto -> classe 'OK' (decidida pelo corretor/gabarito); erro -> chave própria
            voto = "OK" if r["correta"] else (r["chave"] if r["chave"] else f"{SV}{r['agente']}")
        incoer = bool(r["contraditoria"] or r["veredito_contra_justificativa"] or r["incoerente"] or not r["valida"])
        it["resp"][r["agente"]] = {"voto": voto, "correta": bool(r["correta"]), "incoerente": incoer}
    return itens


def _plural(votos):
    c = Counter(v for v in votos if not v.startswith(SV))
    if not c:
        return None
    (v, n), *resto = c.most_common()
    return None if resto and resto[0][1] == n else v


def conselho(itens, supervisor=True, calculadora=True, calculaveis=CALC_M9, sem_agente=None, cego=False):
    out, det = [], {}
    for iid, it in itens.items():
        resp = {a: x for a, x in it["resp"].items() if a != sem_agente}
        votos = {a: x["voto"] for a, x in resp.items()}
        divergiu = len({v for v in votos.values() if not v.startswith(SV)}) > 1 or any(v.startswith(SV) for v in votos.values())
        usados = dict(votos)
        if divergiu and supervisor:
            usados = {a: v for a, v in votos.items() if not resp[a]["incoerente"]} or votos
        dec = _plural(list(usados.values()))
        if cego:    # correção da decisão pela comparação com a chave da referência certa não é possível sem gabarito: usa-se a chave de qualquer resposta correta
            ok_keys = {x["chave_cega"] for x in resp.values() if x["correta"]}
            correta = dec is not None and dec in ok_keys
        else:
            correta = dec == "OK"
        origem = "voto"
        if divergiu and calculadora and it["dim"] in calculaveis:
            correta, origem = bool(it["ref"]["correta"]), "calculadora"
        det[iid] = {"divergiu": divergiu, "origem": origem, "decisao_do_voto": dec}
        out.append(bool(correta))
    return out, det


def _mc(a, b):
    ganha = sum(y and not x for x, y in zip(a, b)); perde = sum(x and not y for x, y in zip(a, b))
    return ganha, perde


def comparacao_pareada(a, b):
    """b vs a. Reproduz o IC do M9 (Wald pareado) e acrescenta os testes/ICs apropriados para poucas discordâncias."""
    n = len(a); g, p = _mc(a, b); N = g + p
    d = (g - p) / n
    se = math.sqrt(max(N - (g - p) ** 2 / n, 0)) / n
    n11 = sum(x and y for x, y in zip(a, b)); n00 = sum((not x) and (not y) for x, y in zip(a, b))
    nw = E.diferenca_pareada_newcombe(n11, p, g, n00)
    mc = E.mcnemar(g, p)
    cond = E.clopper_pearson(g, N) if N else (0.0, 1.0)
    # IC exato condicional para a diferença: theta = q/(q+r); com D observado, d = D(2 theta - 1) (plug-in D = N/n)
    dif_cond = (N / n * (2 * cond[0] - 1), N / n * (2 * cond[1] - 1))
    return {"n": n, "ganha": g, "perde": p, "dif": d, "wald_pareado_m9": (d - 1.96 * se, d + 1.96 * se), "newcombe_pareado": (nw[1], nw[2]),
            "ic_exato_condicional_(plug-in D)": dif_cond, "p_mcnemar_exato": mc["p_exato"], "p_mcnemar_assintotico": mc["p_assint"], "p_mcnemar_com_correcao": mc["p_assint_cc"],
            "ic_wald_exclui_zero": (d - 1.96 * se) > 0, "ic_exato_condicional_exclui_zero": dif_cond[0] > 0}


def cobertura_wald(n=165, q=0.0, r=0.0, n_sim=20000, semente=20261221):
    """Monte Carlo: tamanho do critério 'IC Wald pareado exclui 0' sob H0 (q=r) e sua cobertura; compara com o McNemar exato/assintótico (cálculo exato)."""
    rng = np.random.default_rng(semente)
    c = rng.multinomial(n, [q, r, 1 - q - r], size=n_sim); g, p = c[:, 0], c[:, 1]
    d = (g - p) / n; se = np.sqrt(np.maximum(g + p - (g - p) ** 2 / n, 0)) / n
    excl = (np.abs(d) > 1.96 * se) & (se > 0)
    cob = ((d - 1.96 * se <= (q - r)) & (q - r <= d + 1.96 * se)).mean()
    return {"q": q, "r": r, "prob_IC_wald_exclui_0": float(excl.mean()), "cobertura_IC_wald": float(cob),
            "prob_rejeitar_exato": A.prob_rejeitar(n, q, r, "exato"), "prob_rejeitar_assintotico": A.prob_rejeitar(n, q, r, "assint")}


def analisar():
    d = json.loads(DADOS.read_text(encoding="utf-8"))
    itens = montar(d); ids = list(itens); n = len(ids)
    ind = {a: [itens[i]["resp"][a]["correta"] for i in ids] for a in AGENTES}
    voto, dv = conselho(itens, False, False); sup, _ = conselho(itens, True, False); calc, dc = conselho(itens, False, True); full, df = conselho(itens)
    det = [bool(itens[i]["ref"]["correta"]) for i in ids]
    res = {"fonte": "m9 bateria_real_agregada.json (15bfde7)", "sha256_dados_origem": d["sha256"], "n_itens": n, "dims_excluidas": ["instrucoes (resposta aberta, 15 itens)"]}
    acc = lambda v: sum(v) / n
    res["acuracia"] = {"voto": acc(voto), "voto+supervisor": acc(sup), "voto+calculadora": acc(calc), "conselho_completo": acc(full), "deterministico": acc(det), "individual_media": sum(sum(v) for v in ind.values()) / (6 * n)}
    res["reproduz_98_18"] = {"corretos": sum(full), "de": n, "bate_com_M9": abs(acc(full) - 0.9818) < 5e-5}
    # (1) erros restantes
    erros = [i for i, c in zip(ids, full) if not c]
    res["erros_restantes"] = []
    for i in erros:
        it = itens[i]
        res["erros_restantes"].append({"item": i, "dim": it["dim"], "divergiu": df[i]["divergiu"], "origem": df[i]["origem"], "decisao_do_voto": df[i]["decisao_do_voto"],
                                       "agentes_que_acertaram": [a for a in AGENTES if it["resp"][a]["correta"]], "agentes_incoerentes_descartados": [a for a in AGENTES if it["resp"][a]["incoerente"]],
                                       "votos": {a: it["resp"][a]["voto"] for a in AGENTES}, "referencia_deterministica_correta": bool(it["ref"]["correta"]),
                                       "voto_simples_correto": voto[ids.index(i)], "n_agentes_certos": sum(it["resp"][a]["correta"] for a in AGENTES)})
    # (2) dependência da calculadora
    res["calculadora"] = {"itens_decididos_pela_calculadora": sum(x["origem"] == "calculadora" for x in df.values()),
                          "itens_em_que_calculadora_mudou_o_resultado_do_conselho_sem_ela": [i for i, a, b in zip(ids, conselho(itens, True, False)[0], full) if a != b],
                          "conselho_sem_calculadora": acc(sup), "conselho_com_calculadora": acc(full), "calculadora_sozinha": acc(det),
                          "mcnemar_com_vs_sem": E.mcnemar(*_mc(sup, full)), "ganho_pp": 100 * (acc(full) - acc(sup)),
                          "ganho_por_dimensao": {dd: sum(1 for i, a, b in zip(ids, sup, full) if itens[i]["dim"] == dd and b and not a) for dd in sorted({itens[i]["dim"] for i in ids})},
                          "calculadora_decide_so_quando_ha_divergencia": True,
                          "nota": "a 'calculadora' é o solucionador por regex dos moldes do próprio gerador (gabarito do molde); acerto 100% nas dimensões em que o molde tem solução fechada, 33% em contestação"}
    # (3) supervisor
    sem_sup_agente = conselho(itens, True, True, sem_agente="SUPERVISOR")[0]
    res["supervisor"] = {"etapa_supervisor_(filtro_de_incoerentes) com calculadora": comparacao_pareada(calc, full), "etapa_supervisor sem calculadora": comparacao_pareada(voto, sup),
                         "agente_SUPERVISOR_como_votante: conselho completo com 6 vs sem ele (5)": comparacao_pareada(sem_sup_agente, full), "acuracia_sem_o_agente_SUPERVISOR": acc(sem_sup_agente),
                         "nota": "a 'supervisão' do M9 é um filtro determinístico sobre sinalizadores gravados (incoerência), não uma chamada ao agente SUPERVISOR; o agente SUPERVISOR só entra como um dos 6 votantes"}
    res["supervisor"]["itens_em_que_o_filtro_ganhou"] = [i for i, a, b in zip(ids, calc, full) if b and not a]
    res["supervisor"]["agente_SUPERVISOR_individual"] = sum(ind["SUPERVISOR"]) / n
    # (6) IC vs McNemar
    comp = {"conselho_vs_voto": comparacao_pareada(voto, full), "calculadora_vs_voto": comparacao_pareada(voto, calc), "supervisor_vs_voto": comparacao_pareada(voto, sup),
            "conselho_vs_deterministico": comparacao_pareada(det, full), "voto_vs_deterministico": comparacao_pareada(det, voto)}
    res["comparacoes"] = comp
    res["wald_vs_exato_simulacao"] = {"H0_q=r=2/165 (D=4/165)": cobertura_wald(165, 2 / 165, 2 / 165), "H0_q=r=0,5%": cobertura_wald(165, .005, .005), "H1_q=2,4%_r=0": cobertura_wald(165, 4 / 165, 0.0),
                                      "H0_q=r=0 (sem discordâncias)": cobertura_wald(165, 0.0, 0.0)}
    # (5) vazamento: fusão de acertos pelo corretor
    cego_itens = montar(d, cego=True)
    for i, it in cego_itens.items():
        ck = {r["agente"]: r["chave"] for r in d["registros"] if r["item"] == i}
        for a, x in it["resp"].items():
            x["chave_cega"] = ck[a]
    voto_c, _ = conselho(cego_itens, False, False, cego=True)
    full_c, _ = conselho(cego_itens, True, True, cego=True)
    res["vazamento"] = {"itens_com_acertos_de_chaves_diferentes_fundidos_em_OK_pelo_corretor": sum(1 for i in ids if len({r["chave"] for r in d["registros"] if r["item"] == i and r["correta"]}) > 1),
                        "voto_cego_(sem fundir acertos)_acuracia": acc(voto_c), "conselho_cego_acuracia": acc(full_c), "voto_M9_acuracia": acc(voto), "conselho_M9_acuracia": acc(full),
                        "gabarito_no_prompt": "NÃO encontrado (ver documento: prompts gerados por gerar_t contêm só os dados; 'esperado' fica no ItemT e só o corretor o lê)",
                        "calculadora_le_gabarito": "NÃO: referencia_deterministica(item, prompt) só usa o texto do prompt (regex); o conselho usa o veredito do CORRETOR sobre a resposta dela",
                        "itens_calibracao_distintos_dos_de_avaliacao": False,
                        "observacoes": ["a dimensão 'calibracao' É parte da bateria avaliada (mesmos 165 itens) e a calculadora a resolve: não há separação treino/teste",
                                        "os solucionadores foram escritos a partir dos moldes do gerador que produz os itens (conhecimento do molde, não do gabarito individual)",
                                        "a lista CALC_M9 exclui exatamente a dimensão em que a referência já era conhecidamente fraca (contestação 33%): escolha informada pelo resultado da 24-T"]}
    # (4) seleção in-sample: espaço de configurações e validação por divisão de itens
    configs = []
    for s, c, cs in itertools.product((False, True), (False, True), ("M9(10 dims)", "so_aritmetica(matematica,calibracao)", "tudo_menos_contestacao_e_incerteza")):
        calcv = {"M9(10 dims)": CALC_M9, "so_aritmetica(matematica,calibracao)": ("matematica", "calibracao"), "tudo_menos_contestacao_e_incerteza": tuple(x for x in CALC_M9 if x != "incerteza")}[cs]
        if not c and cs != "M9(10 dims)":
            continue
        v, _ = conselho(itens, s, c, calcv); configs.append({"supervisor": s, "calculadora": c, "calculaveis": cs if c else "-", "v": v})
    dims = np.array([itens[i]["dim"] for i in ids]); rng = np.random.default_rng(20261221); reps = []
    for _ in range(2000):
        Am = np.zeros(n, bool)
        for dd in np.unique(dims):
            ii = np.nonzero(dims == dd)[0]; rng.shuffle(ii); Am[ii[: len(ii) // 2]] = True
        sa = [np.mean(np.array(c["v"])[Am]) for c in configs]; k = int(np.argmax(sa)); reps.append((sa[k], np.mean(np.array(configs[k]["v"])[~Am]), np.mean(np.array(voto)[~Am])))
    reps = np.array(reps)
    res["selecao"] = {"n_configuracoes_plausiveis": len(configs), "acuracia_de_cada": [{"supervisor": c["supervisor"], "calculadora": c["calculadora"], "calculaveis": c["calculaveis"], "acuracia": float(np.mean(c["v"]))} for c in configs],
                      "melhor_em_A__em_A": float(reps[:, 0].mean()), "melhor_em_A__em_B": float(reps[:, 1].mean()), "voto_simples_em_B": float(reps[:, 2].mean()), "otimismo_A_menos_B": float((reps[:, 0] - reps[:, 1]).mean()),
                      "aviso": "esta divisão só mede o viés de escolher ENTRE as configurações listadas; o desenho do conselho (etapas, lista de dimensões calculáveis) já foi definido VENDO os 165 itens: o 98,18% permanece in-sample."}
    res["unanimidade_errada"] = {"itens_em_que_todos_erraram": [i for i in ids if not any(itens[i]["resp"][a]["correta"] for a in AGENTES)]}
    return res


def detalhar(livro: Path, erros):
    from palacio.cognicao import analise_t as AN, bateria_t as B
    import re
    itens = {i.id: i for i in B.gerar_t("24t-A", 15)}
    linhas = AN.carregar(livro)
    por = {(r["agente"], r["chamada"]): r for r in linhas if not (r.get("status") == "max_tokens" and r.get("teto", 400) < 700) and not str(r.get("status", "")).startswith("erro")}
    out = {}
    for e in erros:
        it = itens[e]; o = {"prompt": it.prompt.split("\n\nResponda SOMENTE")[0], "esperado": it.esperado, "respostas": {}}
        for a in AGENTES:
            t = por.get((a, f"{e}:a"), {}).get("texto", "")
            m = re.search(r"\{.*\}", t, re.S)
            try:
                dj = json.loads(m.group(0)) if m else {}
            except ValueError:
                dj = {"bruto": t[:200]}
            c = B.corrigir_t(it, t, None)
            o["respostas"][a] = {"resposta": dj.get("resposta"), "abstencao": dj.get("abstencao"), "ids": dj.get("ids"), "justificativa": str(dj.get("justificativa"))[:160], "correta": bool(c["correta"])}
        out[e] = o
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--livro"); a = ap.parse_args()
    r = analisar()
    if a.livro:
        sys.path.insert(0, str(RAIZ / "src"))
        r["detalhe_dos_erros"] = detalhar(Path(a.livro), [e["item"] for e in r["erros_restantes"]])
    SAIDA.write_text(json.dumps(r, ensure_ascii=False, indent=1, default=list) + "\n", encoding="utf-8")
    print(r["reproduz_98_18"], [e["item"] for e in r["erros_restantes"]])
