"""Piloto A/E: custo no pior caso, teto mecânico de US$ 0,50 e poder estatístico (cálculo local, determinístico).

NÃO faz chamada a nenhuma API, NÃO lê credencial, NÃO gera nem lê o holdout, NÃO altera o protocolo congelado
(research/fase24/experimento_ae/protocolo.json). Só importa funções de montagem de itens e de preço do código congelado
(leitura) e grava docs/homologacao/dados/piloto_ae_poder.json.

Uso:  PYTHONPATH=src python research/homologacao/piloto_ae_poder.py [--rapido]
Sementes fixas (inteiros declarados abaixo): reexecutar reproduz o JSON bit a bit (mesma versão do numpy).
"""
from __future__ import annotations

import json
import sys
import tempfile
from collections import defaultdict
from math import comb
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
SAIDA = RAIZ / "docs" / "homologacao" / "dados" / "piloto_ae_poder.json"
SEMENTE_PODER = 20261221          # semente deste cálculo (não é a do holdout nem a do pré-registro das hipóteses)
PILOTO = ("PULSE", "MAGNUS", "CHALLENGER")
TETO_ABSOLUTO_USD = 0.50
FRACAO_COM_MEMORIA = 323 / 450    # fração das chamadas de teste que têm braço B/D (tabela do protocolo, supondo todas as lições aprovadas)
# Grupos do teste de troca de sinais (molde): 4 dimensões geradas + 7 moldes de linguagem natural (30 itens, k % 7).
GRUPOS_TESTE = (20, 20, 30, 20, 5, 5, 4, 4, 4, 4, 4)


# ------------------------------------------------------------------------------------------------ estatística exata
def mcnemar_exato_p(b: int, c: int) -> float:
    """p bilateral exato (binomial 1/2 sobre os pares discordantes b e c)."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n)


def poder_mcnemar(n_itens: int, discordancia: float, delta: float, alpha: float) -> float:
    """Poder EXATO do McNemar bilateral. discordancia = P(item discordante); delta = P(só B certo) - P(só A certo).
    Descritivo: ignora a dependência entre itens do mesmo molde (o teste primário do protocolo é o de troca de sinais)."""
    if abs(delta) > discordancia + 1e-12:
        raise ValueError("|delta| não pode exceder a discordância")
    q, d = discordancia, delta
    a, h = (q + d) / 2, (q - d) / 2          # P(só B certo), P(só A certo)
    poder = 0.0
    for ndisc in range(n_itens + 1):
        pn = comb(n_itens, ndisc) * q ** ndisc * (1 - q) ** (n_itens - ndisc)
        if pn < 1e-15:
            continue
        pb = a / q if q > 0 else 0.5
        for b in range(ndisc + 1):
            if mcnemar_exato_p(b, ndisc - b) <= alpha + 1e-12:
                poder += pn * comb(ndisc, b) * pb ** b * (1 - pb) ** (ndisc - b)
    return poder


def _padroes_de_sinais(k: int) -> np.ndarray:
    idx = np.arange(2 ** k)
    return np.where(((idx[:, None] >> np.arange(k)) & 1) == 1, 1.0, -1.0)


def p_valor_troca_sinais(somas_por_grupo, padroes: np.ndarray | None = None) -> np.ndarray:
    """p exato do teste de troca de sinais por grupo (mesma estatística do protocolo: |soma das diferenças|).
    Aceita um vetor (k,) ou uma matriz (reps, k)."""
    g = np.atleast_2d(np.asarray(somas_por_grupo, dtype=float))
    m = padroes if padroes is not None else _padroes_de_sinais(g.shape[1])
    obs = np.abs(g.sum(axis=1))
    out = np.empty(len(g))
    for i in range(0, len(g), 500):
        blk = np.abs(g[i:i + 500] @ m.T)
        out[i:i + 500] = (blk >= obs[i:i + 500, None] - 1e-9).mean(axis=1)
    return out


def escalar_grupos(tamanhos, f: float) -> list[int]:
    return [max(1, round(s * f)) for s in tamanhos]


def poder_troca_sinais(tamanhos, a: float, h: float, n_agentes: int, agentes_correlacionados: bool, reps: int, alphas, semente: int,
                       melhora_minima: float = 0.05) -> dict:
    """Poder do critério do protocolo (diferença média >= 0,05 E p < alpha) por simulação com semente fixa.
    a = P(agente: só braço novo certo), h = P(só braço-base certo) por item e agente. A diferença do item é a média dos agentes
    (como no protocolo); correlacionados = todos os agentes têm o mesmo resultado no item (cenário pessimista de variância)."""
    rng = np.random.default_rng(semente)
    k = len(tamanhos)
    n = int(sum(tamanhos))
    soma = np.zeros((reps, k))
    for j, s in enumerate(tamanhos):
        u = rng.random((reps, s, 1 if agentes_correlacionados else n_agentes))
        d = np.where(u < a, 1.0, np.where(u < a + h, -1.0, 0.0))
        soma[:, j] = d.mean(axis=2).sum(axis=1)
    p = p_valor_troca_sinais(soma, _padroes_de_sinais(k))
    media = soma.sum(axis=1) / n
    ok_media = media >= melhora_minima - 1e-9
    return {"n_itens": n, "grupos": k, "diferenca_media_simulada": round(float(media.mean()), 4),
            "poder": {str(al): round(float(((p <= al + 1e-12) & ok_media).mean()), 4) for al in alphas},
            "taxa_p_menor_alpha_sem_exigir_media": {str(al): round(float((p <= al + 1e-12).mean()), 4) for al in alphas}}


# ------------------------------------------------------------------------------------------------ custo (código congelado, só leitura)
def _importar_congelado():
    sys.path.insert(0, str(RAIZ / "src"))
    sys.path.insert(0, str(RAIZ / "research" / "fase24" / "experimento_ae"))
    import experimento as X  # noqa: PLC0415
    from palacio.cognicao import pago_t as P  # noqa: PLC0415
    return X, P


def tabela_custos(agentes=PILOTO) -> dict:
    """Agrega o plano congelado por (etapa, braço, agente): chamadas, tokens de entrada no pior caso (1 token / 2 caracteres + 20, como
    estimar_maximo) e esperados (1 token / 3,3 caracteres), saída esperada 170 (A, B, V) ou 420 (C, D) tokens (premissa do protocolo)."""
    X, P = _importar_congelado()
    todas = {(a, c) for a in agentes for c in set(X.CATEGORIA.values()) | set(X.MT.LICOES)}
    tab = defaultdict(lambda: {"n": 0, "in_pior": 0, "in_esp": 0})
    for etapa in ("validacao", "teste"):
        for braco, ag, it in X.plano(agentes, etapa, todas):
            s = X.sistema(braco, ag, it.prompt, None if etapa == "validacao" else todas)
            t = tab[(etapa, braco, ag)]
            t["n"] += 1
            t["in_pior"] += int((len(s) + len(it.prompt)) / 2) + 20
            t["in_esp"] += int((len(s) + len(it.prompt)) / 3.3)
    pin, pout = P.precos()
    return {"precos_usd_por_milhao": [pin, pout], "max_tokens_original": P.MAX_TOKENS,
            "linhas": {f"{e}|{b}|{a}": v for (e, b, a), v in sorted(tab.items())}}


def custo_cenario(tab: dict, agentes=PILOTO, bracos_teste=("A", "B", "C", "D"), bracos_validacao=("A", "B", "V"), validacao: bool = True,
                  max_tokens: int = 700, f_teste: float = 1.0, f_validacao: float = 1.0, k_saida: float = 1.0) -> dict:
    """Custo nominal. 'pior' = entrada pessimista + teto de saída inteiro em TODAS as chamadas (definição do protocolo);
    'esperado' = entrada 1/3,3 + saída 170/420 tokens x k_saida (limitada ao teto). Subamostra de itens = escala proporcional (aproximação)."""
    pin, pout = tab["precos_usd_por_milhao"]
    pior = esp = 0.0
    chamadas = 0.0
    for chave, v in tab["linhas"].items():
        etapa, braco, ag = chave.split("|")
        if ag not in agentes:
            continue
        if etapa == "validacao" and (not validacao or braco not in bracos_validacao):
            continue
        if etapa == "teste" and braco not in bracos_teste:
            continue
        f = f_validacao if etapa == "validacao" else f_teste
        saida_esp = min(max_tokens, (420 if braco in ("C", "D") else 170) * k_saida)
        pior += f * (v["in_pior"] * pin + v["n"] * max_tokens * pout) / 1e6
        esp += f * (v["in_esp"] * pin + v["n"] * saida_esp * pout) / 1e6
        chamadas += f * v["n"]
    return {"chamadas": round(chamadas, 1), "pior_caso_usd": round(pior, 4), "esperado_usd": round(esp, 4)}


def multiplicador_ate_teto(tab: dict, teto: float = TETO_ABSOLUTO_USD) -> float:
    """Quantas vezes a saída esperada (170/420 tokens) teria de ser maior para o gasto REAL do plano do protocolo chegar ao teto."""
    lo, hi = 1.0, 20.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if custo_cenario(tab, k_saida=mid, max_tokens=10 ** 6)["esperado_usd"] > teto:
            hi = mid
        else:
            lo = mid
    return round((lo + hi) / 2, 3)


def simular_guarda(k_saida: float | None, teto: float = TETO_ABSOLUTO_USD, parcela: float = 0.25, agentes=PILOTO) -> dict:
    """Passa o plano congelado (validação e depois teste) pela Guarda REAL do código congelado, em livro temporário, sem nenhuma chamada.
    k_saida=None: cada chamada custa o pior caso do protocolo. Senão: entrada esperada + saída esperada x k_saida.
    Produção = 0 no dia e no mês (NÃO VERIFICADO: o consumo real da produção reduz a folga diária)."""
    X, P = _importar_congelado()
    todas = {(a, c) for a in agentes for c in set(X.CATEGORIA.values()) | set(X.MT.LICOES)}
    pin, pout = P.precos()
    with tempfile.TemporaryDirectory() as d:
        g = P.Guarda(Path(d) / "livro.jsonl", 0.0, 0.0, teto_avaliacao=teto, teto_dia_avaliacao=parcela)
        dia_n, feitas, parou = 0, 0, None
        itens_teste, moldes_teste = set(), set()
        for etapa in ("validacao", "teste"):
            for braco, ag, it in X.plano(agentes, etapa, todas):
                s = X.sistema(braco, ag, it.prompt, None if etapa == "validacao" else todas)
                maximo = P.estimar_maximo(s, it.prompt)
                chave = f"{etapa}:{braco}:{it.id}"
                while True:
                    dia = f"2027-01-{1 + dia_n:02d}"
                    try:
                        g.reservar(maximo, dia, ag, chave)
                        break
                    except P.LimiteExcedido as e:
                        if "parcela diária" in str(e) and dia_n < 30:
                            dia_n += 1
                            continue
                        parou = str(e).split(":")[0]
                        break
                if parou:
                    break
                if k_saida is None:
                    custo = maximo
                else:
                    custo = P.custo_usd(int((len(s) + len(it.prompt)) / 3.3), (420 if braco in ("C", "D") else 170) * k_saida)
                g.registrar({"dia": dia, "agente": ag, "chamada": chave, "custo_usd": round(custo, 8), "status": "ok"})
                feitas += 1
                if etapa == "teste":
                    itens_teste.add(it.id)
                    moldes_teste.add(it.meta["molde"])
            if parou:
                break
        total_teste = len(X.itens("teste")) + len(X.itens("externo"))
        return {"k_saida": k_saida, "gasto_usd": round(g.gasto(), 4), "teto_usd": teto, "gasto_dentro_do_teto": g.gasto() <= teto + 1e-9,
                "chamadas_feitas": feitas, "dias_usados": dia_n + 1, "parou_por": parou, "itens_de_teste_tocados": len(itens_teste),
                "itens_de_teste_total": total_teste, "moldes_de_teste_tocados": len(moldes_teste)}


# ------------------------------------------------------------------------------------------------ cenários e saída
ALTERNATIVAS = [
    # id, descrição, parâmetros de custo, exige novo pré-registro?, observação de validade
    ("ALT-0", "Sem mudança no protocolo: a Guarda do código congelado já impede gasto acima do teto autorizado", {}, False,
     "O pior caso de US$ 0,88 é teórico (todas as 1.999 chamadas com saída máxima de 700 tokens); o gasto REAL é limitado a US$ 0,50 pela Guarda. "
     "Risco: se o gasto real exceder o esperado, a coleta para antes do fim (permitido pelo protocolo: 'o que faltar fica como não medido')."),
    ("ALT-1", "Teto de saída de 450 tokens (sem outra mudança)", {"max_tokens": 450}, True,
     "Muda o campo 'teto' gravado e pode cortar respostas dos braços C e D (saída esperada 420): risco de truncamento NÃO VERIFICADO."),
    ("ALT-2", "Teto de saída de 320 tokens", {"max_tokens": 320}, True,
     "Abaixo da saída esperada de C e D (420): truncamento provável nesses braços; invalida a comparação com A. Listada só para mostrar o limite."),
    ("ALT-3", "2 agentes (MAGNUS, CHALLENGER), protocolo igual", {"agentes": ("MAGNUS", "CHALLENGER")}, True,
     "Muda a lista de agentes do protocolo; menos replicação por item."),
    ("ALT-4", "3 agentes, só braços A e B (B-A) e validação", {"bracos_teste": ("A", "B")}, True,
     "Elimina as comparações primárias C-A, D-C e E-D; só responde se a memória validada ajuda."),
    ("ALT-5", "3 agentes, braços A, B, C, D, com 60% dos itens (subamostra pré-declarada por sorteio fixo)", {"f_teste": 0.6, "f_validacao": 0.6}, True,
     "Muda o conjunto de itens (hash dos itens do protocolo) e reduz o poder."),
    ("ALT-6", "2 agentes, A, B, C, D, teto de saída 450", {"agentes": ("MAGNUS", "CHALLENGER"), "max_tokens": 450}, True,
     "Combinação mínima de duas mudanças que leva o pior caso nominal para perto do teto; ver tabela de poder."),
    ("ALT-7", "1 agente (MAGNUS), protocolo igual", {"agentes": ("MAGNUS",)}, True,
     "Cabe no teto nominal, mas só mede um agente: não permite falar de 'agentes' (apenas desse agente) e perde a média entre agentes."),
    ("ALT-8", "3 agentes, A, B, C, D, sem a etapa de validação com braço V (controle de lição errada)", {"bracos_validacao": ("A", "B")}, True,
     "Retira o controle de dano (lição errada de propósito); economiza pouco e remove proteção contra falsa lição."),
]


def gerar(rapido: bool = False) -> dict:
    tab = tabela_custos()
    base = custo_cenario(tab)
    reps = 1500 if rapido else 6000
    # 1) custo nominal por alternativa
    alts = []
    for aid, desc, par, novo, obs in ALTERNATIVAS:
        c = custo_cenario(tab, **par)
        alts.append({"id": aid, "descricao": desc, "parametros": {k: (list(v) if isinstance(v, tuple) else v) for k, v in par.items()},
                     **c, "pior_caso_cabe_no_teto": c["pior_caso_usd"] <= TETO_ABSOLUTO_USD, "exige_novo_pre_registro": novo, "observacao": obs})
    # 2) teto mecânico da Guarda
    guarda = [simular_guarda(None)] + [simular_guarda(k) for k in (1.0, 1.5, 2.0, 3.0)]
    # 3) poder
    alphas = (0.0125, 0.05)
    pontos = []
    desenhos = [("D-protocolo (3 agentes, 120 itens)", 3, 1.0), ("D-2agentes", 2, 1.0), ("D-1agente", 1, 1.0), ("D-60%-itens (3 agentes)", 3, 0.6)]
    for nome, n_ag, f in desenhos:
        for comparacao, fm in (("C-A (todos os itens)", 1.0), ("B-A e D-C (só itens com lição aprovada)", FRACAO_COM_MEMORIA)):
            tam = escalar_grupos(GRUPOS_TESTE, f * fm)
            for q in (0.15, 0.30, 0.50):
                for delta in (0.0, 0.05, 0.10, 0.15, 0.20, 0.30):
                    if delta > q:
                        continue
                    a, h = (q + delta) / 2, (q - delta) / 2
                    for corr in (True, False):
                        if n_ag == 1 and not corr:
                            continue
                        r = poder_troca_sinais(tam, a, h, n_ag, corr, reps, alphas, SEMENTE_PODER)
                        pontos.append({"desenho": nome, "comparacao": comparacao, "agentes": n_ag, "n_itens": r["n_itens"], "discordancia_por_agente": q,
                                       "efeito_delta": delta, "agentes_correlacionados": corr, "poder_p<=0,0125": r["poder"]["0.0125"],
                                       "poder_p<=0,05": r["poder"]["0.05"], "diferenca_media_simulada": r["diferenca_media_simulada"]})
    mcn = []
    for n in (30, 60, 86, 120, 150):
        for q in (0.15, 0.30):
            for delta in (0.05, 0.10, 0.15, 0.20):
                if delta <= q:
                    mcn.append({"n_itens_pareados": n, "discordancia": q, "efeito_delta": delta,
                                "poder_alpha_0,05": round(poder_mcnemar(n, q, delta, 0.05), 4), "poder_alpha_0,0125": round(poder_mcnemar(n, q, delta, 0.0125), 4)})
    minimos = {}
    for desenho in {p["desenho"] for p in pontos}:
        for comp in {p["comparacao"] for p in pontos}:
            for corr in (True, False):
                lin = [p for p in pontos if p["desenho"] == desenho and p["comparacao"] == comp and p["agentes_correlacionados"] == corr and p["discordancia_por_agente"] == 0.30]
                ok = [p["efeito_delta"] for p in sorted(lin, key=lambda p: p["efeito_delta"]) if p["efeito_delta"] > 0 and p["poder_p<=0,0125"] >= 0.8]
                minimos[f"{desenho} | {comp} | correlacionados={corr}"] = ok[0] if ok else None
    return {
        "aviso": "Cálculo local determinístico. Nenhuma chamada paga, nenhuma credencial, holdout não gerado nem lido. NÃO é resultado de aprendizado.",
        "protocolo_original": {"pior_caso_usd": 0.88, "esperado_usd": 0.374, "teto_autorizado_usd": TETO_ABSOLUTO_USD, "reproduzido_agora": base},
        "multiplicador_de_saida_que_leva_o_gasto_real_ao_teto": multiplicador_ate_teto(tab),
        "tabela_custos": tab,
        "alternativas": alts,
        "simulacao_da_guarda": guarda,
        "semente_poder": SEMENTE_PODER, "reps_por_ponto": reps, "grupos_teste": list(GRUPOS_TESTE), "fracao_com_memoria": round(FRACAO_COM_MEMORIA, 4),
        "premissas_do_poder": ["discordância por agente (q) e efeito (delta) são hipóteses de planejamento, NÃO medidas (NÃO VERIFICADO)",
                               "agentes correlacionados = pior caso de variância; independentes = melhor caso; a realidade fica entre os dois",
                               "o item externo (30 do Grok) não entra: seus moldes não foram verificados aqui",
                               "o efeito é homogêneo entre grupos; efeito concentrado em poucos moldes reduz o poder do teste de troca de sinais"],
        "poder_troca_de_sinais": pontos,
        "poder_mcnemar_exato_descritivo": mcn,
        "menor_efeito_com_poder_80pct_p_0_0125_discordancia_0_30": minimos,
    }


def main(argv) -> int:
    res = gerar(rapido="--rapido" in argv)
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"gravado {SAIDA}")
    print("protocolo reproduzido:", res["protocolo_original"]["reproduzido_agora"])
    for a in res["alternativas"]:
        print(a["id"], a["pior_caso_usd"], a["esperado_usd"], "cabe" if a["pior_caso_cabe_no_teto"] else "NAO cabe", "novo_pre_reg" if a["exige_novo_pre_registro"] else "")
    for g in res["simulacao_da_guarda"]:
        print("guarda", g)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
