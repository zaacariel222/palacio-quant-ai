"""Quant Lab V4 — camada INDEPENDENTE de risco (PRE_REGISTRO_V4.md §3). Parâmetros fixos, não otimizados.

Recebe os pesos-alvo de um sinal e devolve os pesos permitidos. Não conhece a estratégia; só vê pesos, patrimônio,
regime e retornos passados (60 dias). Nunca aumenta a exposição pedida pelo sinal.
"""
from __future__ import annotations

import math

import numpy as np

LIMITES = {
    "teto_ativo": 0.20, "teto_btc": 0.40,
    "corr_par": 0.85, "corr_media": 0.60,
    "vol_alvo": 0.25,
    "dd_meia": 0.10, "dd_disjuntor": 0.18, "dias_disjuntor": 7, "retomada": 0.05,
}


def teto_regime(btc_acima_200: bool, amplitude: float) -> float:
    """Favorável (as duas condições) = 1; neutro (uma) = 0,5; adverso (nenhuma) = 0."""
    n = int(bool(btc_acima_200)) + int(np.isfinite(amplitude) and amplitude >= 0.5)
    return {2: 1.0, 1: 0.5, 0: 0.0}[n]


class Risco:
    def __init__(self, n_ativos: int, j_btc: int | None, limites: dict | None = None):
        self.L = {**LIMITES, **(limites or {})}
        self.K, self.jb = n_ativos, j_btc
        self.pico, self.disjuntor, self.meia_ate = 1.0, None, None
        self.eventos: list[tuple[int, str]] = []

    def aplicar(self, i: int, w_sinal: np.ndarray, pl: float, teto: float, R60: np.ndarray) -> np.ndarray:
        L, zero = self.L, np.zeros(self.K)
        # ---- limites de perda e circuit breaker (estado) ----
        if self.disjuntor is not None:
            if i - self.disjuntor >= L["dias_disjuntor"] and teto > 0:
                self.disjuntor = None; self.pico = pl; self.meia_ate = pl * (1 + L["retomada"])
                self.eventos.append((i, "retomada"))
            else:
                return zero
        self.pico = max(self.pico, pl)
        dd = 1 - pl / self.pico
        if dd >= L["dd_disjuntor"]:
            self.disjuntor = i; self.eventos.append((i, "disjuntor"))
            return zero
        meia = dd >= L["dd_meia"]
        if self.meia_ate is not None:
            if pl >= self.meia_ate:
                self.meia_ate = None
            else:
                meia = True
        w = np.where(np.isfinite(w_sinal) & (w_sinal > 0), w_sinal, 0.0)
        if teto <= 0 or w.sum() <= 0:
            return zero
        # ---- correlação par a par: descarta quem tem corr > limite com um já incluído (prioridade = peso do sinal) ----
        ordem = sorted(np.where(w > 0)[0], key=lambda j: (-w[j], j))
        X = np.nan_to_num(R60[:, ordem])
        with np.errstate(invalid="ignore", divide="ignore"):
            C = np.nan_to_num(np.corrcoef(X.T)) if len(ordem) > 1 else np.ones((1, 1))
        C = np.atleast_2d(C)
        manter = []
        for a in range(len(ordem)):
            if all(C[a, b] <= L["corr_par"] for b in manter):
                manter.append(a)
        sel = [ordem[a] for a in manter]
        out = np.zeros(self.K); out[sel] = w[sel]
        # ---- concentração ----
        cap = np.full(self.K, L["teto_ativo"])
        if self.jb is not None:
            cap[self.jb] = L["teto_btc"]
        out = np.minimum(out, cap)
        # ---- exposição total (spot, sem alavancagem) e teto do regime ----
        lim = min(1.0, teto)
        if out.sum() > lim:
            out *= lim / out.sum()
        # ---- correlação média da carteira ----
        if len(manter) >= 2:
            sub = C[np.ix_(manter, manter)]
            media = float(sub[np.triu_indices_from(sub, 1)].mean())
            if media > L["corr_media"]:
                out *= L["corr_media"] / media
        # ---- volatilidade ex-ante ----
        Xs = np.nan_to_num(R60[:, sel])
        if len(sel) and len(Xs) > 2:
            S = np.atleast_2d(np.cov(Xs.T))
            ws = out[sel]
            vol = math.sqrt(max(float(ws @ S @ ws), 0.0) * 365)
            if vol > L["vol_alvo"]:
                out *= L["vol_alvo"] / vol
        if meia:
            out *= 0.5
        return out
