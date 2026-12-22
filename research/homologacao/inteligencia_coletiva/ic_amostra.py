"""M10 / Missão 1: calculadora reprodutível de tamanho de amostra e poder para avaliações PAREADAS (McNemar), sem scipy, sem rede.

Notação (mesmos n itens avaliados pelas duas versões, A = inicial e B = melhorada):
  acc0 = P(A acerta);  delta = P(B acerta) - P(A acerta) (> 0);
  q = P(B acerta e A erra)  (itens "corrigidos");  r = P(A acerta e B erra)  (itens "estragados");  q - r = delta;
  D = q + r = proporção de DISCORDÂNCIAS (o fator decisivo); n = número de itens pareados.
Restrições a partir das marginais (as quatro células da tabela 2x2 devem ser >= 0):
  ambas certas   = acc0 - r          >= 0  =>  r <= acc0
  ambas erradas  = 1 - acc0 - q      >= 0  =>  q <= 1 - acc0  =>  r <= 1 - acc0 - delta
  logo  0 <= r <= r_max = min(acc0, 1 - acc0 - delta)  e  D = delta + 2 r  em  [delta, delta + 2 r_max].
  Viável só se 1 - acc0 - delta >= 0 (B não pode passar de 100%).
Testes (mesma estatística condicional: dados N = b + c discordantes, b ~ Bin(N, q/D) sob H1 e Bin(N, 1/2) sob H0):
  'exato'     binomial condicional bilateral (p = min(1, 2 P(X <= min(b,c)))), tamanho <= alfa garantido;
  'assint'    McNemar (b-c)^2/(b+c) > z(1-alfa/2)^2 (qui-quadrado 1 gl, sem correção);
  'assint_cc' McNemar com correção de continuidade (|b-c|-1)^2/(b+c).
Poder EXATO (enumeração, não aproximação): soma sobre N ~ Bin(n, D) de P(rejeitar | N, theta = q/D).
Fórmula padrão (Connor 1987, assintótica sem correção): n = (z_{a/2} sqrt(D) + z_b sqrt(D - delta^2))^2 / delta^2.
Uso: python ic_amostra.py --acc 0.90 --delta 0.03 --poder 0.8 --disc 0.10     |     python ic_amostra.py --gerar
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import NormalDist

import numpy as np

RAIZ = Path(__file__).resolve().parents[3]
SAIDA_JSON = RAIZ / "docs" / "homologacao" / "dados" / "m10_calculadora_amostra.json"
ND = NormalDist()
TESTES = ("exato", "assint", "assint_cc")
SEMENTE = 20261221
N_SIM = 20000
_LF = np.concatenate([[0.0], np.cumsum(np.log(np.arange(1, 400001, dtype=float)))])  # log fatorial


def limites(acc0: float, delta: float) -> dict:
    """Limites matematicamente possíveis de r, q e D dadas as marginais."""
    folga = 1 - acc0 - delta
    if folga < -1e-12 or delta <= 0:
        return {"viavel": False, "motivo": "acc0 + delta > 1" if folga < 0 else "delta deve ser > 0"}
    r_max = min(acc0, max(folga, 0.0))
    return {"viavel": True, "acc0": acc0, "acc1": round(acc0 + delta, 10), "delta": delta, "r_min": 0.0, "r_max": r_max,
            "q_min": delta, "q_max": delta + r_max, "D_min": delta, "D_max": delta + 2 * r_max,
            "degenerado": r_max < 1e-12}


def _z(alfa: float) -> float:
    return ND.inv_cdf(1 - alfa / 2)


def n_padrao(D: float, delta: float, alfa: float = 0.05, poder: float = 0.8) -> float:
    """Fórmula padrão de Connor (1987), assintótica, sem correção de continuidade (valor real, antes de arredondar)."""
    if D < delta - 1e-12:
        raise ValueError("D < delta é impossível (D = delta + 2r)")
    return (_z(alfa) * math.sqrt(D) + ND.inv_cdf(poder) * math.sqrt(max(D - delta ** 2, 0.0))) ** 2 / delta ** 2


def n_independente(acc0: float, delta: float, alfa: float = 0.05, poder: float = 0.8) -> float:
    """Para comparação: n por grupo se as duas versões fossem avaliadas em itens DIFERENTES (duas proporções independentes)."""
    p1, p2 = acc0, acc0 + delta
    pm = (p1 + p2) / 2
    return (_z(alfa) * math.sqrt(2 * pm * (1 - pm)) + ND.inv_cdf(poder) * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2 / delta ** 2


def _logpmf(N: int, theta: float) -> np.ndarray:
    b = np.arange(N + 1)
    if theta <= 0:
        out = np.full(N + 1, -np.inf); out[0] = 0.0; return out
    if theta >= 1:
        out = np.full(N + 1, -np.inf); out[N] = 0.0; return out
    return _LF[N] - _LF[b] - _LF[N - b] + b * math.log(theta) + (N - b) * math.log1p(-theta)


_KCACHE: dict = {}


def k_critico(N: int, teste: str, alfa: float) -> int:
    """Maior k tal que 'rejeitar se min(b,c) <= k'. -1 = nunca rejeita."""
    chave = (N, teste, alfa)
    if chave in _KCACHE:
        return _KCACHE[chave]
    if N == 0:
        k = -1
    elif teste == "exato":
        m = (N - 1) // 2
        bb = np.arange(m + 1)
        cdf = np.cumsum(np.exp(_LF[N] - _LF[bb] - _LF[N - bb] - N * math.log(2)))
        ok = np.nonzero(np.minimum(1.0, 2 * cdf) <= alfa + 1e-12)[0]
        k = int(ok.max()) if ok.size else -1
    else:
        z = _z(alfa)
        cc = 1.0 if teste == "assint_cc" else 0.0
        lim = (N - cc - z * math.sqrt(N)) / 2          # rejeita se b < lim
        k = math.ceil(lim - 1e-12) - 1
        k = max(-1, min(k, (N - 1) // 2))
    _KCACHE[chave] = k
    return k


def _faixa_N(n: int, D: float) -> tuple[int, int]:
    sd = math.sqrt(n * D * (1 - D)) + 1.0
    return max(0, int(n * D - 6.5 * sd)), min(n, int(n * D + 6.5 * sd) + 1)


def _cauda_inferior(Ns: np.ndarray, ks: np.ndarray, theta: float) -> np.ndarray:
    """P(b <= k_N) para b ~ Bin(N, theta), vetorizado em N (em blocos para limitar memória)."""
    out = np.zeros(len(Ns))
    if theta <= 0:
        out[ks >= 0] = 1.0
        return out
    if theta >= 1:
        return out
    lt, l1t = math.log(theta), math.log1p(-theta)
    kmax = int(ks.max()) if len(ks) else -1
    if kmax < 0:
        return out
    bb = np.arange(kmax + 1)[None, :]
    passo = max(1, int(2_000_000 // (kmax + 1)))
    for i in range(0, len(Ns), passo):
        N = Ns[i:i + passo, None]; k = ks[i:i + passo, None]
        bn = np.minimum(bb, N)
        lp = _LF[N] - _LF[bn] - _LF[N - bn] + bn * lt + (N - bn) * l1t
        out[i:i + passo] = np.where(bb <= k, np.exp(lp), 0.0).sum(axis=1)
    return out


def prob_rejeitar(n: int, q: float, r: float, teste: str, alfa: float = 0.05) -> float:
    """Probabilidade EXATA de rejeitar H0 (q = r) com n itens pareados e probabilidades (q, r) de discordância. Com q = r é o tamanho real do teste."""
    D = q + r
    if D <= 0 or n <= 0:
        return 0.0
    theta = q / D
    lo, hi = _faixa_N(n, D)
    Ns = np.arange(lo, hi + 1)
    pN = np.exp(_LF[n] - _LF[Ns] - _LF[n - Ns] + Ns * math.log(D) + (n - Ns) * (math.log1p(-D) if D < 1 else -np.inf))
    ks = np.array([k_critico(int(N), teste, alfa) for N in Ns])
    rej = _cauda_inferior(Ns, ks, theta) + _cauda_inferior(Ns, ks, 1 - theta)
    return float(min(float((pN * rej).sum()), 1.0))


def poder(n: int, acc0: float, delta: float, D: float, teste: str = "exato", alfa: float = 0.05) -> float:
    r = (D - delta) / 2
    return prob_rejeitar(n, r + delta, r, teste, alfa)


def n_minimo(acc0: float, delta: float, D: float, alvo: float, teste: str = "exato", alfa: float = 0.05) -> dict:
    """Menor n com poder exato >= alvo ('n_min') e menor n a partir do qual o poder fica >= alvo numa janela seguinte ('n_robusto'; o poder do teste exato é dente de serra)."""
    n0 = max(2, int(n_padrao(D, delta, alfa, alvo)))
    _c: dict = {}
    f = lambda n: _c.setdefault(n, poder(n, acc0, delta, D, teste, alfa))
    lo, hi = n0, n0
    if f(n0) >= alvo:
        while lo > 2 and f(lo) >= alvo:
            lo = max(2, int(lo * 0.9))
    else:
        while f(hi) < alvo:
            hi = int(hi * 1.1) + 1
        lo = hi
        while lo > 2 and f(lo) >= alvo:
            lo = max(2, int(lo * 0.9))
    hi = max(hi, int(n0 * 1.0))
    while f(hi) < alvo:
        hi = int(hi * 1.1) + 1
    # agora f(lo) < alvo (ou lo = 2) e f(hi) >= alvo
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if f(mid) >= alvo:
            hi = mid
        else:
            lo = mid
    W = 10 if hi < 3000 else 3          # janela do dente de serra (desprezível para n grande)
    ini = max(2, hi - W)
    n_min = next((n for n in range(ini, hi + 1) if f(n) >= alvo), hi)
    ultimo_ruim = max([n for n in range(n_min, hi + W + 1) if f(n) < alvo], default=n_min - 1)
    return {"n_min": n_min, "n_robusto": ultimo_ruim + 1, "poder_em_n_min": round(f(n_min), 4), "n_formula_padrao": math.ceil(n_padrao(D, delta, alfa, alvo))}


def simular(n: int, q: float, r: float, teste: str, alfa: float = 0.05, n_sim: int = N_SIM, semente: int = SEMENTE) -> float:
    """Monte Carlo: fração de rejeições em n_sim tabelas pareadas multinomiais (semente fixa)."""
    rng = np.random.default_rng(semente)
    c = rng.multinomial(n, [q, r, max(0.0, 1 - q - r)], size=n_sim)
    b, cc_ = c[:, 0], c[:, 1]
    N = b + cc_
    kmax = int(N.max())
    tab = np.array([k_critico(i, teste, alfa) for i in range(kmax + 1)])
    return float(np.mean(np.minimum(b, cc_) <= tab[N]))


def grade_D(lim: dict, delta: float) -> list[tuple[str, float]]:
    """Discordâncias avaliadas: mínimo possível, máximo possível e os valores plausíveis (2, 5, 10, 20%) que couberem em [D_min, D_max]."""
    g = [("D_min", lim["D_min"])]
    for d in (0.02, 0.05, 0.10, 0.20):
        if lim["D_min"] + 1e-9 < d < lim["D_max"] - 1e-9:
            g.append((f"{int(d*100)}%", d))
    if lim["D_max"] > lim["D_min"] + 1e-9:
        g.append(("D_max", lim["D_max"]))
    return g


def cenario(acc0: float, delta: float, alvo: float, alfa: float = 0.05, mc: bool = True) -> dict:
    lim = limites(acc0, delta)
    out = {"acc0": acc0, "delta": delta, "poder_alvo": alvo, "alfa": alfa, "limites": lim}
    if not lim["viavel"]:
        return out
    out["n_independente_por_grupo"] = math.ceil(n_independente(acc0, delta, alfa, alvo)) if acc0 + delta < 1 else None
    linhas = []
    for nome, D in grade_D(lim, delta):
        lin = {"D_rotulo": nome, "D": round(D, 6), "r": round((D - delta) / 2, 6), "q": round((D + delta) / 2, 6)}
        for t in TESTES:
            res = n_minimo(acc0, delta, D, alvo, t, alfa)
            lin[t] = res
            if mc:
                n = res["n_min"]; q, r = lin["q"], lin["r"]
                lin[t]["mc_poder"] = round(simular(n, q, r, t, alfa), 4)
                lin[t]["mc_tamanho_sob_H0"] = round(simular(n, D / 2, D / 2, t, alfa), 4)
                lin[t]["tamanho_exato_sob_H0"] = round(prob_rejeitar(n, D / 2, D / 2, t, alfa), 4)
        # formula padrão: poder real do teste exato e do próprio assintótico no n da fórmula
        nf = lin["exato"]["n_formula_padrao"]
        lin["na_formula_padrao"] = {"n": nf, "poder_exato_do_teste_exato": round(poder(nf, acc0, delta, D, "exato", alfa), 4),
                                    "poder_do_assintotico": round(poder(nf, acc0, delta, D, "assint", alfa), 4),
                                    "tamanho_real_do_assintotico": round(prob_rejeitar(nf, D / 2, D / 2, "assint", alfa), 4),
                                    "discordancias_esperadas": round(nf * D, 1)}
        linhas.append(lin)
    out["por_discordancia"] = linhas
    return out


def gerar(mc: bool = True) -> dict:
    res = {"metodo": __doc__.split("\n")[0], "alfa": 0.05, "semente": SEMENTE, "n_simulacoes_por_ponto": N_SIM, "cenarios": []}
    for acc0 in (0.87, 0.90, 0.93, 0.95):
        for delta in (0.01, 0.02, 0.03, 0.05):
            for alvo in (0.8, 0.9):
                res["cenarios"].append(cenario(acc0, delta, alvo, 0.05, mc))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="Tamanho de amostra para avaliações pareadas (McNemar)")
    ap.add_argument("--acc", type=float); ap.add_argument("--delta", type=float)
    ap.add_argument("--poder", type=float, default=0.8); ap.add_argument("--alfa", type=float, default=0.05)
    ap.add_argument("--disc", type=float, help="proporção de discordâncias D = P(b)+P(c); omita para ver D_min e D_max")
    ap.add_argument("--gerar", action="store_true", help="grava o JSON completo (com Monte Carlo)")
    ap.add_argument("--sem-mc", action="store_true")
    a = ap.parse_args(argv)
    if a.gerar:
        d = gerar(not a.sem_mc)
        SAIDA_JSON.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("gravado", SAIDA_JSON); return 0
    if a.acc is None or a.delta is None:
        ap.error("--acc e --delta são obrigatórios (ou use --gerar)")
    lim = limites(a.acc, a.delta)
    print(json.dumps(lim, ensure_ascii=False))
    if not lim["viavel"]:
        return 1
    ds = [a.disc] if a.disc is not None else [lim["D_min"], lim["D_max"]]
    for D in ds:
        if D < lim["D_min"] - 1e-12 or D > lim["D_max"] + 1e-12:
            print(f"D={D} impossível: deve estar em [{lim['D_min']:.4f}, {lim['D_max']:.4f}]"); return 1
        print(f"D={D:.4f}", {t: n_minimo(a.acc, a.delta, D, a.poder, t, a.alfa) for t in TESTES})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
