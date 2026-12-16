"""Fase 24-C — Laboratório Quantitativo V2: motor de backtest (PRE_REGISTRO.md). Determinístico, sem IA, sem rede.

Convenções, fixadas antes de qualquer resultado:
- painel de 4 h alinhado numa grade única; barra ausente = NaN (ativo fora do mercado, sem posição possível);
- o sinal usa só dados até o FECHAMENTO da barra t; a posição vale de ABERTURA t+1 a ABERTURA t+2
  (retorno abertura-a-abertura): latência de uma barra;
- carteira: até 10 vagas de 1/10 do patrimônio, rebalanceadas para pesos iguais por vaga a cada barra
  (aproximação usual); custo cobrado sobre a variação de peso (giro) a 0,15% por lado;
- havendo mais de 10 candidatos, ficam os já em carteira e depois os de maior retorno de 20 barras (desempate
  pelo nome do ativo);
- se um ativo para de negociar (NaN) com posição aberta, a posição é encerrada ao último preço conhecido.
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

CUSTO = 0.0015
VAGAS = 10
BARRAS_DIA = 6
DEFEITO_ALTA, DEFEITO_BAIXA, MAX_FALTANTES = 3.0, -0.9, 0.02
EXAMINADOS = {"BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "ADAUSDT"}
PASSO = 4 * 3_600_000


# ---------- dados ----------
class Painel:
    def __init__(self, t, o, h, l, c, nomes):
        self.t, self.o, self.h, self.l, self.c, self.nomes = t, o, h, l, c, list(nomes)

    @classmethod
    def ler(cls, pasta: Path, excluir=()) -> tuple["Painel", dict]:
        series, excl = {}, {}
        for arq in sorted(Path(pasta).glob("*_4h.csv")):
            s = arq.name[:-7]
            if s in excluir:
                continue
            a = np.array([[float(x) for x in r] for r in csv.reader(open(arq))]) if arq.stat().st_size else np.empty((0, 6))
            if len(a) < 2:
                excl[s] = "sem dados"; continue
            _, u = np.unique(a[:, 0], return_index=True); a = a[u]
            esperadas = int((a[-1, 0] - a[0, 0]) // PASSO) + 1
            if (esperadas - len(a)) / esperadas > MAX_FALTANTES:
                excl[s] = f"{esperadas - len(a)} barras faltantes de {esperadas}"; continue
            if (a[:, 1:5] <= 0).any():
                excl[s] = "preço não positivo"; continue
            r = a[1:, 4] / a[:-1, 4] - 1
            if r.max() > DEFEITO_ALTA or r.min() < DEFEITO_BAIXA:
                excl[s] = f"salto de barra {r.max():+.0%}/{r.min():+.0%}"; continue
            series[s] = a
        t = np.unique(np.concatenate([a[:, 0] for a in series.values()])).astype(np.int64)
        idx = {v: i for i, v in enumerate(t)}
        m = [np.full((len(t), len(series)), np.nan) for _ in range(4)]
        for j, a in enumerate(series.values()):
            ii = np.array([idx[v] for v in a[:, 0].astype(np.int64)])
            for k in range(4):
                m[k][ii, j] = a[:, k + 1]
        return cls(t, *m, series.keys()), excl

    def recorte(self, ini_ms: int, fim_ms: int, aquec: int = 1300) -> tuple["Painel", int]:
        """Janela [ini, fim) mais `aquec` barras anteriores só para indicadores; devolve o índice do início."""
        a = max(0, int(np.searchsorted(self.t, ini_ms)) - aquec)
        b = int(np.searchsorted(self.t, fim_ms))
        p = Painel(self.t[a:b], self.o[a:b], self.h[a:b], self.l[a:b], self.c[a:b], self.nomes)
        return p, int(np.searchsorted(p.t, ini_ms))


# ---------- indicadores causais (linha t usa só barras ≤ t) ----------
def _rolar(x, n, f):
    out = np.full_like(x, np.nan)
    for t in range(n - 1, len(x)):
        out[t] = f(x[t - n + 1:t + 1], axis=0)
    return out


def media(x, n):
    cs = np.nancumsum(np.nan_to_num(x), axis=0); cnt = np.cumsum(~np.isnan(x), axis=0)
    s = cs.copy(); s[n:] -= cs[:-n]; k = cnt.copy(); k[n:] -= cnt[:-n]
    out = s / np.where(k == n, n, np.nan)
    return out


def desvio(x, n):
    m, m2 = media(x, n), media(x * x, n)
    return np.sqrt(np.maximum(m2 - m * m, 0) * n / (n - 1))


def atr(p: Painel, n=14):
    pc = np.vstack([np.full((1, p.c.shape[1]), np.nan), p.c[:-1]])
    tr = np.fmax(p.h - p.l, np.fmax(abs(p.h - pc), abs(p.l - pc)))
    return media(tr, n)


def maxima(x, n):  # máxima das n barras ANTERIORES (exclui t)
    return np.vstack([np.full((1, x.shape[1]), np.nan), _rolar(x, n, np.max)[:-1]])


def minima(x, n):
    return np.vstack([np.full((1, x.shape[1]), np.nan), _rolar(x, n, np.min)[:-1]])


# ---------- famílias: devolvem matriz de desejo 0/1 decidida no fechamento de t ----------
def donchian(p: Painel, n: int):
    hi, lo = maxima(p.h, n), minima(p.l, n // 2)
    entra, sai = p.c > hi, p.c < lo
    return _estado(entra, sai, p.c)


def reversao(p: Painel, k: float):
    z = (p.c - media(p.c, 20)) / desvio(p.c, 20)
    entra = (z < -k) & (p.c > media(p.c, 200))
    return _estado(entra, z >= 0, p.c, max_barras=10)


def rompimento_vol(p: Painel, m: float):
    a = atr(p)
    rel = a / p.c
    q20 = _rolar(rel, 120, lambda w, axis: np.nanquantile(w, 0.2, axis=axis))
    comp_ant = np.vstack([np.zeros((1, rel.shape[1]), bool), (rel <= q20)[:-1]])
    hi_ant = np.vstack([np.full((1, rel.shape[1]), np.nan), p.h[:-1]])
    a_ant = np.vstack([np.full((1, rel.shape[1]), np.nan), a[:-1]])
    entra = comp_ant & (p.c > hi_ant + m * a_ant)
    return _estado(entra, None, p.c, max_barras=30, stop_atr=(a, 2.0))


def momentum(p: Painel, l: int, reb: int = 42):
    ret = p.c / np.vstack([np.full((l, p.c.shape[1]), np.nan), p.c[:-l]]) - 1
    d = np.zeros_like(p.c)
    atual = np.zeros(p.c.shape[1])
    for t in range(len(p.c)):
        if t % reb == 0:
            r = np.where(np.isnan(ret[t]) | (ret[t] <= 0), -np.inf, ret[t])
            ordem = np.lexsort((np.arange(len(r)), -r))[:VAGAS]
            atual = np.zeros(p.c.shape[1]); atual[[i for i in ordem if np.isfinite(r[i])]] = 1
        d[t] = atual * ~np.isnan(p.c[t])
    return d


def regime(p: Painel, desejo, r: int):
    ret = np.nanmean(np.where(np.isnan(p.c), np.nan, p.c / np.vstack([p.c[:1], p.c[:-1]]) - 1), axis=1)
    indice = np.cumprod(1 + np.nan_to_num(ret))
    ok = indice > media(indice[:, None], r)[:, 0]
    return desejo * ok[:, None]


def _estado(entra, sai, c, max_barras=None, stop_atr=None):
    n, k = entra.shape
    d = np.zeros((n, k)); pos = np.zeros(k, bool); idade = np.zeros(k); stop = np.full(k, np.nan)
    for t in range(n):
        vivo = ~np.isnan(c[t])
        if sai is not None:
            pos &= ~np.nan_to_num(sai[t], nan=0).astype(bool)
        if max_barras:
            pos &= idade < max_barras
        if stop_atr is not None:
            pos &= ~(c[t] < stop)
        novo = ~pos & np.nan_to_num(entra[t], nan=0).astype(bool) & vivo
        pos = (pos | novo) & vivo
        idade = np.where(pos, np.where(novo, 1, idade + 1), 0)
        if stop_atr is not None:
            a, mult = stop_atr
            stop = np.where(novo, c[t] - mult * a[t], np.where(pos, stop, np.nan))
        d[t] = pos
    return d


# ---------- carteira ----------
def carteira(p: Painel, desejo, custo=CUSTO, ini: int = 0):
    """Retornos líquidos por barra a partir de `ini`, pesos e lista de operações."""
    n, k = desejo.shape
    r20 = p.c / np.vstack([np.full((20, k), np.nan), p.c[:-20]]) - 1
    w = np.zeros((n, k)); atual = np.zeros(k, bool)
    for t in range(ini, n):
        cand = desejo[t].astype(bool) & ~np.isnan(p.c[t])
        manter = atual & cand
        livres = VAGAS - manter.sum()
        novos = cand & ~manter
        if novos.sum() > livres:
            sc = np.where(novos, np.nan_to_num(r20[t], nan=-np.inf), -np.inf)
            esc = np.lexsort((np.arange(k), -sc))[:max(livres, 0)]
            novos = np.zeros(k, bool); novos[esc] = True
        atual = manter | novos
        w[t] = atual / VAGAS
    o_prox = np.vstack([p.o[1:], np.full((1, k), np.nan)])
    o_prox2 = np.vstack([p.o[2:], np.full((2, k), np.nan)])
    ret = np.nan_to_num(o_prox2 / o_prox - 1)          # posição decidida em t: abertura t+1 → abertura t+2
    bruto = (w * ret).sum(axis=1)
    giro = np.abs(np.diff(np.vstack([np.zeros((1, k)), w]), axis=0)).sum(axis=1)
    liq = bruto - giro * custo
    ops = _operacoes(w[ini:], ret[ini:], custo)
    return liq[ini:], w[ini:], ops


def _operacoes(w, ret, custo):
    ops = []
    for j in range(w.shape[1]):
        dentro, acum = False, 1.0
        for t in range(w.shape[0]):
            if w[t, j] > 0:
                if not dentro:
                    dentro, acum = True, 1.0
                acum *= 1 + ret[t, j]
            elif dentro:
                ops.append(acum * (1 - custo) ** 2 - 1); dentro = False
        if dentro:
            ops.append(acum * (1 - custo) ** 2 - 1)
    return ops


def diario(g):
    g = np.asarray(g); m = len(g) // BARRAS_DIA * BARRAS_DIA
    return np.prod(1 + g[:m].reshape(-1, BARRAS_DIA), axis=1) - 1


def metricas(g, ops):
    d = diario(g)
    eq = np.cumprod(1 + d)
    sd = d.std(ddof=1) if len(d) > 1 else 0
    ganhos = [o for o in ops if o > 0]; perdas = [o for o in ops if o <= 0]
    return {"retorno_liquido_pct": round(float(eq[-1] - 1) * 100, 2) if len(eq) else 0.0,
            "sharpe": round(float(d.mean() / sd * np.sqrt(365)), 3) if sd > 0 else 0.0,
            "queda_maxima_pct": round(float((eq / np.maximum.accumulate(eq) - 1).min()) * 100, 2) if len(eq) else 0.0,
            "operacoes": len(ops), "acerto_pct": round(100 * len(ganhos) / len(ops), 1) if ops else None,
            "profit_factor": round(sum(ganhos) / -sum(perdas), 3) if perdas and sum(perdas) < 0 else None,
            "expectativa_pct": round(100 * float(np.mean(ops)), 3) if ops else None}
