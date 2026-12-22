"""E1 fatorial: tamanho de amostra, poder e custo (sem API, sem tabelas inventadas: tudo calculado aqui a partir de premissas DECLARADAS).

Metodo: poder EXATO do McNemar condicional (ic_amostra.poder, enumeracao) aplicado ao numero EFETIVO de pares = pares / DEFF (DEFF = 1,8: 3 agentes no mesmo
item, correlacao ~0,40, o mesmo criterio do M10), e verificacao por simulacao Monte Carlo do teste primario REAL (permutacao por sinal dos itens, exata) com
agrupamento por modelo de copia (desfecho compartilhado no item, correlacao entre agentes = 0,40).
Premissas de efeito sao HIPOTESES (nao medidas): so o acerto-base 0,61 vem da 24-T. Uso: python e1f_poder.py  -> e1f_poder.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[0] / "inteligencia_coletiva"))
sys.path.insert(0, str(AQUI))
import ic_amostra as A  # noqa: E402
import ic_estat as E  # noqa: E402
import e1f_analise as AN  # noqa: E402
import e1f_desenho as DS  # noqa: E402

SAIDA = AQUI / "e1f_poder.json"
DEFF = DS.DEFF
ICC = 0.40
ALFA_HOLM_PRIMEIRO_PASSO = 0.05 / 4          # 4 contrastes primarios: o menor p precisa passar de alfa/4 (poder conservador; os passos seguintes sao menos exigentes)
N_ITENS_PRINCIPAL = 2 * DS.N_PRINCIPAL_POR_DIM
# cenarios de efeito (HIPOTESES). acc0: acerto do braco-base. D = delta + 2r (r = "estragados"); usamos r = 0,05 ("D_moderada") e r = 0,10 ("D_alta").
CENARIOS = {
    "P1": {"acc0": 0.61, "deltas": {"pessimista": 0.10, "central": 0.20, "otimista": 0.30}, "nota": "ordem dos campos, mesmas 30 palavras"},
    "P2": {"acc0": 0.61, "deltas": {"pessimista": 0.10, "central": 0.20, "otimista": 0.30}, "nota": "ferramenta disponivel, sem mandar usar"},
    "P3": {"acc0": 0.80, "deltas": {"pessimista": 0.03, "central": 0.06, "otimista": 0.10}, "nota": "instrucao dado que a ferramenta existe (base ja alta: teto)"},
    "P4": {"acc0": 0.61, "deltas": {"pessimista": 0.15, "central": 0.25, "otimista": 0.35}, "nota": "pacote inteiro contra o original (pergunta do E1 M10)"},
}
R_NIVEIS = {"D_moderada": 0.05, "D_alta": 0.10}


def _D(delta: float, r: float, acc0: float) -> float:
    lim = A.limites(acc0, delta)
    return min(delta + 2 * r, lim["D_max"])


def n_itens_para(acc0: float, delta: float, D: float, alvo: float, alfa: float) -> dict:
    r = A.n_minimo(acc0, delta, D, alvo, "exato", alfa)
    pares_efetivos = r["n_robusto"]
    return {"pares_efetivos_exato": pares_efetivos, "itens_com_3_agentes": math.ceil(pares_efetivos * DEFF / 3), "itens_com_1_agente": pares_efetivos}


def tabela_contrastes() -> dict:
    out = {}
    n_ef = int(2 * 0 + N_ITENS_PRINCIPAL * 3 / DEFF)
    for cid, c in CENARIOS.items():
        linhas = []
        for nome, delta in c["deltas"].items():
            for rn, r in R_NIVEIS.items():
                D = _D(delta, r, c["acc0"])
                linhas.append({"efeito": nome, "delta": delta, "discordancia": rn, "D": round(D, 3),
                               "poder_exato_alfa_holm_com_80_itens_x_3_agentes": round(A.poder(n_ef, c["acc0"], delta, D, "exato", ALFA_HOLM_PRIMEIRO_PASSO), 3),
                               "poder_exato_alfa_0_05_com_80_itens_x_3_agentes": round(A.poder(n_ef, c["acc0"], delta, D, "exato", 0.05), 3),
                               "n_para_80pct_alfa_holm": n_itens_para(c["acc0"], delta, D, 0.8, ALFA_HOLM_PRIMEIRO_PASSO),
                               "n_para_80pct_alfa_0_05": n_itens_para(c["acc0"], delta, D, 0.8, 0.05)})
        out[cid] = {"acc0": c["acc0"], "nota": c["nota"], "n_pares_efetivos_do_desenho_principal": n_ef, "cenarios": linhas}
    return out


# ------------------------------------------------------------------ simulacao Monte Carlo do teste primario real (agrupado)
def simular_poder(n_itens: int, n_agentes: int, q: float, r: float, alfa: float, n_sim: int = 1000, semente: int = 20261222, icc: float = ICC) -> float:
    """Modelo de copia: cada item tem um desfecho compartilhado s_i em {+1 (so o novo acerta), -1 (so a base acerta), 0} com probabilidades (q, r, 1-q-r);
    cada agente COPIA s_i com probabilidade kappa = sqrt(icc) e senao sorteia um desfecho independente com as mesmas probabilidades. Preserva q e r por par e
    a correlacao entre agentes do mesmo item = kappa^2 = icc (0,40), COM direcao compartilhada (hipotese mais adversa que um efeito de item que so escala a taxa)."""
    rng = np.random.default_rng(semente)
    kappa = math.sqrt(icc)
    pr = np.array([q, r, 1 - q - r])
    rej = 0
    for _ in range(n_sim):
        s = rng.choice([1, -1, 0], size=n_itens, p=pr)
        ind = rng.choice([1, -1, 0], size=(n_itens, n_agentes), p=pr)
        copia = rng.random((n_itens, n_agentes)) < kappa
        d = np.where(copia, s[:, None], ind).sum(axis=1)
        rej += AN.p_permutacao_sinal([int(x) for x in d]) <= alfa
    return rej / n_sim


def verificacao_simulada(n_sim: int = 600) -> list[dict]:
    out = []
    for nome, acc0, delta, r, alfa in (("P1 central D_moderada", 0.61, 0.20, 0.05, ALFA_HOLM_PRIMEIRO_PASSO), ("P2 central D_alta", 0.61, 0.20, 0.10, ALFA_HOLM_PRIMEIRO_PASSO),
                                       ("P4 central D_moderada", 0.61, 0.25, 0.05, ALFA_HOLM_PRIMEIRO_PASSO)):
        q = delta + r
        D = _D(delta, r, acc0)
        out.append({"cenario": nome, "acc0": acc0, "delta": delta, "q": round(q, 3), "r": r, "alfa": alfa, "itens": N_ITENS_PRINCIPAL, "agentes": 3,
                    "poder_simulado_permutacao_por_item": simular_poder(N_ITENS_PRINCIPAL, 3, q, r, alfa, n_sim),
                    "poder_aprox_exato_n_efetivo": round(A.poder(int(N_ITENS_PRINCIPAL * 3 / DEFF), acc0, delta, D, "exato", alfa), 3), "n_sim": n_sim})
    # tamanho do teste sob H0 (q = r): deve ficar <= alfa
    out.append({"cenario": "tamanho sob H0 (q = r = 0,10)", "alfa": ALFA_HOLM_PRIMEIRO_PASSO, "taxa_de_rejeicao_simulada": simular_poder(N_ITENS_PRINCIPAL, 3, 0.10, 0.10, ALFA_HOLM_PRIMEIRO_PASSO, n_sim), "n_sim": n_sim})
    return out


def interacao_n(D: float = 0.40, alvo: float = 0.8, alfa: float = 0.05) -> dict:
    """Aproximacao normal para o contraste de segunda ordem (BC - C) - (B - A): var por item ~ 2D (dois contrastes independentes de discordancia D).
    n = (z_{alfa/2} + z_{poder})^2 * 2D / delta_I^2 (em itens, 1 agente); com 3 agentes multiplica-se por DEFF/3."""
    z = E.ND.inv_cdf(1 - alfa / 2) + E.ND.inv_cdf(alvo)
    return {"D_assumida": D, "poder": alvo, "alfa": alfa,
            "itens_1_agente_por_efeito": {str(dI): math.ceil(z * z * 2 * D / dI ** 2) for dI in (0.10, 0.20, 0.30, 0.40)},
            "itens_3_agentes_por_efeito": {str(dI): math.ceil(z * z * 2 * D / dI ** 2 * DEFF / 3) for dI in (0.10, 0.20, 0.30, 0.40)},
            "metodo": "aproximacao normal (NAO exata); o desenho principal (80 itens x 3 agentes) detecta interacao >= ~0,22 com poder 80% (alfa 0,05, sem multiplicidade); tratar I1 como exploratorio"}


def piloto(n_pares: int = 24) -> dict:
    """Informatividade do piloto (1 agente, 24 itens): NAO testa hipoteses; mede D, tokens, falhas e se efeitos GRANDES existem."""
    acc0 = 0.47                       # MAGNUS em matematica+calibracao na 24-T: 14/30
    poder_grande = {f"delta={d}, D={D}": round(A.poder(n_pares, acc0, d, D, "exato", 0.05), 3) for d, D in ((0.30, 0.50), (0.40, 0.50), (0.25, 0.40), (0.15, 0.30))}
    ic_D = {}
    for D in (0.2, 0.4, 0.6):
        k = round(D * n_pares)
        lo, hi = E.clopper_pearson(k, n_pares)
        ic_D[str(D)] = [round(lo, 3), round(hi, 3), round((hi - lo) / 2, 3)]
    falha = {f"taxa_real={p}": round(1 - (1 - p) ** n_pares, 3) for p in (0.05, 0.10, 0.20)}
    return {"pares": n_pares, "acerto_base_assumido_MAGNUS": acc0, "poder_mcnemar_exato_alfa_0_05": poder_grande, "ic95_clopper_pearson_da_discordancia_D_[lo,hi,meia_largura]": ic_D,
            "prob_de_ver_ao_menos_1_falha_de_ferramenta_em_n_itens": falha,
            "leitura": "24 itens detectam so efeitos grandes (>= ~0,30 com D ~ 0,5: poder ~ 0,5-0,8); estimam D com meia-largura ~ 0,2; servem para tokens, chamadas, falhas de formato/ferramenta e para checar se A cai perto de 0,47 em itens novos. NAO decidem hipoteses."}


def gerar(n_sim: int = 600) -> dict:
    return {"metodo": __doc__.strip().splitlines()[0], "deff": DEFF, "icc": ICC, "premissa": "efeitos sao hipoteses; so acc0 = 0,61 (55/90 dos 3 agentes) e 0,47 (MAGNUS 14/30) vem da 24-T",
            "alfa_holm_primeiro_passo": ALFA_HOLM_PRIMEIRO_PASSO, "contrastes": tabela_contrastes(), "verificacao_simulada": verificacao_simulada(n_sim),
            "interacao": interacao_n(), "piloto": piloto(), "custos": DS.desenhos()}


def main():
    SAIDA.write_text(json.dumps(gerar(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print("ok", SAIDA)


if __name__ == "__main__":
    main()
