"""M10 / Missão 2: inteligência coletiva a partir da matriz real item x agente (180 itens x 6 agentes = 1.080 respostas + pares = 1.170 chamadas).

Somente leitura de docs/homologacao/dados/m10_matriz_acertos.json; sem rede, sem chamadas pagas. Saída: docs/homologacao/dados/m10_inteligencia_coletiva.json
Convenções: acerto = 1; 'valor' do conselho por maioria simples com EMPATE = 0,5 (esperança de desempate por moeda; declarado).
Uso: python ic_coletiva.py
"""
from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

import numpy as np

import ic_estat as E

RAIZ = Path(__file__).resolve().parents[3]
ENTRADA = RAIZ / "docs" / "homologacao" / "dados" / "m10_matriz_acertos.json"
SAIDA = RAIZ / "docs" / "homologacao" / "dados" / "m10_inteligencia_coletiva.json"
SEMENTE = 20261221
DIMS_CALCULO = ("matematica", "calibracao")          # pré-declaradas: onde o relatório 24-T manda a conta para Python (aritmética, percentuais, atualização de valor)


def carregar(caminho: Path = ENTRADA):
    d = json.loads(Path(caminho).read_text(encoding="utf-8"))
    ag = d["agentes"]; ids = list(d["matriz"])
    X = np.array([[d["matriz"][i][a] for a in ag] for i in ids], dtype=int)
    dims = np.array([d["dim"][i] for i in ids])
    ref = np.array([d["referencia_deterministica"][i] for i in ids], dtype=int)
    custo = np.array([d["custo_usd_por_agente_nos_itens_completos"][a] for a in ag])
    return d, ag, ids, X, dims, ref, custo


def valor_maioria(X: np.ndarray, cols) -> np.ndarray:
    """Por item: 1 se a maioria dos membros acerta, 0,5 se empata, 0 caso contrário."""
    cols = list(cols); k = len(cols); s = X[:, cols].sum(axis=1)
    return np.where(s * 2 > k, 1.0, np.where(s * 2 == k, 0.5, 0.0))


def diversidade(Xerr: np.ndarray) -> dict:
    R = E.matriz_correlacao(Xerr)
    lam = E.autovalores(R)
    k = R.shape[0]
    rho = float((R.sum() - k) / (k * (k - 1)))
    return {"rho_medio_erros": rho, "autovalores": [float(x) for x in lam], "participation_ratio": E.participation_ratio(lam),
            "rank_efetivo_shannon": E.rank_efetivo_shannon(lam), "autovalores_maiores_que_1_kaiser": int((lam > 1).sum()),
            "fracao_variancia_1o_autovalor": float(lam[0] / lam.sum()),
            "n_eff_media_rho_uniforme": E.n_eff_media(k, rho), "n_eff_media_matriz": E.n_eff_media_matriz(R)}


def ic_boot_div(Xerr: np.ndarray, n_boot=2000, semente=SEMENTE) -> dict:
    rng = np.random.default_rng(semente); n = len(Xerr); saidas = {"participation_ratio": [], "n_eff_media_rho_uniforme": [], "n_eff_media_matriz": [], "rho_medio_erros": []}
    for _ in range(n_boot):
        Xb = Xerr[rng.integers(0, n, n)]
        if (Xb.std(axis=0) == 0).any():
            continue
        d = diversidade(Xb)
        for k in saidas:
            saidas[k].append(d[k])
    return {k: [float(np.quantile(v, .025)), float(np.quantile(v, .975))] for k, v in saidas.items()} | {"n_boot_validos": len(saidas["rho_medio_erros"])}


def shapley(X: np.ndarray) -> np.ndarray:
    """Shapley exato com v(S) = acurácia do conselho por maioria de S (empate 0,5) e v(vazio) = 0."""
    k = X.shape[1]; v = {(): 0.0}
    for r in range(1, k + 1):
        for S in itertools.combinations(range(k), r):
            v[S] = float(valor_maioria(X, S).mean())
    phi_ = np.zeros(k)
    for i in range(k):
        for r in range(k):
            for S in itertools.combinations([j for j in range(k) if j != i], r):
                w = math.factorial(r) * math.factorial(k - r - 1) / math.factorial(k)
                phi_[i] += w * (v[tuple(sorted(S + (i,)))] - v[S])
    return phi_


def subconjuntos(X, nomes):
    out = []
    for r in range(1, X.shape[1] + 1):
        for S in itertools.combinations(range(X.shape[1]), r):
            out.append({"membros": [nomes[i] for i in S], "idx": list(S), "k": r, "acuracia": float(valor_maioria(X, S).mean())})
    return out


def split_estratificado(dims, rng):
    A = np.zeros(len(dims), bool)
    for d in np.unique(dims):
        ii = np.nonzero(dims == d)[0]; rng.shuffle(ii); A[ii[: len(ii) // 2 + (len(ii) % 2) * rng.integers(0, 2)]] = True
    return A


def selecao_com_split(X, dims, custo, n_rep=1000, semente=SEMENTE):
    """Seleciona a melhor combinação (de 63) no conjunto A e mede no conjunto B (itens disjuntos, divisão estratificada por dimensão), repetido n_rep vezes."""
    rng = np.random.default_rng(semente); k = X.shape[1]
    todos = [S for r in range(1, k + 1) for S in itertools.combinations(range(k), r)]
    V = np.array([valor_maioria(X, S) for S in todos])          # 63 x n
    sz = np.array([len(S) for S in todos])
    cont = np.zeros(len(todos)); a_s, b_s, b_media, b_unico_a, b_todos6 = [], [], [], [], []
    singles = [todos.index((i,)) for i in range(k)]; i6 = todos.index(tuple(range(k)))
    for _ in range(n_rep):
        A = split_estratificado(dims, rng); B = ~A
        sa = V[:, A].mean(1)
        melhor = np.lexsort((sz, -sa))[0]                       # maior acurácia em A; empate: menor conselho
        cont[melhor] += 1; a_s.append(sa[melhor]); b_s.append(V[melhor, B].mean())
        b_media.append(V[singles][:, B].mean()); b_unico_a.append(V[singles[int(np.argmax(sa[singles]))], B].mean()); b_todos6.append(V[i6, B].mean())
    f = lambda v: [float(np.mean(v)), float(np.quantile(v, .025)), float(np.quantile(v, .975))]
    freq = sorted(((float(c / n_rep), [list(map(int, S)) for S in [todos[i]]][0]) for i, c in enumerate(cont) if c), reverse=True)[:8]
    return {"n_rep": n_rep, "melhor_em_A__acuracia_em_A": f(a_s), "melhor_em_A__acuracia_em_B": f(b_s),
            "otimismo_medio_A_menos_B": float(np.mean(np.array(a_s) - np.array(b_s))),
            "media_dos_6_individuais_em_B": f(b_media), "melhor_individual_escolhido_em_A__em_B": f(b_unico_a), "conselho_dos_6_em_B": f(b_todos6),
            "conselho_selecionado_menos_media_individual_em_B": f(np.array(b_s) - np.array(b_media)),
            "conselho_selecionado_menos_conselho_dos_6_em_B": f(np.array(b_s) - np.array(b_todos6)),
            "frequencia_da_combinacao_escolhida(indices dos agentes)": freq}


def testes_63(X, nomes, n_boot=10000, semente=SEMENTE):
    """Cada combinação contra a média individual dos 6 (diferença pareada por item); p por bootstrap de itens (bilateral); Holm e BH sobre as 63."""
    rng = np.random.default_rng(semente); n = X.shape[0]
    base = X.mean(axis=1)
    idx = rng.integers(0, n, size=(n_boot, n))
    linhas = []
    for s in subconjuntos(X, nomes):
        d = valor_maioria(X, s["idx"]) - base
        m = d[idx].mean(axis=1)
        p = float(min(1.0, 2 * (min((m <= 0).mean(), (m >= 0).mean()) + 1 / (n_boot + 1))))
        linhas.append({"membros": s["membros"], "k": s["k"], "acuracia": s["acuracia"], "dif_vs_media_individual": float(d.mean()),
                       "ic95": [float(np.quantile(m, .025)), float(np.quantile(m, .975))], "p": p})
    ps = [l["p"] for l in linhas]
    for l, h, b in zip(linhas, E.holm(ps), E.benjamini_hochberg(ps)):
        l["p_holm"] = h; l["p_bh"] = b
    return linhas


def analisar() -> dict:
    d, ag, ids, X, dims, ref, custo = carregar()
    n, k = X.shape
    Xerr = 1 - X
    res = {"n_itens": n, "agentes": ag, "convencoes": {"empate_da_maioria": 0.5, "dims_de_calculo_predeclaradas": list(DIMS_CALCULO)}}
    acc = X.mean(0)
    res["individual"] = {a: {"acertos": int(X[:, i].sum()), "acuracia": float(acc[i]), "wilson95": E.wilson(int(X[:, i].sum()), n), "clopper_pearson95": E.clopper_pearson(int(X[:, i].sum()), n)} for i, a in enumerate(ag)}
    res["media_individual"] = float(acc.mean())
    q, p = E.cochran_q(X); res["cochran_q"] = {"Q": q, "gl": k - 1, "p": p}
    # concordância e correlação por par
    pares = []
    for i, j in itertools.combinations(range(k), 2):
        both_ok = float(((X[:, i] == 1) & (X[:, j] == 1)).mean()); both_err = float(((X[:, i] == 0) & (X[:, j] == 0)).mean())
        b = int(((X[:, j] == 1) & (X[:, i] == 0)).sum()); c = int(((X[:, i] == 1) & (X[:, j] == 0)).sum())
        pares.append({"a": ag[i], "b": ag[j], "phi_erros": E.phi(Xerr[:, i], Xerr[:, j]), "tetracorica_digby": E.tetracorica(Xerr[:, i], Xerr[:, j]),
                      "concordancia_correta": both_ok, "concordancia_incorreta": both_err, "concordancia_total": both_ok + both_err,
                      "so_b_acerta": b, "so_a_acerta": c, "mcnemar": E.mcnemar(b, c)})
    res["pares"] = pares
    res["diversidade_180_itens"] = diversidade(Xerr) | {"ic95_bootstrap_itens": ic_boot_div(Xerr)}
    # sensibilidade: só dimensões em que há alguma variação entre agentes (escolha posterior ao dado: sensibilidade, não resultado principal)
    var = np.array([X[dims == dd].std(axis=0).max() > 0 for dd in dims])
    res["diversidade_so_dims_com_variacao"] = diversidade(Xerr[var]) | {"n_itens": int(var.sum()), "dims": sorted(set(dims[var]))}
    res["diversidade_so_itens_com_algum_erro_SELECAO_POR_DESFECHO"] = diversidade(Xerr[Xerr.sum(1) > 0]) | {"n_itens": int((Xerr.sum(1) > 0).sum()), "aviso": "condiciona no desfecho (exclui itens em que todos acertam): infla a correlação negativa/dispersão; só ilustra a sensibilidade"}
    res["distribuicao_n_agentes_errando"] = {str(i): int(c) for i, c in enumerate(np.bincount(Xerr.sum(1), minlength=k + 1))}
    # por agente: redundância, contribuição
    todos = diversidade(Xerr)
    sh = shapley(X)
    res["por_agente"] = {}
    rho_med = {a: float(np.mean([E.phi(Xerr[:, i], Xerr[:, j]) for j in range(k) if j != i])) for i, a in enumerate(ag)}
    for i, a in enumerate(ag):
        outros = [j for j in range(k) if j != i]
        v6 = valor_maioria(X, range(k)); v5 = valor_maioria(X, outros)
        maioria_outros_erra = valor_maioria(X, outros) == 0
        resgata = int(((X[:, i] == 1) & maioria_outros_erra).sum()); arrasta = int(((X[:, i] == 0) & (valor_maioria(X, outros) == 1)).sum())
        res["por_agente"][a] = {"phi_medio_erros_com_os_outros": rho_med[a], "loo_conselho6_menos_conselho5_sem_o_agente": float(v6.mean() - v5.mean()),
                                "shapley_acuracia_maioria": float(sh[i]), "itens_em_que_acerta_e_a_maioria_dos_outros_5_erra": resgata, "itens_em_que_erra_e_a_maioria_dos_outros_5_acerta": arrasta,
                                "erros_unicos(so_ele_erra)": int(((X[:, i] == 0) & (X.sum(1) == k - 1)).sum()), "acertos_unicos(so_ele_acerta)": int(((X[:, i] == 1) & (X.sum(1) == 1)).sum()),
                                "custo_usd": float(custo[i]), "custo_por_decisao_correta_usd": float(custo[i] / X[:, i].sum()),
                                "n_eff_do_grupo_sem_o_agente": diversidade(Xerr[:, outros])["n_eff_media_matriz"], "pr_do_grupo_sem_o_agente": diversidade(Xerr[:, outros])["participation_ratio"]}
    # conselhos
    sub = subconjuntos(X, ag)
    res["conselhos_por_tamanho"] = {str(r): {"media": float(np.mean([s["acuracia"] for s in sub if s["k"] == r])), "min": float(min(s["acuracia"] for s in sub if s["k"] == r)), "max": float(max(s["acuracia"] for s in sub if s["k"] == r))} for r in range(1, k + 1)}
    res["conselho_6"] = {"acuracia": float(valor_maioria(X, range(k)).mean()), "custo_usd": float(custo.sum()), "custo_por_decisao_correta_usd": float(custo.sum() / valor_maioria(X, range(k)).sum())}
    # dependência da calculadora (referência determinística em Python)
    v6 = valor_maioria(X, range(k)); calc = np.isin(dims, DIMS_CALCULO)
    X7 = np.column_stack([X, ref]); v7 = valor_maioria(X7, range(k + 1))
    roteado = np.where(calc, ref, v6)
    res["calculadora"] = {"referencia_sozinha": float(ref.mean()), "ia_media_individual": float(acc.mean()), "maioria_6_ia": float(v6.mean()), "maioria_6_ia_mais_referencia_como_7o_voto": float(v7.mean()),
                          "roteado(calculadora nas dims de cálculo, maioria nas demais)": float(roteado.mean()), "custo_marginal_calculadora_usd": 0.0,
                          "por_bloco": {"dims_de_calculo": {"n": int(calc.sum()), "media_ia": float(X[calc].mean()), "maioria_6": float(v6[calc].mean()), "referencia": float(ref[calc].mean())},
                                        "demais_dims": {"n": int((~calc).sum()), "media_ia": float(X[~calc].mean()), "maioria_6": float(v6[~calc].mean()), "referencia": float(ref[~calc].mean())}},
                          "aviso": "a referência é solucionador determinístico do próprio gerador de itens (mesma família de moldes): não é concorrente independente nem mede dificuldade real"}
    b = int(((roteado == 1) & (v6 == 0)).sum()); c = int(((roteado == 0) & (v6 == 1)).sum())
    res["calculadora"]["roteado_vs_maioria_mcnemar_(empates_viram_discordancia_parcial_ignorada)"] = E.mcnemar(int(((ref == 1) & (v6 < 1) & calc).sum()), int(((ref == 0) & (v6 == 1) & calc).sum()))
    por_dim = {}
    for dd in dict.fromkeys(dims):
        m = dims == dd
        por_dim[dd] = {"n": int(m.sum()), "agentes": [float(x) for x in X[m].mean(0)], "maioria_6": float(v6[m].mean()), "referencia": float(ref[m].mean()), "melhor_individual": float(X[m].mean(0).max())}
    res["por_dimensao"] = por_dim
    # quando a maioria piora
    best = int(np.argmax(acc))
    res["maioria_pior"] = {"itens_maioria_erra_e_algum_agente_acerta": int(((v6 == 0) & (X.sum(1) > 0)).sum()), "itens_maioria_erra": int((v6 == 0).sum()),
                           "itens_maioria_erra_e_melhor_individual_(escolhido_ex_post)_acerta": int(((v6 == 0) & (X[:, best] == 1)).sum()), "melhor_individual_ex_post": ag[best],
                           "itens_melhor_individual_erra_e_maioria_acerta": int(((v6 == 1) & (X[:, best] == 0)).sum()),
                           "dims_onde_maioria_menor_que_melhor_individual_da_dimensao": [dd for dd, v in por_dim.items() if v["maioria_6"] < v["melhor_individual"] - 1e-12],
                           "dims_onde_maioria_menor_que_a_media_dos_agentes": [dd for dd, v in por_dim.items() if v["maioria_6"] < np.mean(v["agentes"]) - 1e-12],
                           "dims_onde_maioria_igual_ou_menor_que_referencia": [dd for dd, v in por_dim.items() if v["maioria_6"] <= v["referencia"]]}
    # 63 combinações: exploratório
    res["combinacoes_63"] = {"aviso": "EXPLORATÓRIO. Escolher a melhor das 63 e medi-la nos mesmos itens superestima (maldição do vencedor). Nenhuma combinação é promovida.",
                             "selecao_com_split": selecao_com_split(X, dims, custo), "testes_vs_media_individual": testes_63(X, ag)}
    t = res["combinacoes_63"]["testes_vs_media_individual"]
    res["combinacoes_63"]["resumo"] = {"melhor_acuracia_bruta": max(x["acuracia"] for x in t), "n_significativas_p<0,05_sem_correcao": sum(x["p"] < .05 for x in t),
                                       "n_significativas_Holm<0,05": sum(x["p_holm"] < .05 for x in t), "n_significativas_BH<0,05": sum(x["p_bh"] < .05 for x in t)}
    # relatório antigo (118 itens comuns): reprodução do 2,75
    res["reproducao_2_75"] = {"formula": "N/(1+(N-1) rho_medio) com rho_medio = média dos phi dos erros", "rho_medio_180_itens": todos["rho_medio_erros"], "n_eff_com_rho_medio_180": todos["n_eff_media_rho_uniforme"],
                              "valor_do_relatorio_24T": 2.75, "rho_do_relatorio_24T_(118 itens comuns)": 0.24, "n_eff_com_rho_0.24": E.n_eff_media(6, 0.24)}
    # verificação analítica: rho uniforme
    Ru = np.full((6, 6), .55); np.fill_diagonal(Ru, 1.0); lu = E.autovalores(Ru)
    res["verificacao_rho_uniforme_0_55"] = {"autovalores": [float(x) for x in lu], "participation_ratio_numerico": E.participation_ratio(lu), "participation_ratio_analitico_6/(1+5rho^2)": 6 / (1 + 5 * .55 ** 2),
                                            "n_eff_media_numerico": E.n_eff_media_matriz(Ru), "n_eff_media_analitico_6/(1+5rho)": 6 / (1 + 5 * .55)}
    return res


if __name__ == "__main__":
    r = analisar()
    SAIDA.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("gravado", SAIDA)
