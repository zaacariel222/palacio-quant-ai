"""Fase 24-H — motor do Laboratório V3 (PRE_REGISTRO_V3.md + Emenda 1). Determinístico, sem IA, sem rede.

Convenções:
- barras diárias (abertura 00:00 UTC); decisão no FECHAMENTO do dia i; execução na ABERTURA do dia i+1;
- universo pontual: em cada dia usa só o histórico até aquele dia (≥ 90 candles e mediana de 30 dias do volume em
  USDT ≥ 2 milhões); os N mais líquidos por essa mediana;
- carteira em unidades, com caixa explícito: cada estratégia produz pesos-alvo W[i]; na execução, compra/venda até
  o alvo; posição mantida só é reajustada se o valor se afastar mais de BANDA (20%) do alvo; taxa + deslizamento
  sobre todo valor negociado; caixa nunca negativo (compras são reduzidas se faltar caixa);
- ativo sem abertura no dia da execução (ausente/deslistado) é vendido ao último fechamento conhecido.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np

TAXA, DESLIZ, BANDA = 0.0015, 0.0005, 0.20
HIST_MIN, LIQ_MIN, JANELA_LIQ = 90, 2_000_000.0, 30
DIA = 86_400_000


class Painel:
    def __init__(self, t, o, h, l, c, vq, nomes):
        self.t, self.o, self.h, self.l, self.c, self.vq, self.nomes = t, o, h, l, c, vq, list(nomes)

    @classmethod
    def ler(cls, pasta: Path, sufixo: str = "_1d.csv") -> "Painel":
        series = {}
        for arq in sorted(Path(pasta).glob(f"*{sufixo}")):
            a = np.array([[float(x) for x in r] for r in csv.reader(open(arq))]) if arq.stat().st_size else np.empty((0, 7))
            if len(a) == 0:
                continue
            _, u = np.unique(a[:, 0], return_index=True)
            series[arq.name[:-len(sufixo)]] = a[u]
        t = np.unique(np.concatenate([a[:, 0] for a in series.values()])).astype(np.int64)
        idx = {v: i for i, v in enumerate(t)}
        m = [np.full((len(t), len(series)), np.nan) for _ in range(5)]
        for j, a in enumerate(series.values()):
            ii = np.array([idx[int(v)] for v in a[:, 0]])
            for k, col in enumerate((1, 2, 3, 4, 6)):
                m[k][ii, j] = a[:, col]
        return cls(t, *m, series.keys())

    def recorte(self, a: int, b: int) -> "Painel":
        return Painel(self.t[a:b], self.o[a:b], self.h[a:b], self.l[a:b], self.c[a:b], self.vq[a:b], self.nomes)


# ---------- indicadores causais ----------
def media(x, n):
    x = np.asarray(x, float)
    cs = np.cumsum(np.nan_to_num(x), axis=0); cnt = np.cumsum(~np.isnan(x), axis=0)
    s = cs.copy(); s[n:] -= cs[:-n]; k = cnt.copy(); k[n:] -= cnt[:-n]
    return np.where(k == n, s / n, np.nan)


def mediana_movel(x, n):
    out = np.full(x.shape, np.nan)
    for i in range(n - 1, len(x)):
        w = x[i - n + 1:i + 1]
        ok = np.isfinite(w).sum(axis=0) == n
        out[i, ok] = np.median(w[:, ok], axis=0)
    return out


def volatilidade(c, n=30):
    r = np.vstack([np.full((1, c.shape[1]), np.nan), c[1:] / c[:-1] - 1])
    m, m2 = media(r, n), media(r * r, n)
    return np.sqrt(np.maximum(m2 - m * m, 0) * n / (n - 1))


ATRELADO_JANELA, ATRELADO_LIMIAR, ATRELADO_FRACAO = 60, 0.003, 0.9     # Emenda 2 do V3


def atrelados(c) -> np.ndarray:
    """Emenda 2: ativo com ≥ 90% dos últimos 60 dias com variação diária < 0,3% é tratado como moeda atrelada
    (stablecoin ou fiat). Causal: só usa fechamentos até i."""
    c = np.asarray(c, float)
    r = np.vstack([np.full((1, c.shape[1]), np.nan), np.abs(c[1:] / c[:-1] - 1)])
    calmo = np.where(np.isfinite(r), (r < ATRELADO_LIMIAR).astype(float), np.nan)
    frac = media(calmo, ATRELADO_JANELA)
    return np.nan_to_num(frac) >= ATRELADO_FRACAO


def elegiveis(p: Painel) -> tuple[np.ndarray, np.ndarray]:
    """(elegível[i, j], liquidez[i, j]) com informação até o fechamento de i. Exclui moedas atreladas (Emenda 2)."""
    hist = np.cumsum(np.isfinite(p.c), axis=0)
    liq = mediana_movel(p.vq, JANELA_LIQ)
    ok = (hist >= HIST_MIN) & np.isfinite(p.c) & (np.nan_to_num(liq) >= LIQ_MIN) & ~atrelados(p.c)
    return ok, liq


def top_liquidos(ok_i, liq_i, n) -> list[int]:
    cand = np.where(ok_i)[0]
    return [int(j) for j in cand[np.lexsort((cand, -liq_i[cand]))][:n]]


def amplitude(p: Painel, ok, A):
    m = media(p.c, A)
    acima = (p.c > m) & ok & np.isfinite(m)
    base = (ok & np.isfinite(m)).sum(axis=1)
    return np.where(base > 0, acima.sum(axis=1) / np.maximum(base, 1), np.nan)


# ---------- hipóteses: devolvem W[i, j] (pesos-alvo decididos no fechamento de i) ----------
def h1(p, ok, liq, N, A):
    amp = amplitude(p, ok, A); W = np.zeros(p.c.shape)
    for i in range(len(p.t)):
        if np.isfinite(amp[i]) and amp[i] >= 0.5:
            sel = top_liquidos(ok[i], liq[i], N)
            if sel:
                W[i, sel] = 1.0 / N
    return W


def segunda(t_ms) -> np.ndarray:
    return ((np.asarray(t_ms) // DIA + 3) % 7) == 0          # 1970-01-01 foi quinta-feira


def h2(p, ok, liq, K, L, A=50):
    amp = amplitude(p, ok, A)
    r = np.vstack([np.full((L, p.c.shape[1]), np.nan), p.c[L:] / p.c[:-L] - 1])
    W = np.zeros(p.c.shape); atual = np.zeros(p.c.shape[1]); seg = segunda(p.t)
    for i in range(len(p.t)):
        if seg[i]:
            atual = np.zeros(p.c.shape[1])
            if np.isfinite(amp[i]) and amp[i] >= 0.5:
                top = top_liquidos(ok[i], liq[i], 30)
                cand = [(-r[i, j], j) for j in top if np.isfinite(r[i, j]) and r[i, j] > 0]
                for _, j in sorted(cand)[:K]:
                    atual[j] = 1.0 / K
        W[i] = atual * np.isfinite(p.c[i])
    return W


def h3(p, ok, liq, M, filtro4h=None):
    m = media(p.c, M)
    sobe = np.vstack([np.zeros((5, p.c.shape[1]), bool), m[5:] > m[:-5]])
    inv = 1.0 / volatilidade(p.c)
    W = np.zeros(p.c.shape)
    for i in range(len(p.t)):
        top = top_liquidos(ok[i], liq[i], 20)
        tot = sum(inv[i, j] for j in top if np.isfinite(inv[i, j]))
        if tot <= 0:
            continue
        for j in top:
            if np.isfinite(inv[i, j]) and p.c[i, j] > m[i, j] and sobe[i, j] and (filtro4h is None or filtro4h[i, j]):
                W[i, j] = inv[i, j] / tot
    return W


def filtro_4h(p_dia: Painel, p4: Painel, n=120) -> np.ndarray:
    """Para cada dia i e ativo j: fechamento da barra de 4 h das 20:00 (que fecha junto com o dia) > média de 120 barras."""
    m = media(p4.c, n)
    acima = p4.c > m
    col = {s: k for k, s in enumerate(p4.nomes)}
    pos = {int(t): k for k, t in enumerate(p4.t)}
    out = np.zeros(p_dia.c.shape, bool)
    for i, t in enumerate(p_dia.t):
        k = pos.get(int(t) + 20 * 3_600_000)
        if k is None:
            continue
        for j, s in enumerate(p_dia.nomes):
            kk = col.get(s)
            if kk is not None and np.isfinite(m[k, kk]):
                out[i, j] = bool(acima[k, kk])
    return out


def h5(W1, W2, W3):
    return (W1 + W2 + W3) / 3.0


# ---------- carteira ----------
def simular(p: Painel, W, inicio=0, taxa=TAXA, desliz=DESLIZ, banda=BANDA, escala=None):
    """Executa os pesos-alvo. `escala(i, patrimonio_ate_i)` (opcional, H6) multiplica W[i] na decisão de i."""
    T, K = p.c.shape
    caixa, q = 1.0, np.zeros(K)
    ultimo = np.full(K, np.nan)
    pl = np.full(T, np.nan); taxas = 0.0
    entradas = saidas = 0; giro = 0.0; pendente = None
    for i in range(inicio, T):
        if pendente is not None:
            alvo = pendente
            preco = np.where(np.isfinite(p.o[i]), p.o[i], ultimo)
            total = caixa + np.nansum(q * np.nan_to_num(preco))
            for j in np.where(q > 0)[0]:                         # vendas primeiro
                sem = not np.isfinite(p.o[i, j])
                atual = q[j] * preco[j]; tgt = alvo[j] * total
                if sem or tgt <= 0 or atual - tgt > banda * tgt:
                    vend = q[j] if (sem or tgt <= 0) else (atual - tgt) / preco[j]
                    px = preco[j] * (1 - desliz); val = vend * px; tx = val * taxa
                    caixa += val - tx; taxas += tx; giro += vend * preco[j]; q[j] -= vend
                    if sem or tgt <= 0:
                        q[j] = 0.0; saidas += 1
            for j in np.where(alvo > 0)[0]:                      # compras
                if not np.isfinite(p.o[i, j]):
                    continue
                atual = q[j] * p.o[i, j]; tgt = alvo[j] * total
                if atual == 0 or tgt - atual > banda * tgt:
                    val = min(tgt - atual, caixa / (1 + taxa))
                    if val <= 1e-12:
                        continue
                    px = p.o[i, j] * (1 + desliz)
                    entradas += atual == 0
                    q[j] += val / px; tx = val * taxa
                    caixa -= val + tx; taxas += tx; giro += val
        vivo = np.isfinite(p.c[i]); ultimo[vivo] = p.c[i, vivo]
        pl[i] = caixa + np.nansum(q * np.nan_to_num(ultimo))
        assert caixa > -1e-9, f"caixa negativo em {i}"
        w = W[i] * (escala(i, pl[:i + 1]) if escala else 1.0)
        pendente = np.where(np.isfinite(p.c[i]), w, 0.0)
    return {"patrimonio": pl, "taxas": taxas, "entradas": int(entradas), "saidas": int(saidas), "giro": giro}


def escala_h6(V, ret_base: np.ndarray, n=30):
    """Volatilidade-alvo V (ao ano) sobre a carteira H5 e freio de queda de 15% (meia exposição até recuperar 50%)."""
    estado = {"freio": False, "pico": 1.0, "fundo": 1.0}

    def f(i, pl):
        r = ret_base[max(0, i - n + 1):i + 1]
        r = r[np.isfinite(r)]
        vol = r.std(ddof=1) * math.sqrt(365) if len(r) >= 10 else np.nan
        e = min(1.0, V / vol) if np.isfinite(vol) and vol > 0 else 1.0
        x = pl[np.isfinite(pl)]
        if len(x):
            pico = x.max(); atual = x[-1]
            dd = atual / pico - 1
            if not estado["freio"] and dd <= -0.15:
                estado.update(freio=True, pico=pico, fundo=atual)
            if estado["freio"]:
                estado["fundo"] = min(estado["fundo"], atual)
                if atual >= estado["fundo"] + 0.5 * (estado["pico"] - estado["fundo"]):
                    estado["freio"] = False
        return e * (0.5 if estado["freio"] else 1.0)
    return f


def retornos(pl, inicio):
    x = pl[inicio:]
    return np.concatenate([[x[0] - 1], x[1:] / x[:-1] - 1])


def sharpe(r):
    r = np.asarray(r); sd = r.std(ddof=1) if len(r) > 1 else 0
    return float(r.mean() / sd * math.sqrt(365)) if sd > 0 else 0.0


def queda_max(pl):
    x = pl[np.isfinite(pl)]
    return float((x / np.maximum.accumulate(x) - 1).min())
