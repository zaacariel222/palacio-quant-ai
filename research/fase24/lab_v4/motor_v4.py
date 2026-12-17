"""Quant Lab V4 — sinais A–D, combinação F, regime E e execução com custos realistas (PRE_REGISTRO_V4.md + Emenda 1).

Determinístico, sem IA, sem rede. Decisão no fechamento do dia i, execução na abertura de i+1 (ou i+2 com atraso).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lab_v3"))
import motor_v3 as M  # noqa: E402
import risco_v4 as RV  # noqa: E402

TAXA, DESLIZ, BANDA, IMPACTO = 0.0015, 0.0005, 0.25, 0.001
PARTICIPACAO, CAPITAL_REF, N_TOP = 0.01, 100_000.0, 20


class Contexto:
    def __init__(self, p: M.Painel, ok=None, liq=None):
        self.p = p
        T, K = p.c.shape
        self.ok, self.liq = (ok, liq) if ok is not None else M.elegiveis(p)
        self.top = [np.array(M.top_liquidos(self.ok[i], self.liq[i], N_TOP), dtype=int) for i in range(T)]
        self.jb = p.nomes.index("BTCUSDT") if "BTCUSDT" in p.nomes else None
        self.seg = M.segunda(p.t)
        self.R = np.vstack([np.full((1, K), np.nan), p.c[1:] / p.c[:-1] - 1])
        self.vol30 = M.volatilidade(p.c, 30)
        amp = M.amplitude(p, self.ok, 50)
        if self.jb is not None:
            cb = p.c[:, self.jb]; m200 = M.media(cb[:, None], 200)[:, 0]
            acima = np.isfinite(m200) & (cb > m200)
        else:
            acima = np.zeros(T, bool)
        self.teto = np.array([RV.teto_regime(acima[i], amp[i]) for i in range(T)])
        self.anos = np.array([int(str(np.datetime64(int(t), "ms"))[:4]) for t in p.t])

    def subconjunto(self, cols) -> "Contexto":
        """Mesmo painel só com as colunas `cols` (teste de perturbação: retirar ativos). Elegibilidade é por ativo."""
        cols = np.asarray(cols); p = self.p
        q = M.Painel(p.t, p.o[:, cols], p.h[:, cols], p.l[:, cols], p.c[:, cols], p.vq[:, cols], [p.nomes[j] for j in cols])
        return Contexto(q, self.ok[:, cols], self.liq[:, cols])


# ---------------------------------------------------------------- sinais (pesos-alvo antes da camada de risco)
def sinal_A(cx: Contexto, L: int, K: int) -> np.ndarray:
    c = cx.p.c; T, n = c.shape
    r = np.full(c.shape, np.nan); r[L:] = c[L:] / c[:-L] - 1
    S = np.zeros(c.shape); atual = np.zeros(n); jb = cx.jb
    for i in range(T):
        if cx.seg[i]:
            atual = np.zeros(n)
            rb = r[i, jb] if jb is not None and cx.ok[i, jb] else np.nan
            cand = set()
            for j in cx.top[i]:
                if not np.isfinite(r[i, j]) or r[i, j] <= 0:
                    continue
                if j == jb or (np.isfinite(rb) and r[i, j] > rb):
                    cand.add(int(j))
            if jb is not None and np.isfinite(rb) and rb > 0:
                cand.add(jb)
            for j in sorted(cand, key=lambda j: (-r[i, j], j))[:K]:
                atual[j] = 1.0 / K
        S[i] = atual
    return S


def sinal_B(cx: Contexto, Mm: int) -> np.ndarray:
    c = cx.p.c
    m = M.media(c, Mm)
    sobe = np.vstack([np.zeros((5, c.shape[1]), bool), m[5:] > m[:-5]])
    inv = 1.0 / cx.vol30
    S = np.zeros(c.shape); atual = np.zeros(c.shape[1])
    for i in range(len(c)):
        if cx.seg[i]:
            atual = np.zeros(c.shape[1])
            top = cx.top[i]
            tot = np.nansum(inv[i, top]) if len(top) else 0.0
            if tot > 0:
                for j in top:
                    if np.isfinite(inv[i, j]) and c[i, j] > m[i, j] and sobe[i, j]:
                        atual[j] = inv[i, j] / tot
        S[i] = atual
    return S


def sinal_C(cx: Contexto, z: float, maximo: int = 10, dias: int = 5) -> np.ndarray:
    c = cx.p.c; T = len(c)
    m100 = M.media(c, 100)
    r3 = np.full(c.shape, np.nan); r3[3:] = c[3:] / c[:-3] - 1
    sd = M.volatilidade(c, 60)
    zs = r3 / (sd * math.sqrt(3))
    S = np.zeros(c.shape); aberto: dict[int, int] = {}
    for i in range(T):
        for j in list(aberto):
            if i - aberto[j] >= dias or not np.isfinite(c[i, j]) or (np.isfinite(r3[i, j]) and r3[i, j] > 0):
                del aberto[j]
        vagas = maximo - len(aberto)
        if vagas > 0:
            cand = sorted((zs[i, j], int(j)) for j in cx.top[i]
                          if j not in aberto and np.isfinite(zs[i, j]) and zs[i, j] <= z and c[i, j] > m100[i, j])
            for _, j in cand[:vagas]:
                aberto[j] = i
        for j in aberto:
            S[i, j] = 1.0 / maximo
    return S


def sinal_D(cx: Contexto, N: int) -> np.ndarray:
    p = cx.p; c, h = p.c, p.h; T = len(c)
    m20 = M.media(c, 20)
    razao = M.volatilidade(c, 10) / M.volatilidade(c, 60)
    inv = 1.0 / cx.vol30
    S = np.zeros(c.shape); aberto: set[int] = set()
    for i in range(T):
        for j in list(aberto):
            if not np.isfinite(c[i, j]) or not (c[i, j] >= m20[i, j]):
                aberto.discard(j)
        if i >= N:
            hmax = h[i - N:i].max(axis=0)          # NaN se faltar algum dia na janela
            for j in cx.top[i]:
                if j not in aberto and np.isfinite(hmax[j]) and c[i, j] > hmax[j] and np.isfinite(razao[i, j]) and razao[i, j] > 1.2:
                    aberto.add(int(j))
        top = cx.top[i]
        tot = np.nansum(inv[i, top]) if len(top) else 0.0
        if tot > 0:
            for j in aberto:
                if np.isfinite(inv[i, j]):
                    S[i, j] = inv[i, j] / tot
    return S


def sinal_F(*S):
    return sum(S) / len(S)


# ---------------------------------------------------------------- execução
def simular(cx: Contexto, S: np.ndarray, inicio: int, usar_risco=True, limites=None, custo=1.0, atraso=0,
            aberturas=None, fim=None, banda=BANDA, teto_fixo=None, diario=None):
    """`diario` (lista, opcional): recebe por dia as execuções, custos, patrimônio, exposição e estado do risco."""
    p = cx.p; T, K = p.c.shape; fim = T if fim is None else fim
    o = p.o if aberturas is None else aberturas
    risco = RV.Risco(K, cx.jb, limites)
    caixa, q = 1.0, np.zeros(K); ultimo = np.full(K, np.nan)
    pl = np.full(T, np.nan); expo = np.zeros(T); giro = np.zeros(T)
    custo_pos = np.zeros(K); receita = np.zeros(K); ops = []; fila = []
    taxa, desliz = TAXA * custo, DESLIZ * custo
    for i in range(inicio, fim):
        execs = []; custos_dia = 0.0
        if len(fila) > atraso:
            alvo, d = fila.pop(0)
            preco = np.where(np.isfinite(o[i]), o[i], ultimo)
            total = caixa + np.nansum(q * np.nan_to_num(preco))
            for j in np.where(q > 0)[0]:                                  # vendas (nunca bloqueadas por liquidez)
                sem = not np.isfinite(o[i, j]); atual = q[j] * preco[j]; tgt = alvo[j] * total
                if sem or tgt <= 0 or atual - tgt > banda * tgt:
                    vend = q[j] if (sem or tgt <= 0) else (atual - tgt) / preco[j]
                    bruto = vend * preco[j]
                    imp = IMPACTO * custo * math.sqrt(bruto * CAPITAL_REF / (PARTICIPACAO * cx.liq[d, j])) if np.isfinite(cx.liq[d, j]) and cx.liq[d, j] > 0 else 0.0
                    val = bruto * (1 - desliz - imp); tx = val * taxa
                    caixa += val - tx; receita[j] += val - tx; giro[i] += bruto; q[j] -= vend
                    custos_dia += bruto - val + tx
                    execs.append({"ativo": p.nomes[j], "lado": "venda", "valor": bruto, "custo": bruto - val + tx,
                                  "total": bool(sem or tgt <= 0)})
                    if sem or tgt <= 0:
                        q[j] = 0.0
                        ops.append((i, j, receita[j] - custo_pos[j], custo_pos[j]))
                        receita[j] = custo_pos[j] = 0.0
            for j in np.where(alvo > 0)[0]:                               # compras
                if not np.isfinite(o[i, j]):
                    continue
                atual = q[j] * o[i, j]; tgt = alvo[j] * total
                if atual == 0 or tgt - atual > banda * tgt:
                    lim_liq = PARTICIPACAO * cx.liq[d, j] / CAPITAL_REF if np.isfinite(cx.liq[d, j]) else 0.0
                    val = min(tgt - atual, caixa / (1 + taxa), lim_liq)
                    if val <= 1e-12:
                        continue
                    imp = IMPACTO * custo * math.sqrt(val * CAPITAL_REF / (PARTICIPACAO * cx.liq[d, j]))
                    px = o[i, j] * (1 + desliz + imp); tx = val * taxa
                    q[j] += val / px; caixa -= val + tx; custo_pos[j] += val + tx; giro[i] += val
                    c_compra = val * (desliz + imp) / (1 + desliz + imp) + tx; custos_dia += c_compra
                    execs.append({"ativo": p.nomes[j], "lado": "compra", "valor": val, "custo": c_compra, "nova": bool(atual == 0)})
        vivo = np.isfinite(p.c[i]); ultimo[vivo] = p.c[i, vivo]
        valores = q * np.nan_to_num(ultimo)
        pl[i] = caixa + valores.sum(); expo[i] = valores.sum() / pl[i]
        assert caixa > -1e-9, f"caixa negativo em {i}"
        if usar_risco:
            R60 = cx.R[max(0, i - 59):i + 1]
            w = risco.aplicar(i, S[i], pl[i], cx.teto[i], R60)
        else:
            w = np.where(np.isfinite(S[i]), np.maximum(S[i], 0), 0) * (cx.teto[i] if teto_fixo is None else teto_fixo)
            if w.sum() > 1:
                w = w / w.sum()
        w = np.where(np.isfinite(p.c[i]), w, 0.0)
        fila.append((w, i))
        if diario is not None:
            diario.append({"i": i, "execucoes": execs, "custos": custos_dia, "patrimonio": float(pl[i]), "caixa": float(caixa),
                           "exposicao": float(expo[i]), "posicoes": {p.nomes[j]: float(valores[j] / pl[i]) for j in np.where(q > 0)[0]},
                           "alvo_sinal": {p.nomes[j]: float(S[i, j]) for j in np.where(np.nan_to_num(S[i]) > 0)[0]},
                           "alvo_final": {p.nomes[j]: float(w[j]) for j in np.where(w > 0)[0]}, "teto_regime": float(cx.teto[i]),
                           "risco": {"pico": risco.pico, "disjuntor_desde": risco.disjuntor, "meia_ate": risco.meia_ate}})
    return {"patrimonio": pl, "exposicao": expo, "giro": giro, "operacoes": ops, "eventos_risco": risco.eventos}


def retornos_diarios(pl, inicio):
    x = pl[inicio:]
    r = np.empty(len(x)); r[0] = x[0] - 1; r[1:] = x[1:] / x[:-1] - 1
    return r
