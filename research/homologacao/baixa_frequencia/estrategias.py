"""Hipóteses H-LF1, H-LF2, H-LF3 (parâmetros CONGELADOS no pré-registro) e comparadores. Todas as funções de sinal usam só
dados até o fechamento do dia d (sem vazamento). Alvo[d] é decidido no fechamento de d e executado na abertura de d+1 (motor_bf)."""
import math

import numpy as np

import motor_bf as M

JANELA_MOM = 30                 # H-LF1 (único parâmetro; não variado)
JANELA_VOL = 20                 # H-LF2
ALVO_VOL = 0.40
BANDA_LF2 = 0.10
HISTERESE_LF3 = 0.05
ANUAL = 365
DIA = 86_400_000


def retorno_janela(c, L=JANELA_MOM):
    c = np.asarray(c, float)
    r = np.full(len(c), np.nan)
    if len(c) > L:
        r[L:] = c[L:] / c[:-L] - 1
    return r


def alvo_lf1(c, L=JANELA_MOM):
    r = retorno_janela(c, L)
    return np.where(np.nan_to_num(r, nan=-1.0) > 0, 1.0, 0.0)


def vol20(c):
    c = np.asarray(c, float)
    out = np.full(len(c), np.nan)
    if len(c) > JANELA_VOL:
        ret = c[1:] / c[:-1] - 1
        w = np.lib.stride_tricks.sliding_window_view(ret, JANELA_VOL)
        out[JANELA_VOL:] = w.std(axis=1, ddof=1) * math.sqrt(ANUAL)
    return out


def tamanho_vol(c, alvo=ALVO_VOL):
    v = vol20(c)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.minimum(1.0, alvo / v)
    t[np.isnan(v)] = np.nan
    return t


def alvo_lf2(c):
    s = alvo_lf1(c)
    return s * np.nan_to_num(tamanho_vol(c), nan=0.0)


def alvo_sma(c, curta=20, longa=50):
    c = np.asarray(c, float)
    n = len(c)
    out = np.zeros(n)
    if n >= longa:
        cs = np.concatenate([[0.0], np.cumsum(c)])
        a = (cs[curta:] - cs[:-curta]) / curta           # índice j -> média dos curta fechamentos terminando em j+curta-1
        b = (cs[longa:] - cs[:-longa]) / longa
        d = np.arange(longa - 1, n)
        out[d] = (a[d - curta + 1] > b[d - longa + 1]).astype(float)
    return out


def decidir_rotacao(atual: int, rb: float, re: float, hist: float = HISTERESE_LF3) -> int:
    """atual: -1 caixa, 0 BTC, 1 ETH. Devolve a nova carteira (100% no ativo escolhido, ou caixa)."""
    r = (rb, re)
    if atual == -1:
        if rb <= 0 and re <= 0:
            return -1
        return 0 if (rb > 0 and (re <= 0 or rb >= re)) else 1
    ra, ro = r[atual], r[1 - atual]
    if ra <= 0:
        return 1 - atual if ro > 0 else -1
    return 1 - atual if ro > ra + hist else atual


def escolha_lf3(t, cb, ce, L=JANELA_MOM):
    """Decisão só nos domingos (fechamento de domingo, executada na abertura de segunda). -1 caixa, 0 BTC, 1 ETH."""
    rb, re = retorno_janela(cb, L), retorno_janela(ce, L)
    dow = ((np.asarray(t) // DIA) + 3) % 7                 # 0 = segunda ... 6 = domingo
    n = len(cb)
    esc = np.full(n, -1)
    atual = -1
    for d in range(n):
        if dow[d] == 6 and not (np.isnan(rb[d]) or np.isnan(re[d])):
            atual = decidir_rotacao(atual, float(rb[d]), float(re[d]))
        esc[d] = atual
    return esc


def alvo_lf3(esc):
    a = np.zeros((len(esc), 2))
    a[esc == 0, 0] = 1.0
    a[esc == 1, 1] = 1.0
    return a


# ----------------------------------------------------------------- execução por bolsos / comparadores
def combinar(rs: list) -> dict:
    eq = sum(r["equity"] for r in rs)
    ex = sum(r["exposicao"] * r["equity"] for r in rs) / np.maximum(eq, 1e-300)
    exd = sum(r["exposicao_dia"] * r["equity"] for r in rs) / np.maximum(eq, 1e-300)
    return {"equity": eq, "exposicao": ex, "exposicao_dia": exd, "ops": [o for r in rs for o in r["ops"]],
            "trades": [x for r in rs for x in r["trades"]], "custo_total": sum(r["custo_total"] for r in rs),
            "notional": sum(r["notional"] for r in rs), "caixa_min": min(r["caixa_min"] for r in rs), "bolsos": rs}


def bolsos(O, C, alvos, capital, lado, banda=None):
    """Dois bolsos independentes (capital/2 cada), um por ativo. alvos: (n,k)."""
    k = O.shape[1]
    return combinar([M.simular(O[:, j], C[:, j], alvos[:, j], capital / k, lado, banda) for j in range(k)])


def bh(O, C, capital, lado, pesos=(0.5, 0.5)):
    """Comprar e manter: compra na abertura do 1º dia (d=1), liquida no fecho final, com custos. Bolsos de capital/k; `pesos` somam a
    fração total investida (0,5+0,5 = 100%)."""
    k = O.shape[1]
    n = O.shape[0]
    return combinar([M.simular(O[:, j], C[:, j], np.full(n, pesos[j] * k), capital / k, lado) for j in range(k)])


def caixa(n, capital):
    return M.simular(np.ones(n), np.ones(n), np.zeros(n), capital, 0.0)


def executar(nome, t, O, C, capital, lado):
    """Roda uma hipótese ou comparador ('lf1','lf2','lf3','sma') sobre as séries já recortadas na janela de simulação."""
    if nome == "lf1":
        return bolsos(O, C, np.stack([alvo_lf1(C[:, j]) for j in range(2)], 1), capital, lado)
    if nome == "lf2":
        return bolsos(O, C, np.stack([alvo_lf2(C[:, j]) for j in range(2)], 1), capital, lado, banda=BANDA_LF2)
    if nome == "sma":
        return bolsos(O, C, np.stack([alvo_sma(C[:, j]) for j in range(2)], 1), capital, lado)
    if nome == "lf3":
        return M_lf3(t, O, C, capital, lado)
    raise ValueError(nome)


def M_lf3(t, O, C, capital, lado):
    esc = escolha_lf3(t, C[:, 0], C[:, 1])
    return M.simular(O, C, alvo_lf3(esc), capital, lado)


# ----------------------------------------------------------------- controle aleatório de giro equivalente
def intervalos_aleatorios(n: int, k: int, m: int, rng) -> list:
    """k intervalos [a,b) de dias mantidos, total m dias, separados por >= 1 dia de caixa, posições uniformes entre as válidas."""
    assert k >= 1 and m >= k and m + (k - 1) <= n, "giro inviável no domínio"
    if k > 1:
        cortes = np.sort(rng.choice(m - 1, size=k - 1, replace=False) + 1)
        partes = np.diff(np.concatenate([[0], cortes, [m]]))
    else:
        partes = np.array([m])
    extra = n - m - (k - 1)
    if extra > 0:
        c = np.sort(rng.choice(extra + k, size=k, replace=False))
        gaps = np.concatenate([[c[0]], np.diff(c) - 1, [extra + k - 1 - c[-1]]])
    else:
        gaps = np.zeros(k + 1, int)
    iv, pos = [], int(gaps[0])
    for j in range(k):
        iv.append((pos, pos + int(partes[j])))
        pos += int(partes[j]) + 1 + (int(gaps[j + 1]) if j < k - 1 else 0)
    return iv


def valor_intervalos(O, C, iv, peso, capital, lado, ativos=None):
    """Forma fechada (idêntica ao motor): compra na abertura de a, vende na abertura de b (ou no fecho final se b == n). `ativos[j]`
    escolhe a coluna de O/C do intervalo j (None -> 1-D)."""
    O = np.asarray(O, float); C = np.asarray(C, float)
    n = len(O)
    e = float(capital)
    for j, (a, b) in enumerate(iv):
        po, pc = (O, C) if ativos is None else (O[:, ativos[j]], C[:, ativos[j]])
        nb = min(peso * e, e / (1 + lado))
        saida = po[b] if b < n else pc[n - 1]
        e = e - nb * (1 + lado) + nb * saida / po[a] * (1 - lado)
    return e


def valor_controle_bolso(O1, C1, kk: int, m: int, peso: float, capital: float, lado: float, rng) -> float:
    """Um sorteio do controle de giro equivalente para um bolso: kk entradas, m dias mantidos (dias >= 1: a posição só existe
    a partir da abertura do 2º dia), peso constante. Devolve o patrimônio final do bolso."""
    n = len(O1)
    iv = [(a + 1, b + 1) for a, b in intervalos_aleatorios(n - 1, kk, m, rng)]
    return valor_intervalos(O1, C1, iv, peso, capital, lado)


def viavel(n: int, kk: int, m: int) -> bool:
    return kk >= 1 and m >= kk and m + kk - 1 <= n - 1
